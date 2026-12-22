"""Bounded, independent EMG sample and IMU packet windows for ordinary UDP."""
from collections import deque
from dataclasses import replace
from heapq import heappop, heappush
import struct

from ._radio import Receiver
from .usb import _emg_blocks, _imu_block


def imu_blocks(data):
    if not data.startswith(b"IR\x01"):
        return [_imu_block(data)]
    blocks = []
    pos = 3
    while pos + 2 <= len(data) and len(blocks) < 4:
        size = int.from_bytes(data[pos:pos+2], "little")
        pos += 2
        if pos + size > len(data):
            raise ValueError("Truncated IMU replay")
        block = _imu_block(data[pos:pos+size])
        if blocks and (block.seq - blocks[-1].seq) % 65536 != 1:
            raise ValueError("Non-contiguous IMU replay")
        blocks.append(block)
        pos += size
    if not blocks or pos != len(data):
        raise ValueError("Invalid IMU replay length")
    return blocks


class _Window:
    def __init__(self, imu, send):
        self.imu, self.send = imu, send
        self.capacity, self.segment, self.interval = (512, 4, .010) if imu else (16384, 200, .045)
        self.cursor = self.high = None
        self.pending = []
        self.covered = set()
        self.requests = deque(maxlen=self.capacity)
        self.retries = []
        self.deadline = None
        self.next_send = 0
        self.last_input = 0

    def add(self, block, now, clock, received):
        if self.high is None:
            self.cursor = self.high = block.seq
        # Work in extended sequence space. high is one beyond the latest data.
        start = self.high + ((block.seq-self.high+32768) % 65536) - 32768
        end = start + (1 if self.imu else len(block.values))
        if end <= self.cursor or all(i in self.covered for i in range(max(start, self.cursor), end)):
            return
        if start > self.high:
            first = max(self.high, start-self.capacity+1)
            for last in range(start-1, first-1, -self.segment):
                self.requests.append((max(first, last-self.segment+1), last, now+8, 0))
        # Whole encoded EMG blocks may overlap either edge of an existing
        # block. Retain only previously unseen runs, including across wrap.
        pos = max(start, self.cursor)
        while pos < end:
            if pos in self.covered:
                pos += 1
                continue
            limit = pos + 1
            # Only data below the old high-water mark fills a known gap.
            while limit < end and limit != self.high and limit not in self.covered:
                limit += 1
            part = block if pos == start else Receiver._trim(block, pos-start)
            if limit < end:
                n = limit-pos
                part = replace(part, values=part.values[:n], status=part.status[:n],
                               device_time_us=part.device_time_us[:n], host_time_us=part.host_time_us[:n])
            if clock:
                part = clock.stamp(part, received, pos < self.high)
            heappush(self.pending, (pos, limit, now, part))
            self.covered.update(range(pos, limit))
            pos = limit
        self.high = max(self.high, end)
        self.last_input = now

    def request(self, now):
        if now < self.next_send:
            return
        while self.requests or (self.retries and self.retries[0][0] <= now):
            if self.requests:
                first, last, deadline, attempt = self.requests.popleft()
            else:
                _, first, last, deadline, attempt = heappop(self.retries)
            first = max(first, self.cursor, self.high-self.capacity)
            while first <= last and first in self.covered:
                first += 1
            if first > last or now >= deadline:
                continue
            while last in self.covered:
                last -= 1
            kind = (2 if first == last else 4) if self.imu else 1
            self.send(struct.pack("<BBBHHB", 238, 1, kind, first & 65535, last & 65535, 85))
            self.next_send = now + min(.12, self.interval + .01*attempt)
            due = now + min(2., .2 * 2**attempt)
            if due < deadline and len(self.retries) < self.capacity:
                heappush(self.retries, (due, first, last, deadline, attempt+1))
            break

    def flush(self, now, force):
        ready = []
        while self.pending:
            first, end, _, block = self.pending[0]
            gap = first != self.cursor
            if gap and self.deadline is None:
                # Partial replies can move the head. Never restart the wait
                # for a still-missing prefix when a later packet arrives.
                self.deadline = min(row[2] for row in self.pending) + 8
            if gap and not force and self.high-self.cursor < self.capacity and now < self.deadline:
                self.request(now)
                break
            heappop(self.pending)
            self.covered.difference_update(range(first, end))
            self.cursor = end
            self.deadline = None
            ready.append(replace(block, gap_before=True) if gap else block)
        if not self.pending:
            self.requests.clear()
            self.retries.clear()
        return ready


class WifiReceiver:
    def __init__(self, send):
        self.windows = {1: _Window(False, send), 2: _Window(True, send)}
        self.rejected = 0

    def feed(self, stream, data, now, clock=None, received=None):
        try:
            blocks = imu_blocks(data) if stream == 2 else _emg_blocks(data)
        except ValueError:
            self.rejected += 1
            return []
        for block in blocks:
            self.windows[stream].add(block, now, clock, received)
        return self.flush(now)

    def flush(self, now, force=False):
        return [block for window in self.windows.values() for block in window.flush(now, force)]

    def buffered_since(self, sensor):
        window = self.windows[1 if sensor == "emg" else 2]
        return window.last_input if window.pending else None
