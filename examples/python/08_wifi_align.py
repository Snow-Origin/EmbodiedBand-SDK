"""Index a dual Wi-Fi recording by host time, or try --demo without devices."""
import argparse
from bisect import bisect_left
from array import array
import csv
from dataclasses import dataclass, field
import json
from pathlib import Path

KEYS = ("left_emg", "right_emg", "left_imu", "right_imu")


@dataclass
class Stream:
    times: array = field(default_factory=lambda: array("q"))
    rows: array = field(default_factory=lambda: array("q"))
    breaks: set = field(default_factory=set)
    total: int = 0
    gaps: int = 0

    def add(self, stamp, gap):
        self.gaps += int(gap)
        if stamp is not None:
            if self.times and stamp <= self.times[-1]:
                raise ValueError("Non-increasing host time. Split the session before alignment.")
            if gap or (self.rows and self.total != self.rows[-1] + 1):
                self.breaks.add(len(self.rows))
            self.times.append(stamp)
            self.rows.append(self.total)
        self.total += 1

    def nearest(self, t, limit):
        j = bisect_left(self.times, t)
        if j < len(self.times) and self.times[j] == t:
            return self.rows[j], 0
        if not j or j == len(self.times) or j in self.breaks:
            return None, None
        k = min((j-1, j), key=lambda i: abs(self.times[i] - t))
        delta = self.times[k] - t
        return (self.rows[k], delta) if abs(delta) <= limit else (None, None)


def load(root):
    streams = {}
    domains = set()
    if root:
        meta = json.loads((root / "session.json").read_text(encoding="utf8"))
        if meta["transport"] != "wifi":
            raise ValueError("Choose the root recorded by 06_dual.py --transport wifi")
    for index, key in enumerate(KEYS):
        side, kind = key.split("_")
        stream = streams[key] = Stream()
        if root:
            with (root / side / (kind + ".csv")).open(encoding="utf-8-sig") as f:
                for row in csv.DictReader(f):
                    raw = row["host_time_us"]
                    if raw:
                        source = row.get("sync_source", "legacy")
                        domains.add("ptp" if source == "ptp_holdover" else source)
                        if source not in ("legacy", "ptp", "ptp_holdover") or len(domains) > 1:
                            raise ValueError("Mixed or unknown time sources. Split by clock domain before alignment.")
                    stream.add(int(raw) if raw else None, int(row["gap_before"]) != 0)
        else:
            step = 500 if kind == "emg" else 5000
            for t in range(0, 10_000_000, step):
                missing = index == 1 and 4_000_000 <= t < 4_500_000
                stream.add(None if missing else 1_000_000 + t + index * 40 + (t // 100000 if index else 0),
                           index == 1 and t == 4_500_000)
    return streams


def timeline(streams, output):
    # Each strip represents only mapped samples. Breaks and invalid spans stay blank.
    start = min(s.times[0] for s in streams.values() if s.times)
    span = max(1, max(s.times[-1] for s in streams.values() if s.times) - start)
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="285" font-family="sans-serif" fill="#102c41">',
           '<rect width="100%" height="100%" fill="#f5f9fb"/>',
           '<text x="24" y="34" font-size="20" font-weight="bold">Wi-Fi   /   Mapped samples by host time</text>']
    for tick in range(6):
        x = 164 + tick * 120
        svg.append(f'<text x="{x}" y="257" text-anchor="middle">{span*tick/5e6:.2f}s</text>')
    for i, (key, s) in enumerate(streams.items()):
        y = 65 + 44*i
        svg.append(f'<text x="24" y="{y+16}">{key}</text>')
        svg.append(f'<rect x="164" y="{y}" width="600" height="20" fill="#dce4e9"/>')
        if s.times:
            a = 0
            for b in [*sorted(s.breaks), len(s.times)]:
                if b > a:
                    x = (s.times[a] - start)*600/span + 164
                    w = max(.5, (s.times[b-1] - s.times[a])*600/span)
                    svg.append(f'<rect x="{x:.2f}" y="{y}" width="{w:.2f}" height="20" fill="#077d78"/>')
                a = b
        svg.append(f'<text x="790" y="{y+16}">{len(s.times)/max(1,s.total):.1%}</text>')
    output.write_text("".join(svg) + "</svg>", encoding="utf8")


def analyze(root, out, limit=5000):
    if limit < 0:
        raise ValueError("Tolerance must be nonnegative")
    streams = load(root)
    if not all(s.times for s in streams.values()):
        raise ValueError("Need mapped host timestamps for all four streams")
    out.mkdir(parents=True, exist_ok=False)
    counts = {k: dict(samples=s.total, mapped=len(s.times), gaps=s.gaps) for k, s in streams.items()}
    left = streams["left_emg"]
    matched = 0
    worst = dict.fromkeys(KEYS[1:])
    with (out / "aligned.csv").open("x", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["host_time_us", "left_emg_row", *[k + suffix for k in KEYS[1:]
                                                         for suffix in ("_row", "_delta_us")]])
        for t, index in zip(left.times, left.rows):
            row = [t, index]
            for k in KEYS[1:]:
                n, delta = streams[k].nearest(t, limit)
                if n is not None:
                    worst[k] = max(worst[k] or 0, abs(delta))
                row.extend((n, delta))
            matched += int(None not in row)
            writer.writerow(row)
    summary = dict(source="wifi" if root else "synthetic", streams=counts, tolerance_us=limit,
                   matched=matched, coverage=matched/left.total, max_abs_delta_us=worst)
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf8")
    timeline(streams, out / "timeline.svg")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--session", type=Path)
    source.add_argument("--demo", action="store_true")
    parser.add_argument("--out", required=True, type=Path, help="New directory")
    parser.add_argument("--tolerance-us", type=int, default=5000)
    args = parser.parse_args()
    report = analyze(args.session, args.out, args.tolerance_us)
    print(args.out, report["source"], "matched", report["matched"], "coverage", f'{report["coverage"]:.2%}')
    if not report["matched"]:
        raise SystemExit("No common matches. Check timing and tolerance.")
