"""XJ002 USB capture and replay."""
import csv
from dataclasses import replace
import warnings
from pathlib import Path
from time import monotonic

import serial
from serial.tools import list_ports

from .usb import Block, Decoder, command

from .device import DeviceInfo, Query
from .quality import Quality
from .clock import Clock
from .pair import record_pair

__all__ = ["Band", "Block", "Recorder", "ports", "DeviceInfo", "Quality", "discover", "record_pair"]


def ports():
    """List serial port names without sending discovery traffic."""
    return [p.device for p in sorted(list_ports.comports())]


def discover(candidates=None):
    """Probe matching USB serial ports or explicit candidates without claiming the device."""
    if candidates is None:
        candidates = [p.device for p in list_ports.comports() if (p.vid, p.pid) == (0x303A, 0x1001)]
    if isinstance(candidates, str):
        candidates = [candidates]
    found = []
    for port in dict.fromkeys(candidates):
        band = Band.connect(port=port)
        try:
            band._open(claim=False, timeout=1.0)
            found.append(band.query_info())
        except (OSError, ValueError) as error:
            warnings.warn(f"{port}: {error}", RuntimeWarning)
        finally:
            if band._serial is not None:
                band._serial.close()
    return found


class Band:
    def __init__(self, *, port=None, replay=None, expected_id=None):
        self._port = port
        self._replay = replay
        self._expected_id = expected_id
        self._serial = None
        self._decoder = Decoder(probe=port is not None, on_control=self._control)
        self._query = self._quality = self._end = None
        self.clock = None
        self._used = False

    @classmethod
    def connect(cls, *, port, transport="usb", expected_id=None):
        if transport != "usb" or not port:
            raise ValueError("Specify a native USB serial port")
        return cls(port=port, expected_id=expected_id)

    @classmethod
    def replay(cls, path):
        return cls(replay=Path(path))

    @property
    def device_id(self):
        device = self._decoder.device
        return device.hex() if device else None

    @property
    def rejected(self):
        return self._decoder.rejected

    def _read(self):
        return self._serial.read(min(16384, self._serial.in_waiting or 1))

    def _control(self, stream, payload):
        if stream == 10 and self._query:
            self._query.accept(payload)
        if stream == 3 and self.clock:
            reply = self.clock.handle(payload)
            if reply:
                self._serial.write(command(3, self._decoder.device, reply))

    def query_info(self):
        """Query status before capture. Samples during the query are discarded."""
        if self._serial is None or self._quality:
            raise RuntimeError("Query after opening USB and before starting capture")
        query = self._query = Query(self._port, self._decoder.device)
        try:
            for request in (b"\x01\x01", query.code_request):
                self._serial.write(command(10, self._decoder.device, request))
            start = monotonic()
            deadline = start + 1.8
            while monotonic() < deadline:
                if not query.got_hand and not query.legacy_requested and monotonic() - start >= .65:
                    query.legacy_requested = True
                    self._serial.write(command(10, self._decoder.device, query.hand_request))
                for block in self._decoder.feed(self._read()):
                    query.power(block)
                if query.got_status and query.got_hand and query.got_power:
                    break
            if not query.got_status:
                raise TimeoutError("No valid 69-byte USB wristband status")
            return query.info
        finally:
            self._query = None

    def __enter__(self):
        return self._open(claim=True, timeout=3)

    def _open(self, *, claim, timeout):
        if self._used:
            raise RuntimeError("Create a new Band for each session")
        self._used = True
        if self._replay is not None:
            return self
        self._serial = serial.Serial(self._port, 115200, timeout=0.1, write_timeout=1)
        try:
            deadline = monotonic() + timeout
            retry_at = 0
            while self.device_id is None:
                now = monotonic()
                if now >= deadline:
                    raise TimeoutError("No wired wristband response. Check USB mode and port.")
                if now >= retry_at:
                    self._serial.write(command(4))
                    retry_at = now + 0.5
                list(self._decoder.feed(self._read()))
            if self._expected_id is not None and self.device_id != self._expected_id.lower():
                raise ConnectionError("Device changed. Recheck the selected port.")
            if claim:
                self._serial.write(command(7, self._decoder.device, b"\x01\x01"))
            self._renew_at = monotonic() + 4
            return self
        except BaseException:
            self._serial.close()
            self._serial = None
            raise

    def __exit__(self, exc_type, exc, tb):
        if self._serial is not None:
            try:
                self._serial.write(command(7, self._decoder.device, b"\x01\x02"))
            except OSError:
                if exc_type is None:
                    raise
            finally:
                self._serial.close()
                self._serial = None

    def health(self):
        """Report on the active or most recently finished stream."""
        if self._quality is None:
            raise RuntimeError("Start streaming first")
        return self._quality.report(monotonic() if self._end is None else self._end, rejected=self.rejected)

    def stream(self, sensors=("emg", "imu"), *, seconds=None, stop=None, sync=False):
        """Read continuously. The consumer must keep draining the iterator."""
        sensors = tuple(sensors)
        if not sensors or set(sensors) - {"emg", "imu"}:
            raise ValueError("Choose emg and/or imu")
        if sync and self._replay is not None:
            raise ValueError("USB synchronization requires a live device")
        if sync:
            self.clock = Clock(self.clock.epoch_offset_us if self.clock else None)
        else:
            self.clock = None
        self._quality = Quality(sensors, start=monotonic())
        self._end = None
        try:
            for block in self._blocks(sensors, seconds, stop):
                if self.clock:
                    times = self.clock.map_times(block.device_time_us, block.kind)
                    if times:
                        block = replace(block, host_time_us=times, sync_rtt_us=self.clock.rtt_us)
                self._quality.add(block, monotonic())
                yield block
        finally:
            self._end = monotonic()

    def _blocks(self, sensors, seconds, stop):
        if self._replay is not None:
            with self._replay.open(encoding="ascii") as f:
                for line in f:
                    for block in self._decoder.feed(bytes.fromhex(line)):
                        if block.kind in sensors:
                            yield block
            if self._decoder.buffer or self.rejected or not self.device_id:
                raise ValueError("Corrupt or incomplete replay")
            return
        if self._serial is None:
            raise RuntimeError("Use 'with Band.connect(...) as band'")
        start = last = monotonic()
        chunk = b""
        while stop is None or not stop.is_set():
            now = monotonic()
            for sensor in self._quality.check(now):
                warnings.warn(f"{sensor}: no samples for 3 seconds", RuntimeWarning)
            if seconds is not None and now - start >= seconds:
                return
            if now - last >= 3:
                raise TimeoutError("No valid samples for 3 seconds")
            if now >= self._renew_at:
                self._serial.write(command(4, self._decoder.device))
                self._renew_at = now + 4
            for block in self._decoder.feed(chunk):
                if block.kind in sensors:
                    last = monotonic()
                    yield block
            chunk = self._read()


class Recorder:
    """Create one CSV per received signal, without overwriting existing files."""
    def __init__(self, directory, *, sync=False, pose=False):
        self.pose = pose
        self.sync = sync
        self.directory = Path(directory)
        self._files = {}
        self._writers = {}
        self.counts = {"emg": 0, "imu": 0}
        self.gaps = 0

    def __enter__(self):
        self.directory.mkdir(parents=True, exist_ok=True)
        if any((self.directory / f"{kind}.csv").exists() for kind in self.counts):
            raise FileExistsError("Choose an unused recording directory")
        return self

    def write(self, block):
        kind = block.kind
        if kind not in self._writers:
            f = (self.directory / f"{kind}.csv").open("x", newline="", encoding="utf-8")
            self._files[kind] = f
            self._writers[kind] = csv.writer(f)
            fields = (["status_hex"] + [f"ch{i}" for i in range(1, 17)] if kind == "emg"
                      else "mag_time_us time_flags ax ay az gx gy gz mx my mz".split())
            if self.pose and kind == "imu":
                fields.extend("qw qx qy qz heading_unc_deg mag_gain8".split())
            if self.sync:
                fields.extend(("host_time_us", "sync_rtt_us"))
            self._writers[kind].writerow(["seq", "index", "device_time_us", "gap_before", *fields])
        for i, row in enumerate(block.values):
            seq = (block.seq + i) % 65536 if kind == "emg" else block.seq
            meta = ([block.status[i]] if kind == "emg"
                    else [block.mag_time_us[i], block.time_flags[i]])
            alignment = []
            if self.pose and kind == "imu":
                alignment.extend((*block.q15[i], block.heading_unc_deg[i], block.mag_gain8[i]))
            if self.sync:
                alignment.extend([block.host_time_us[i] if block.host_time_us else None, block.sync_rtt_us])
            self._writers[kind].writerow([seq, i, block.device_time_us[i],
                                          int(i == 0 and block.gap_before), *meta, *row, *alignment])
        self.counts[kind] += len(block.values)
        self.gaps += int(block.gap_before)

    def __exit__(self, *args):
        for f in self._files.values():
            f.close()
