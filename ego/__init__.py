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


def _video(stem, frames, fps, ready=None):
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
                if i == 0 and ready is not None:
                    ready.set()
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


def _save(out, report):
    temp = out / "quality.tmp"
    temp.write_text(json.dumps(report, indent=2), encoding="utf-8")
    temp.replace(out / "quality.json")


def _live(out, stem, port, camera, seconds, backend, orbbec_sdk, uid, stream, report):
    stop = Event()
    ready = Event()
    result = {}

    def capture():
        cam = None
        try:
            if backend == "orbbec":
                orbbec.capture(stem, clock, stop, ready, orbbec_sdk, uid, stream, result)
                return
            cam = cv2.VideoCapture(camera)
            if not cam.isOpened():
                raise OSError("Cannot open UVC camera")
            fps = cam.get(cv2.CAP_PROP_FPS)
            result["playback_fps"] = fps if 0 < fps <= 240 else 30
            result["fps_estimated"] = not 0 < fps <= 240
            frames = _camera_frames(cam, clock, stop)
            result["frames"] = _video(stem, frames, result["playback_fps"], ready)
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
        report["stage"] = "band_connect"
        with Band.connect(port=port) as band, Recorder(out, sync=True) as recorder:
            band.clock = clock
            report["stage"] = "recording"
            report.update({key: value for key, value in result.items() if key != "error"})
            _save(out.parent, report)
            report["start_us"] = clock.host_now_us()
            for block in band.stream(sync=True, seconds=seconds, stop=stop):
                recorder.write(block)
            report["end_us"] = clock.host_now_us()
            report["band"] = band.health()
    finally:
        stop.set()
        worker.join(timeout=5)
        if worker.is_alive():
            raise TimeoutError("Camera shutdown timed out")
        report.update({key: value for key, value in result.items() if key != "error"})
    if "error" in result:
        raise result["error"]


def assess(report):
    """Evaluate only the wrist recording window, excluding camera warm-up and shutdown."""
    issues = []
    health = report["band"]
    if not health["complete"]:
        issues.append("band_incomplete")
    if report.get("frame_discontinuities"):
        issues.append("frame_discontinuity")
    for sensor in ("emg", "imu"):
        data = health[sensor]
        ratio = data["aligned_samples"] / data["samples"] if data["samples"] else 0
        report[sensor + "_sync_coverage"] = ratio
        if ratio < .90:
            issues.append(f"low_{sensor}_sync")
    if report.get("window_coverage", 0) < .90:
        issues.append("low_joint_coverage")
    if "duration_us" in report:
        fps = report["playback_fps"]
        duration = report["duration_us"] / 1_000_000
        if duration < report["requested_seconds"] * .99:
            issues.append("short_recording")
        if not report.get("fps_estimated"):
            expected = math.floor(fps * duration)
            report["expected_frames"] = expected
            if report["window_frames"] < max(1, .90 * expected):
                issues.append("low_frame_count")
        if report["max_gap_us"] > max(250000, 3_000_000 / fps):
            issues.append("camera_stall")
    report.update(issues=issues, complete=not issues)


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
                  stage="camera_start", requested_seconds=2 if demo else seconds,
                  tolerance_us=tolerance_us, matched_frames=0, physical_sync_accuracy_verified=False)
    _save(out, report)
    try:
        try:
            if demo:
                health, video = _demo(part, stem)
                report.update(video, band=health, start_us=100000, end_us=2100000)
            else:
                _live(part, stem, port, camera, seconds, backend, orbbec_sdk, uid, stream, report)
        finally:
            for sensor in ("emg", "imu"):
                raw = part / f"{sensor}.csv"
                if raw.exists():
                    raw.rename(part / f"session_wristband_{side}_{sensor}_{part.name}.csv")
        if backend == "orbbec":
            report["stage"] = "mux"
            _save(out, report)
            orbbec.mux(stem, report["playback_fps"])
        report["stage"] = "alignment"
        if all(report["band"][s]["samples"] for s in ("emg", "imu")):
            stats = align(part, out / "alignment.csv", side=side, view=view,
                          tolerance_us=tolerance_us, check_video=True,
                          window=(report["start_us"], report["end_us"]))
            if stats["frames"] != report["frames"]:
                raise OSError("Frame count differs from capture")
            report.update(stats)
        assess(report)
        if report["complete"] and backend == "orbbec":
            stem.with_suffix(".h264").unlink()
        report["stage"] = "finished"
        return report
    except BaseException as exc:
        report["complete"] = False
        report["error"] = type(exc).__name__
        raise
    finally:
        _save(out, report)
