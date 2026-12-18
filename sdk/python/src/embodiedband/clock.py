"""V1.68 live time exchange. Only matched, recent results can timestamp samples."""
from collections import deque
from dataclasses import dataclass, replace
import struct
from time import perf_counter_ns, time_ns


class Clock:
    def __init__(self, epoch_offset_us=None):
        self.epoch_offset_us = (time_ns() // 1000 - perf_counter_ns() // 1000
                                if epoch_offset_us is None else epoch_offset_us)
        self.pending = self.mapping = None
        self.accepted = 0
        self.rtt_us = None
        self._last = {}

    def host_now_us(self):
        """Use the same high-resolution counter as the band time exchange."""
        return perf_counter_ns() // 1000 + self.epoch_offset_us

    def handle(self, payload, *, received=None):
        now = perf_counter_ns() // 1000 if received is None else received
        if received is not None and not 0 <= perf_counter_ns() // 1000 - received <= 500000:
            return
        if len(payload) == 13 and payload[:3] == b"\xdd\x01\x40":
            seq, start = struct.unpack_from("<Hq", payload, 3)
            if start < 0:
                return
            if self.mapping and start < self.mapping[0]:
                self.mapping = None  # A device restart invalidates the old epoch.
                self._last.clear()
            self.pending = (seq, start, now)
            return b"\xdd\x01\x41" + payload[3:] + struct.pack(
                "<qq", now + self.epoch_offset_us, self.host_now_us())
        if len(payload) == 37 and payload[:3] == b"\xdd\x01\x42" and self.pending:
            seq, ref, offset, rtt, aligned = struct.unpack_from("<Hqqqq", payload, 3)
            expected, start, sent = self.pending
            if (seq == expected and 0 <= now - sent <= 500_000 and
                    0 <= rtt <= ref - start <= 500_000 and aligned == ref + offset
                    and abs(aligned - (now + self.epoch_offset_us)) <= 500_000):
                self.pending = None
                self.mapping = (ref, aligned, now)
                self.rtt_us = rtt
                self.accepted += 1

    def map_times(self, times, stream="emg"):
        if not self.mapping or not times:
            return ()
        ref, aligned, received = self.mapping
        if not 0 <= perf_counter_ns() // 1000 - received <= 3_000_000:
            return ()
        # Extend the sample counter about the nearest 64-bit device reference.
        deltas = tuple(((t - ref + 2**31) % 2**32) - 2**31 for t in times)
        if any(abs(d) > 4_000_000 for d in deltas):
            return ()
        if any(b <= a for a, b in zip(deltas, deltas[1:])):
            return ()
        # Bound changes to the estimated offset, so a new result cannot invert
        # consecutive samples. Never repair an out-of-order device timestamp.
        previous = self._last.get(stream)
        mapped = []
        for d in deltas:
            device = ref + d
            offset = aligned - ref
            if previous:
                step = device - previous[0]
                if step <= 0:
                    return ()
                limit = step // 10
                offset = min(previous[1] + limit, max(previous[1] - limit, offset))
            mapped.append(device + offset)
            previous = (device, offset)
        self._last[stream] = previous
        return tuple(mapped)


@dataclass(frozen=True)
class _Anchor:
    seq: int
    ref: int
    offset: int
    rtt: int
    received: int
    source: str
    start: int
    initial: int

    def offset_at(self, device):
        limit = (device - self.start) // (10 if self.source == "legacy" else 2000)
        return self.initial + max(-limit, min(limit, self.offset - self.initial))


class WifiClock(Clock):
    """One UDP lease. Stamp validated blocks at ingress, before reordering."""
    def __init__(self, epoch_offset_us=None):
        super().__init__(epoch_offset_us)
        self.history = deque(maxlen=512)
        self.quality = self.high = None

    def handle(self, payload, received=None):
        now = perf_counter_ns() // 1000 if received is None else received
        prev = self.history[-1] if self.history else None
        ptp = prev and prev.source != "legacy"
        if payload[:3] not in (b"\xdd\x01\x43", b"\xdd\x01\x44"):
            if ptp:
                return  # After PTP lock the lease cannot fall back to host time.
            before = self.accepted
            reply = super().handle(payload, received=now)
            if not self.mapping:
                self.history.clear()
            if before == self.accepted:
                return reply
            source = "legacy"
        else:
            if len(payload) != 37:
                return
            source = "ptp" if payload[2] == 0x43 else "ptp_holdover"
        seq, ref, offset, rtt, aligned = struct.unpack_from("<H4q", payload, 3)
        start, initial = ref, offset
        if source == "legacy":
            if prev and 0 < ref-prev.ref < 3000000 and now-prev.received < 3000000:
                initial = prev.offset_at(ref)
        else:
            if (not 0 <= ref <= 10**15 or aligned != ref + offset
                    or not 946684800000000 <= aligned < 7258118400000000
                    or not 0 <= rtt <= 120000
                    or (source == "ptp_holdover") != (rtt > 40000)):
                return
            if prev and (not 0 < (seq-prev.seq) % 65536 < 32768
                        or ref <= prev.ref or now < prev.received):
                return
            continuous = ptp and ref-prev.ref < 3000000 and now-prev.received < 3000000
            if source == "ptp_holdover":
                if (not continuous or not self.quality
                        or now-self.quality.received > 5000000 or ref-self.quality.ref > 5000000
                        or abs(offset-prev.offset) > (ref-prev.ref)//10000 + 1):
                    return
            if not continuous:
                self.quality = None
                self.high = None
            else:
                if self.high is not None:
                    start = max(ref, self.high + 1)
                start = max(start, prev.start)
                initial = prev.offset_at(start)
            self.pending = None
            self.mapping = ref, aligned, now
            self.accepted += 1
            self.rtt_us = rtt
        while self.history and now-self.history[0].received > 12000000:
            self.history.popleft()
        entry = _Anchor(seq, ref, offset, rtt, now, source, start, initial)
        self.history.append(entry)
        if source == "ptp" and rtt <= 12000:
            self.quality = entry

    def stamp(self, block, received, replay):
        if not self.history or (block.kind == "imu" and any(not f & 1 for f in block.time_flags)):
            return block
        ref = self.history[-1].ref
        mapped, anchors = [], []
        for raw in block.device_time_us:
            device = ref + ((raw-ref+2**31) % 2**32) - 2**31
            if device <= ref + received-self.history[-1].received + 500000:
                self.high = max(self.high or 0, device)
            anchor = next((a for a in reversed(self.history)
                           if a.received <= received and a.start <= device), None)
            if not anchor:
                return block
            age, delta = received-anchor.received, device-anchor.ref
            if (delta >= 3000000 or delta > age + 500000 or
                    (age-delta > 8000000 if replay else age >= 3000000)):
                return block
            mapped.append(device + anchor.offset_at(device))
            anchors.append(anchor)
        # Block metadata cannot represent two clock domains. A holdover
        # anywhere in the block marks the entire block conservatively.
        if (any(a.source == "legacy" for a in anchors) and anchors[-1].source != "legacy"
                or any(b <= a for a, b in zip(mapped, mapped[1:]))):
            return block
        worst = max(anchors, key=lambda a: a.rtt)
        return replace(block, host_time_us=tuple(mapped), sync_rtt_us=worst.rtt,
                       sync_source=worst.source)
