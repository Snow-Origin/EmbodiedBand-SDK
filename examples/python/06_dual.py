"""Record two USB bands after checking their own left/right identity."""
import argparse
from datetime import datetime
from pathlib import Path

from embodiedband import discover, record_pair

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--port", action="append", help="Repeat twice to limit discovery to two USB ports")
parser.add_argument("--seconds", type=float, default=10)
parser.add_argument("--out", type=Path, help="New session directory")
args = parser.parse_args()
if args.port and len(set(args.port)) != 2:
    parser.error("Specify two different --port values or omit both")
if not 0 < args.seconds < float("inf"):
    parser.error("Choose a positive finite duration")
found = discover(args.port)
if len(found) != 2 or {d.hand for d in found} != {"left", "right"}:
    parser.error("Need exactly one verified left band and one verified right band")
by_side = {d.hand: d for d in found}
out = args.out or Path("recordings") / datetime.now().strftime("pair-%Y%m%d-%H%M%S-%f")
for side, info in by_side.items():
    print(side, info.port, info.firmware)
result = record_pair(by_side["left"], by_side["right"], out, seconds=args.seconds)
print("Session:", out, "aligned overlap (us):", result["overlap_us"])
for side in ("left", "right"):
    r = result[side]
    print(side, "EMG", r["emg"]["samples"], "IMU", r["imu"]["samples"],
          "sync results", r["sync_results"], r["error"] or "")
if not result["complete"] or not result["synchronized"]:
    raise SystemExit("Check session.json: incomplete data or no common time range. Raw files retained.")
