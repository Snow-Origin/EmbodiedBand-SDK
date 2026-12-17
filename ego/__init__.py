"""First-person UVC or Orbbec recording alongside the EmbodiedBand Python SDK."""
import csv
from dataclasses import replace
from itertools import chain
import json
import math
from pathlib import Path
from threading import Event, Thread

import cv2
import numpy as np

from embodiedband import Band, Recorder
from embodiedband.clock import Clock
from embodiedband.quality import Quality

from .replay import SIDES, VIEWS, align, replay
from . import orbbec


def _video(stem, frames, fps):
    """Write frames and their host timestamps in acquisition order."""
    first = next(frames)
    h, w = first[1].shape[:2]
    if h % 2 or w % 2:
        raise ValueError("MP4 requires even frame dimensions")
    path = str(stem.with_suffix(".mp4"))
    writer = cv2.VideoWriter(path, cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
    previous = None
    try:
        if not writer.isOpened():
            raise OSError("Cannot open MP4 writer")
        with stem.with_name(stem.name + "_pts.csv").open("x", newline="") as f:
            index = csv.writer(f)
            index.writerow(["timestamp_us"])
            for i, (t, frame) in enumerate(chain([first], frames)):
                if frame.shape != (h, w, 3) or (previous is not None and t <= previous):
                    raise ValueError(f"Unexpected camera shape {frame.shape} or non-increasing time {previous} -> {t}")
                writer.write(frame)
                index.writerow([t])
                previous = t
    finally:
        writer.release()
    return i + 1


def _camera_frames(cam, clock, stop):
    while not stop.is_set():
        ok, image = cam.read()
        t = clock.host_now_us()
        if not ok:
            raise OSError("Cannot read UVC frame")
        yield t, image


def _live(out, stem, port, camera, seconds, backend, orbbec_sdk, uid, stream):
    stop = Event()
    ready = Event()
    result = {}

    def capture():
        cam = None
        try:
            if backend == "orbbec":
                result.update(orbbec.capture(stem, clock, stop, ready, orbbec_sdk, uid, stream))
                return
            cam = cv2.VideoCapture(camera)
            if not cam.isOpened():
                raise OSError("Cannot open UVC camera")
            fps = cam.get(cv2.CAP_PROP_FPS)
            result["playback_fps"] = fps if 0 < fps <= 240 else 30
            frames = _camera_frames(cam, clock, stop)
            first = next(frames)
            ready.set()
            result["frames"] = _video(stem, chain([first], frames), result["playback_fps"])
        except Exception as exc:
            result["error"] = exc
            stop.set()
            ready.set()
        finally:
            if cam is not None:
                cam.release()

    clock = Clock()
    worker = Thread(target=capture, daemon=True)
    worker.start()
    try:
        if not ready.wait(10):
            raise TimeoutError("Camera startup timed out")
        if "error" in result:
            raise result["error"]
        with Band.connect(port=port) as band, Recorder(out, sync=True) as recorder:
            band.clock = clock
            for block in band.stream(sync=True, seconds=seconds, stop=stop):
                recorder.write(block)
            health = band.health()
    finally:
        stop.set()
        worker.join(timeout=5)
    if worker.is_alive():
        raise TimeoutError("Camera shutdown timed out")
    if "error" in result:
        raise result["error"]
    if backend == "orbbec":
        orbbec.mux(stem, result["playback_fps"])
    return health, result


def _demo(out, stem):
    sample = Path(__file__).resolve().parents[1] / "samples/session-01.hex"
    quality = Quality(("emg", "imu"))
    with Band.replay(sample) as band, Recorder(out, sync=True) as recorder:
        for block in band.stream():
            step = block.device_time_us[1] - block.device_time_us[0]
            size = len(block.values)
            for i in range(0, 2_000_000 // step, size):
                times = tuple(t + i * step for t in block.device_time_us)
                item = replace(block, device_time_us=times, host_time_us=times,
                               seq=block.seq + (i if block.kind == "emg" else i // size),
                               mag_time_us=tuple(t + i * step for t in block.mag_time_us))
                recorder.write(item)
                quality.add(item)

    def frames():
        for i in range(60):
            img = np.full((360, 640, 3), (39, 26, 15), dtype=np.uint8)
            cv2.putText(img, "EmbodiedBand + Ego   /   SYNTHETIC", (32, 54),
                        cv2.FONT_HERSHEY_SIMPLEX, .85, (241, 241, 241), 2, cv2.LINE_AA)
            cv2.line(img, (34, 180), (605, 180), (99, 82, 70), 2)
            cv2.circle(img, (35 + i * 9, 180), 20, (180, 220, 66), -1, cv2.LINE_AA)
            cv2.putText(img, f"FRAME {i:02}    {i / 30:.3f} s", (32, 310),
                        cv2.FONT_HERSHEY_SIMPLEX, .8, (180, 220, 66), 2, cv2.LINE_AA)
            yield 100_000 + i * 1_000_000 // 30, img

    return quality.report(), {"frames": _video(stem, frames(), 30), "playback_fps": 30}


def record(directory, *, port=None, camera=None, side=None, view=None, seconds=10,
           demo=False, tolerance_us=5000, backend="uvc", orbbec_sdk=None, uid=None, stream=None):
    """Record a USB band with an explicit UVC index or native Orbbec UID."""
    if backend == "uvc":
        if any(arg is not None for arg in (orbbec_sdk, uid, stream)):
            raise ValueError("Orbbec options require --backend orbbec")
    elif backend == "orbbec":
        if demo or camera is not None or not uid or not uid.strip():
            raise ValueError("Orbbec requires --uid and cannot use --camera or demo")
        stream = "color" if stream is None else stream
        if stream not in orbbec.STREAMS:
            raise ValueError("Unknown Orbbec stream")
    else:
        raise ValueError("Unknown camera backend")
    if view is None:
        view = stream if stream in ("left", "right") else "up"
    if demo:
        side = side or "left"
        if port is not None or camera is not None:
            raise ValueError("Demo cannot select devices")
    elif not port or (backend == "uvc" and (not isinstance(camera, int) or camera < 0)):
        raise ValueError("Provide a band port and, for UVC, a non-negative camera index")
    if side not in SIDES or view not in VIEWS:
        raise ValueError("Provide the wrist side and a valid view")
    if not 0 < seconds < math.inf or not 0 <= tolerance_us < math.inf:
        raise ValueError("Invalid duration or matching tolerance")
    out = Path(directory)
    out.mkdir(parents=True, exist_ok=False)
    part = out / "part0001"
    part.mkdir()
    stem = part / f"session_camera_{view}_{part.name}"
    report = dict(source="synthetic" if demo else "usb+" + backend, side=side, view=view, complete=False,
                  tolerance_us=tolerance_us, matched_frames=0, physical_sync_accuracy_verified=False)
    try:
        health, video = _demo(part, stem) if demo else _live(
            part, stem, port, camera, seconds, backend, orbbec_sdk, uid, stream)
        report.update(video, band=health)
        for sensor in ("emg", "imu"):
            raw = part / f"{sensor}.csv"
            if raw.exists():
                raw.rename(part / f"session_wristband_{side}_{sensor}_{part.name}.csv")
        if all(health[s]["samples"] for s in ("emg", "imu")):
            stats = align(part, out / "alignment.csv", side=side, view=view,
                          tolerance_us=tolerance_us, check_video=True)
            if stats["frames"] != video["frames"]:
                raise OSError("Frame count differs from capture")
            report.update(stats)
            if backend == "orbbec":
                stem.with_suffix(".h264").unlink()
        report["complete"] = (health["complete"] and report["matched_frames"] > 0
                              and not video.get("frame_discontinuities"))
        return report
    except BaseException as exc:
        report["error"] = type(exc).__name__
        raise
    finally:
        (out / "quality.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
