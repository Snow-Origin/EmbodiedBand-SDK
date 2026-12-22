"""Two USB ports or two Wi-Fi bands sharing a single host receiver."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager
import json
from pathlib import Path
from threading import Event

from .clock import Clock
from ._radio import address_bytes

PAIR_TRANSPORTS = ("usb", "wifi")


def _validate(left, right):
    if left.transport != right.transport or left.transport not in PAIR_TRANSPORTS:
        raise ValueError("Use two USB bands or two ordinary Wi-Fi bands")
    if address_bytes(left.device_id) == address_bytes(right.device_id):
        raise ValueError("Select two distinct wristbands")
    if left.transport == "usb":
        if not left.port or not right.port or left.port == right.port:
            raise ValueError("Select two distinct USB ports")
    elif left.port or right.port:
        raise ValueError("Wi-Fi uses STA addresses, not serial ports")
    if left.transport == "wifi" and left.hand == right.hand == "unknown":
        return
    if (left.hand, right.hand) != ("left", "right"):
        raise ValueError("Provide verified left/right IDs or two Wi-Fi scan results with unknown sides")


@contextmanager
def open_pair(left, right):
    """Yield {side: (band, info)} after verifying both identities. Drain both concurrently."""
    from . import Band
    from ._wifi import Router

    _validate(left, right)
    with ExitStack() as sessions:
        targets = (left, right)
        bands = [Band.connect(transport=t.transport, port=t.port or None,
                              expected_id=t.device_id) for t in targets]
        if left.transport == "wifi":
            router = sessions.enter_context(Router([b._radio for b in bands]))
        for band in bands:
            sessions.enter_context(band)
        devices = {}
        identities = set()
        for band, target in zip(bands, targets):
            info = band.query_info()
            if (info.hand not in ("left", "right") or info.hand in devices
                    or target.hand not in ("unknown", info.hand)):
                raise ConnectionError("Missing, duplicate or mismatched hand identity")
            identity = info.factory_id or info.device_id
            if identity in identities:
                raise ConnectionError("Duplicate factory identity")
            identities.add(identity)
            devices[info.hand] = (band, info)
        anchor = Clock().epoch_offset_us
        for band in bands:
            band.clock = Clock(anchor)
        if left.transport == "wifi":
            router.streaming = True
        yield devices


def record_pair(left, right, directory, *, seconds=10, stop=None):
    """Record both sides concurrently. Preserve the healthy side after a link failure."""
    from . import Recorder

    if not 0 < seconds < float("inf"):
        raise ValueError("Duration must be positive and finite")
    _validate(left, right)
    root = Path(directory)
    if root.exists():
        raise FileExistsError("Choose a new recording directory")
    stop = stop or Event()

    def capture(band, info):
        error = None
        with Recorder(root/info.hand, sync=True) as rec:
            try:
                for block in band.stream(seconds=seconds, stop=stop, sync=True):
                    rec.write(block)
            except OSError as exc:
                error = str(exc)
        result = band.health()
        result.update(device_id=info.device_id, firmware=info.firmware, hand=info.hand,
                      transport=info.transport, factory_id=info.factory_id,
                      sync_results=band.clock.accepted, error=error)
        if error or stop.is_set():
            result["complete"] = False
        return result

    with open_pair(left, right) as devices:
        root.mkdir(parents=True, exist_ok=False)
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs = {side: pool.submit(capture, *args) for side, args in devices.items()}
            try:
                report = {side: job.result() for side, job in jobs.items()}
            except KeyboardInterrupt:
                stop.set()
                report = {side: job.result() for side, job in jobs.items()}
        streams = [side[k] for side in report.values() for k in ("emg", "imu")]
        overlap = 0
        domains = {"ptp" if source == "ptp_holdover" else source
                   for s in streams for source in s["sync_sources"]}
        if len(domains) == 1 and all(s["aligned_samples"] for s in streams):
            overlap = max(0, min(s["last_host_us"] for s in streams)
                          - max(s["first_host_us"] for s in streams))
        report.update(transport=left.transport, overlap_us=overlap, synchronized=overlap > 0,
                      complete=all(side["complete"] for side in report.values()))
        (root/"session.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
