"""Compare four prompted motion phases using native codes, without a trained classifier."""
import argparse
from datetime import datetime
import json
from math import sin, sqrt
from pathlib import Path
from time import monotonic

from embodiedband import TRANSPORTS, Band, Block, Quality, Recorder

PHASES = ("rest", "grip", "relax", "rotate")
LABELS = ("静止", "轻握", "放松", "缓慢转腕")


def synthetic():
    for phase in range(4):
        for i in range(25):
            start = (25 * phase + i) * 100
            rows = tuple(tuple(round((90 if phase == 1 else 5)*sin((start+j)*.42+k))
                               for k in range(16)) for j in range(100))
            yield phase, Block("emg", start, tuple((start+j)*1000 for j in range(100)), rows)
            motion = tuple((0, 0, 980, round((170 if phase == 3 else 4)*sin((start+j*10)*.006)),
                            0, 0, 20, 2, 12) for j in range(10))
            yield phase, Block("imu", start//100, tuple((start+j*10)*1000 for j in range(10)), motion)


def live(band, rec, duration, labels=LABELS):
    start = monotonic()
    current = 0
    print("1/4", labels[current], flush=True)
    for block in band.stream(seconds=duration*4):
        phase = min(3, int((monotonic()-start)/duration))
        if current != phase:
            current = phase
            print(f"{current+1}/4", labels[current], flush=True)
        rec.write(block)
        yield phase, block


def analyze(data):
    quality = [Quality() for _ in PHASES]
    gyro_ss = [0]*4
    for phase, block in data:
        q = quality[phase]
        q.add(block)
        if block.kind == "imu":
            gyro_ss[phase] += sum(x*x for row in block.values for x in row[3:6])
    result = {}
    for i, q in enumerate(quality):
        if not all(q.counts.values()):
            raise ValueError(f"Missing EMG or IMU during {PHASES[i]}")
        rms = q.report()["emg"]["rms"]
        result[PHASES[i]] = dict(emg_rms=round(sqrt(sum(x*x for x in rms)/16), 3),
                                 gyro_rms=round(sqrt(gyro_ss[i]/q.counts["imu"]), 3),
                                 samples=q.counts)
    return result


def chart(data, demo, english=False):
    label = "合成演示" if demo else "实机采集"
    title = f"动作对照 · {label}"
    units = "各图独立缩放 · 原始码值"
    labels = LABELS
    channels = ("16 路肌电 RMS（去均值）", "三轴角速度向量 RMS")
    if english:
        title = "Motion comparison · " + ("Synthetic demo" if demo else "Live capture")
        units = "Independent scales · Raw counts"
        labels = ("Rest", "Grip", "Relax", "Rotate")
        channels = ("EMG RMS · 16 channels, centered", "Gyroscope RMS · 3 axes")
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="346" viewBox="0 0 900 346">',
             f'<title>{title}</title><desc>{units}</desc>',
             '<rect width="900" height="346" rx="16" fill="#f5f8fc"/>',
             '<g font-family="Segoe UI, Microsoft YaHei, sans-serif" fill="#162940" font-size="18">',
             f'<text x="28" y="38" font-size="22" font-weight="700">{title}</text>',
             f'<text x="872" y="38" text-anchor="end">{units}</text>']
    for col, (key, title, color) in enumerate([
            ("emg_rms", channels[0], "#00796b"),
            ("gyro_rms", channels[1], "#6844bc")]):
        x = 30 + 445*col
        lines.append(f'<text x="{x}" y="84" font-weight="700" fill="{color}">{title}</text>')
        scale = max(data[p][key] for p in PHASES) or 1
        for i, phase in enumerate(PHASES):
            y = 105 + i*56
            value = data[phase][key]
            width = round(205*value/scale, 2)
            lines.extend([f'<text x="{x}" y="{y+21}">{labels[i]}</text>',
                          f'<rect x="{x+85}" y="{y}" width="205" height="28" fill="#e3eaf3" rx="4"/>',
                          f'<rect x="{x+85}" y="{y}" width="{width}" height="28" fill="{color}" rx="4"/>',
                          f'<text x="{x+402}" y="{y+21}" text-anchor="end">{value:g}</text>'])
    return "\n".join(lines+["</g></svg>"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--transport", choices=TRANSPORTS, default="usb")
    parser.add_argument("--address", help="Selected wireless wristband MAC")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--demo", action="store_true")
    source.add_argument("--port")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--phase-seconds", type=float, default=3)
    parser.add_argument("--lang", choices=("zh", "en"), default="zh", help="Prompt and chart language")
    args = parser.parse_args()
    if args.demo and (args.address or args.transport != "usb"):
        parser.error("Offline examples cannot use wireless options")
    if not args.demo and not (args.port or args.address):
        parser.error("Provide a serial port or wireless address")
    if not 1 <= args.phase_seconds <= 60:
        parser.error("Choose 1 to 60 seconds per phase")
    out = args.out or Path("recordings")/datetime.now().strftime("motion-%Y%m%d-%H%M%S-%f")
    out.mkdir(parents=True, exist_ok=True)
    if any((out/f).exists() for f in ("motion.json", "motion.svg")):
        parser.error("Use a new output directory")
    if args.demo:
        result = analyze(synthetic())
        result["source"] = "synthetic"
    else:
        with Band.connect(transport=args.transport, address=args.address, port=args.port) as band, Recorder(out) as rec:
            prompts = LABELS if args.lang == "zh" else ("Rest", "Grip gently", "Relax", "Rotate slowly")
            result = analyze(live(band, rec, args.phase_seconds, prompts))
            result.update(source=band.transport, phase_seconds=args.phase_seconds, health=band.health())
    (out/"motion.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    (out/"motion.svg").write_text(chart(result, args.demo, args.lang == "en"), encoding="utf-8")
    print(out)
    if not args.demo and not result["health"]["complete"]:
        raise SystemExit("Incomplete data. Inspect motion.json before interpreting the chart.")
