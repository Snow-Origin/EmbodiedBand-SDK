"""Concurrent direct USB recording with independently verified identities."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import json
from pathlib import Path
from threading import Event

from .clock import Clock


def record_pair(left, right, directory, *, seconds=10, stop=None):
    """Record discovered left/right devices; retain both sides even if a port fails."""
    from . import Band, Recorder

    if not 0 < seconds < float("inf"):
        raise ValueError("Duration must be positive and finite")
    if left.transport != "usb" or right.transport != "usb":
        raise ValueError("record_pair expects two USB devices. Use separate Band sessions for radio.")
    if (left.hand != "left" or right.hand != "right" or left.port == right.port
            or left.device_id.lower() == right.device_id.lower()):
        raise ValueError("Select two distinct wristbands with confirmed left and right IDs")
    root = Path(directory)
    root.mkdir(parents=True, exist_ok=False)
    stop = stop or Event()
    epoch_offset = Clock().epoch_offset_us

    def capture(band, info):
        error = None
        band.clock = Clock(epoch_offset)
        with Recorder(root/info.hand, sync=True) as rec:
            try:
                for block in band.stream(seconds=seconds, stop=stop, sync=True):
                    rec.write(block)
            except OSError as exc:
                error = str(exc)
        result = band.health()
        result.update(device_id=info.device_id, firmware=info.firmware,
                      sync_results=band.clock.accepted, error=error)
        if error or stop.is_set():
            result["complete"] = False
        return result

    with ExitStack() as sessions:
        devices = {}
        for target in (left, right):
            band = sessions.enter_context(Band.connect(port=target.port, expected_id=target.device_id))
            info = band.query_info()
            if info.hand != target.hand:
                raise ConnectionError(f"Hand identity changed on {target.port}")
            devices[info.hand] = (band, info)
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs = {side: pool.submit(capture, *args) for side, args in devices.items()}
            try:
                report = {side: job.result() for side, job in jobs.items()}
            except KeyboardInterrupt:
                stop.set()
                report = {side: job.result() for side, job in jobs.items()}
        streams = [side[k] for side in report.values() for k in ("emg", "imu")]
        overlap = 0
        if all(s["aligned_samples"] for s in streams):
            overlap = max(0, min(s["last_host_us"] for s in streams)
                          - max(s["first_host_us"] for s in streams))
        report.update(overlap_us=overlap, synchronized=overlap > 0,
                      complete=all(side["complete"] for side in report.values()))
        (root/"session.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
