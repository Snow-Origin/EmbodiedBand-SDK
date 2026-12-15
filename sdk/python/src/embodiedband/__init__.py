"""Single-band USB capture and replay."""
import csv
from pathlib import Path
from time import monotonic

import serial
from serial.tools import list_ports

from .usb import Block, Decoder, command

__all__ = ["Band", "Block", "Recorder", "ports"]


def ports():
    """List serial port names without sending discovery traffic."""
    return [p.device for p in sorted(list_ports.comports())]


class Band:
    def __init__(self, *, port=None, replay=None, expected_id=None):
        self._port = port
        self._replay = replay
        self._expected_id = expected_id
        self._serial = None
        self._decoder = Decoder(probe=port is not None)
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

    def __enter__(self):
        if self._used:
            raise RuntimeError("Create a new Band for each session")
        self._used = True
        if self._replay is not None:
            return self
        self._serial = serial.Serial(self._port, 115200, timeout=0.1, write_timeout=1)
        try:
            deadline = monotonic() + 3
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

    def stream(self, sensors=("emg", "imu"), *, seconds=None, stop=None):
        """Read continuously. The consumer must keep draining the iterator."""
        if not sensors or set(sensors) - {"emg", "imu"}:
            raise ValueError("Choose emg and/or imu")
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
    def __init__(self, directory):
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
            self._writers[kind].writerow(["seq", "index", "device_time_us", "gap_before", *fields])
        for i, row in enumerate(block.values):
            seq = (block.seq + i) % 65536 if kind == "emg" else block.seq
            meta = ([block.status[i]] if kind == "emg"
                    else [block.mag_time_us[i], block.time_flags[i]])
            self._writers[kind].writerow([seq, i, block.device_time_us[i],
                                          int(i == 0 and block.gap_before), *meta, *row])
        self.counts[kind] += len(block.values)
        self.gaps += int(block.gap_before)

    def __exit__(self, *args):
        for f in self._files.values():
            f.close()
