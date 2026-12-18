"""Stream a part's PTS and sample tables without modifying the source."""
import csv
from contextlib import contextmanager
from itertools import tee
from pathlib import Path

import cv2

VIEWS = ("up", "left", "right", "depth_rgb")
SIDES = ("left", "right")
FIELDS = ("frame", "timestamp_us", "emg_row", "emg_delta_us", "imu_row", "imu_delta_us")


def _nearest(rows, frames, tolerance):
    """Merge sorted timestamps in constant space. Ignore receive-time fallback rows."""
    columns = set(rows.fieldnames or ())
    if "host_time_us" not in columns and not {"host_us", "time_valid"} <= columns:
        raise ValueError("Missing mapped time or validity field in wrist CSV")

    def valid():
        for index, row in enumerate(rows):
            if "time_valid" in row and row["time_valid"] != "1":
                continue
            stamp = row.get("host_time_us", row.get("host_us"))
            if stamp:
                yield int(stamp), index, row.get("gap_before", "0") != "0"

    points = valid()
    before = None
    after = next(points, None)
    for t in frames:
        while after and after[0] < t:
            before, after = after, next(points, None)
            if after and after[0] <= before[0]:
                raise ValueError("Non-increasing sample time")
        if after and after[0] == t:
            yield after[1], 0
        elif (before and after and not after[2] and after[1] == before[1] + 1
              and min(t - before[0], after[0] - t) <= tolerance):
            sample = min((before, after), key=lambda item: abs(item[0] - t))
            yield sample[1], sample[0] - t
        else:
            yield None, None


def _paths(part, side, view):
    if side not in SIDES or view not in VIEWS:
        raise ValueError("Unknown wrist or camera view")
    part = Path(part)
    suffix = f"_camera_{view}_{part.name}_pts.csv"
    matches = list(part.glob("*" + suffix))
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one *{suffix} inside the part directory")
    pts = matches[0]
    wrist = pts.name.removesuffix(suffix) + f"_wristband_{side}_"
    return (pts, part / f"{wrist}emg_{part.name}.csv", part / f"{wrist}imu_{part.name}.csv")


def replay(part, *, side, view="up", tolerance_us=5000):
    """Yield frame and zero-based wrist CSV row references from one unpacked part."""
    pts, emg, imu = _paths(part, side, view)
    if not 0 <= tolerance_us < float("inf"):
        raise ValueError("Invalid tolerance")
    with pts.open(encoding="utf-8-sig") as frames, emg.open(encoding="utf-8-sig") as muscle, \
            imu.open(encoding="utf-8-sig") as motion:
        ticks = (int(row["timestamp_us"]) for row in csv.DictReader(frames))
        rows, a, b = tee(ticks, 3)
        e = _nearest(csv.DictReader(muscle), a, tolerance_us)
        m = _nearest(csv.DictReader(motion), b, tolerance_us)
        previous = None
        for i, (t, x, y) in enumerate(zip(rows, e, m, strict=True)):
            if previous is not None and t <= previous:
                raise ValueError("Non-increasing frame time")
            previous = t
            yield dict(zip(FIELDS, (i, t, *x, *y)))


@contextmanager
def new_output(path, mode="x", **options):
    """Never clobber an existing file or leave a failed derived file behind."""
    path = Path(path)
    handle = path.open(mode, **options)
    try:
        with handle:
            yield handle
    except BaseException:
        path.unlink(missing_ok=True)
        raise


def check_count(path, count):
    video = cv2.VideoCapture(str(path))
    try:
        decoded = 0
        while video.read()[0]:
            decoded += 1
    finally:
        video.release()
    if count != decoded:
        raise OSError("Decoded frame count differs from PTS")


def align(part, output, *, side, view="up", tolerance_us=5000, check_video=False, window=None):
    """Save the replay index, optionally checking decoded MP4 count against PTS."""
    pts, _, _ = _paths(part, side, view)
    count = matched = 0
    inside = joint = longest = 0
    if window is not None:
        start, end = window
        if end <= start:
            raise ValueError("Invalid recording window")
        last = start
    with new_output(output, newline="", encoding="utf-8") as dest:
        writer = csv.DictWriter(dest, fieldnames=FIELDS)
        writer.writeheader()
        for row in replay(part, side=side, view=view, tolerance_us=tolerance_us):
            count += 1
            valid = row["emg_row"] is not None and row["imu_row"] is not None
            matched += valid
            stamp = row["timestamp_us"]
            if window is not None and start <= stamp < end:
                inside += 1
                joint += valid
                longest = max(longest, stamp - last)
                last = stamp
            writer.writerow(row)
        if not count:
            raise ValueError("Empty timestamp table")
        if check_video:
            check_count(pts.with_name(pts.name.removesuffix("_pts.csv") + ".mp4"), count)
    stats = dict(frames=count, matched_frames=matched, coverage=matched / count)
    if window is not None:
        stats.update(window_frames=inside, window_matched=joint,
                     window_coverage=joint / inside if inside else 0,
                     duration_us=end - start, actual_fps=inside * 1_000_000 / (end - start),
                     max_gap_us=max(longest, end - last), tail_gap_us=end - last)
    return stats
