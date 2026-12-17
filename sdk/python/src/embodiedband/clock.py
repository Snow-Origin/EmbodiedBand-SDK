"""V1.68 live time exchange. Only matched, recent results can timestamp samples."""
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

    def handle(self, payload):
        now = perf_counter_ns() // 1000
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
