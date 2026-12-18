"""Decode the native USB byte stream. One decoder belongs to one session."""
from dataclasses import dataclass, replace
import struct

from ._emg import unpack_emg
from ._imu import unpack_imu

UP = struct.Struct("<4sBB6sHIQH")
DOWN = struct.Struct("<4sBB6sH")


def command(stream, device=bytes(6), data=b""):
    return DOWN.pack(b"NBC1", 1, stream, device, len(data)) + data


@dataclass(frozen=True)
class Block:
    kind: str
    seq: int
    device_time_us: tuple[int, ...]
    values: tuple[tuple[int, ...], ...]
    gap_before: bool = False
    mag_time_us: tuple[int, ...] = ()
    time_flags: tuple[int, ...] = ()
    status: tuple[str, ...] = ()
    battery_mv: int | None = None
    battery_percent: float | None = None
    host_time_us: tuple[int, ...] = ()
    sync_rtt_us: int | None = None
    q15: tuple[tuple[int, ...], ...] = ()
    heading_unc_deg: tuple[int, ...] = ()
    mag_gain8: tuple[int, ...] = ()
    sync_source: str = "invalid"


def _emg_blocks(payload):
    frames = unpack_emg(payload)
    rows, times, status = [], [], []
    blocks = []
    for f in frames:
        seq, time_us = struct.unpack_from("<HI", f, 2)
        if rows and seq != (first + len(rows)) % 65536:
            blocks.append(Block("emg", first, tuple(times), tuple(rows), status=tuple(status)))
            rows, times, status = [], [], []
        if not rows:
            first = seq
        times.append(time_us)
        status.append((f[9:12] + f[36:39]).hex())
        rows.append(tuple(int.from_bytes(f[i:i+3], "big", signed=True)
                          for offset in (12, 39) for i in range(offset, offset + 24, 3)))
    blocks.append(Block("emg", first, tuple(times), tuple(rows), status=tuple(status)))
    return blocks


def _imu_block(payload):
    if len(payload) < 10 or payload[0] != 187 or payload[2] != 32 or not 6 <= payload[1] <= 11:
        raise ValueError("Unsupported IMU header")
    f = unpack_imu(payload, fixed_slots=True)
    seq, start, n = struct.unpack_from("<HIB", f, 3)
    header = 14 if f[1] == 6 else 20
    slots = max(10, n)
    if not 1 <= n <= 24 or len(f) != header + 37*slots + 1 or f[-1] != 85:
        raise ValueError("Invalid IMU frame")
    times, mag, flags = zip(*(struct.unpack_from("<IIB", f, header + 28*slots + i*9)
                              for i in range(n)))
    if times[0] != start or any(v & 192 or v & 9 == 9 or v & 18 == 18 for v in flags):
        raise ValueError("Invalid IMU timing")
    rows = tuple(struct.unpack_from("<9h", f, header + 20*i) for i in range(n))
    mv = int.from_bytes(f[10:12], "little")
    soc = int.from_bytes(f[14:16], "little") if header == 20 else 65535
    return Block("imu", seq, times, rows, mag_time_us=mag, time_flags=flags,
                 q15=tuple(struct.unpack_from("<4h", f, header + 20*slots + 8*i) for i in range(n)),
                 heading_unc_deg=tuple(f[header + 20*i + 18] for i in range(n)),
                 mag_gain8=tuple(f[header + 20*i + 19] for i in range(n)),
                 battery_mv=mv if 0 < mv < 65535 else None,
                 battery_percent=soc / 10 if 0 < mv < 65535 and soc <= 1000 else None)


class Decoder:
    def __init__(self, *, probe=False, on_control=None):
        self.on_control = on_control
        self.buffer = bytearray()
        self.rejected = 0
        self.device = None
        self._probe = probe
        self._expected = {}

    def feed(self, data):
        self.buffer.extend(data)
        buf = self.buffer
        while buf:
            pos = buf.find(b"NBU1")
            if pos < 0:
                del buf[:-3]
                return
            del buf[:pos]
            if len(buf) < UP.size:
                return
            _, version, stream, device, _, _, _, size = UP.unpack_from(buf)
            if version != 1 or stream not in (1, 2, 3, 4, 10) or size > 1408:
                del buf[0]
                self.rejected += 1
                continue
            end = UP.size + size
            if len(buf) < end:
                return
            body = bytes(buf[UP.size:end])
            if self.device is None and self._probe:
                del buf[:end]
                if (stream == 4 and size == 64 and body[:2] == b"\x01\x01"
                        and device != bytes(6) and not device[0] & 1):
                    self.device = device
                    return  # Leave coalesced data for the first stream read.
                continue
            if stream in (3, 10) and self.device == device and self.on_control:
                del buf[:end]
                self.on_control(stream, body)
                continue
            if stream not in (1, 2) or self.device not in (None, device):
                del buf[:end]
                continue
            try:
                blocks = _emg_blocks(body) if stream == 1 else [_imu_block(body)]
            except ValueError:
                self.rejected += 1
                del buf[0]
                continue
            del buf[:end]
            self.device = device
            for block in blocks:
                gap = self._expected.get(stream, block.seq) != block.seq
                step = len(block.values) if stream == 1 else 1
                self._expected[stream] = (block.seq + step) % 65536
                yield replace(block, gap_before=True) if gap else block
