"""Streaming quality checks in native ADC codes. No samples are retained."""
from math import sqrt
from time import monotonic


class Quality:
    def __init__(self, sensors=("emg", "imu"), *, start=None):
        self.start = monotonic() if start is None else start
        self.counts = dict.fromkeys(sensors, 0)
        self.last = dict.fromkeys(sensors)
        self.gaps = dict.fromkeys(sensors, 0)
        self.interruptions = dict.fromkeys(sensors, 0)
        self.silent = set()
        self.rails = set()
        self.sums = [0] * 16
        self.squares = [0] * 16
        self.aligned = dict.fromkeys(sensors, 0)
        self.sources = {name: set() for name in sensors}
        self.first_sync = {}
        self.last_sync = {}
        self.time_errors = dict.fromkeys(sensors, 0)
        self.elapsed_us = dict.fromkeys(sensors, 0)
        self.previous = {}

    def check(self, now):
        """Return only newly missing/stalled streams so alerts do not repeat."""
        alerts = []
        for sensor, last in self.last.items():
            if now - (self.start if last is None else last) >= 3 and sensor not in self.silent:
                self.silent.add(sensor)
                self.interruptions[sensor] += 1
                alerts.append(sensor)
        return alerts

    def add(self, block, now=None):
        now = monotonic() if now is None else now
        sensor = block.kind
        self.check(now)
        self.silent.discard(sensor)
        self.last[sensor] = now
        self.counts[sensor] += len(block.values)
        self.gaps[sensor] += int(block.gap_before)
        for t in block.device_time_us:
            if sensor in self.previous:
                delta = (t - self.previous[sensor]) % 2**32
                if not 0 < delta < 2**31:
                    self.time_errors[sensor] += 1
                else:
                    self.elapsed_us[sensor] += delta
            self.previous[sensor] = t
        if block.host_time_us:
            self.sources[sensor].add(block.sync_source)
            self.aligned[sensor] += len(block.host_time_us)
            self.first_sync.setdefault(sensor, block.host_time_us[0])
            self.last_sync[sensor] = block.host_time_us[-1]
        if sensor == "emg":
            for row in block.values:
                for i, value in enumerate(row):
                    self.sums[i] += value
                    self.squares[i] += value * value
                    if value in (-8388608, 8388607):
                        self.rails.add(i + 1)

    def report(self, now=None, *, rejected=0):
        now = monotonic() if now is None else now
        self.check(now)
        result = {"complete": not rejected, "rejected": rejected}
        for name, n in self.counts.items():
            state = "missing" if not n else "stalled" if name in self.silent else "updating"
            if state != "updating" or self.interruptions[name] or self.gaps[name] or self.time_errors[name]:
                result["complete"] = False
            rate = None
            if n > 1 and not self.time_errors[name]:
                rate = round((n - 1) * 1_000_000 / self.elapsed_us[name], 3)
            result[name] = dict(state=state, samples=n, gaps=self.gaps[name],
                                sample_rate_hz=rate,
                                interruptions=self.interruptions[name], time_errors=self.time_errors[name],
                                age_s=None if not n else round(now - self.last[name], 4),
                                sync_sources=sorted(self.sources[name]), aligned_samples=self.aligned[name], first_host_us=self.first_sync.get(name),
                                last_host_us=self.last_sync.get(name))
        n = self.counts.get("emg", 0)
        if n:
            rms = [sqrt(n * ss - s * s) / n for s, ss in zip(self.sums, self.squares)]
            result["emg"].update(rms=rms, rail_channels=sorted(self.rails),
                                 flat_channels=[i+1 for i, r in enumerate(rms) if n >= 2 and r == 0])
        return result
