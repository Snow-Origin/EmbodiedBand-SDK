"""Rebuild a session in a fresh directory. Never promote recovered data to a pass."""
import csv
import json
from pathlib import Path
import shutil

from . import orbbec
from .replay import SIDES, VIEWS, align, check_count


def _lines(file):
    # Our recorder only writes single-line numeric records. A torn final write is unsafe.
    for line in file:
        if line.endswith("\n"):
            yield line


def _copy_pts(source, target, size):
    count = total = 0
    previous = fps = None
    with source.open(encoding="utf-8-sig") as src, target.open("x", newline="") as dst:
        rows = csv.DictReader(_lines(src))
        writer = csv.DictWriter(dst, fieldnames=rows.fieldnames or [])
        writer.writeheader()
        for row in rows:
            stamp = int(row["timestamp_us"])
            if previous is not None and stamp <= previous:
                raise ValueError("Non-increasing camera timestamp")
            previous = stamp
            if size is not None:
                length = int(row["payload_bytes"])
                if length <= 0:
                    raise ValueError("Invalid payload length")
                if total + length > size:
                    break
                total += length
                if row.get("fps"):
                    if fps is not None and fps != int(row["fps"]):
                        raise ValueError("Changing frame rate")
                    fps = int(row["fps"])
            writer.writerow(row)
            count += 1
    if not count:
        raise ValueError("No intact frames to recover")
    return count, total, fps


def recover(session, output, *, fps=None):
    """Recover the indexed prefix of an interrupted capture, without accessing devices."""
    session, output = Path(session), Path(output)
    original = json.loads((session / "quality.json").read_text(encoding="utf-8"))
    side, view = original["side"], original["view"]
    if side not in SIDES or view not in VIEWS:
        raise ValueError("Invalid side or view")
    source = session / "part0001"
    name = f"session_camera_{view}_part0001"
    raw = source / (name + ".h264")
    size = raw.stat().st_size if raw.is_file() else None
    output.mkdir(parents=True, exist_ok=False)
    dest = output / "part0001"
    dest.mkdir()
    report = dict(source=original["source"], side=side, view=view, complete=False, recovered=True,
                  physical_sync_accuracy_verified=False, stage="recovery")
    try:
        pts = name + "_pts.csv"
        count, total, recorded_fps = _copy_pts(source / pts, dest / pts, size)
        stem = dest / name
        if size is not None:
            if fps is None:
                fps = recorded_fps or original.get("playback_fps")
            if not isinstance(fps, int) or not 0 < fps <= 1000:
                raise ValueError("Provide --fps for a recording without a stored frame rate")
            if recorded_fps and fps != recorded_fps:
                raise ValueError("Conflicting recorded frame rate")
            report.update(playback_fps=fps, unused_raw_bytes=size - total)
            copy = stem.with_suffix(".h264")
            with raw.open("rb") as src, copy.open("xb") as dst:
                while total:
                    block = src.read(min(total, 1024 * 1024))
                    if not block:
                        raise OSError("Raw stream shortened during recovery")
                    dst.write(block)
                    total -= len(block)
            orbbec.mux(stem, fps)
        else:
            shutil.copyfile(source / (name + ".mp4"), stem.with_suffix(".mp4"))
        check_count(stem.with_suffix(".mp4"), count)
        if size is not None:
            copy.unlink()
        report.update(frames=count, stage="video_only")
        for sensor in ("emg", "imu"):
            filename = f"session_wristband_{side}_{sensor}_part0001.csv"
            path = source / filename
            if not path.exists():
                path = source / (sensor + ".csv")
            if path.is_file():
                with path.open(encoding="utf-8-sig") as src, (dest / filename).open("x") as dst:
                    dst.writelines(_lines(src))
        if all((dest / f"session_wristband_{side}_{s}_part0001.csv").exists() for s in ("emg", "imu")):
            report["stage"] = "alignment"
            report.update(align(dest, output / "alignment.csv", side=side, view=view,
                                tolerance_us=original.get("tolerance_us", 5000)))
            report["stage"] = "recovered"
        return report
    except BaseException as exc:
        report["error"] = type(exc).__name__
        raise
    finally:
        (output / "quality.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
