"""Record both streams to a new directory. Use --replay for a short offline example."""
import argparse
import json
from datetime import datetime
from pathlib import Path

from embodiedband import TRANSPORTS, Band, Recorder

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--transport", choices=TRANSPORTS, default="usb")
parser.add_argument("--address", help="Selected wireless wristband MAC")
source = parser.add_mutually_exclusive_group()
source.add_argument("--port")
source.add_argument("--replay", action="store_true")
parser.add_argument("--seconds", type=float, default=10)
parser.add_argument("--out", type=Path)
parser.add_argument("--pose", action="store_true", help="Append raw Q15 and auxiliary IMU fields")
args = parser.parse_args()
if args.replay and (args.address or args.transport != "usb"):
    parser.error("Offline examples cannot use wireless options")
if not args.replay and not (args.port or args.address):
    parser.error("Provide a serial port or wireless address")
if not 0 < args.seconds < float("inf"):
    parser.error("Duration must be positive and finite")
sample = Path(__file__).resolve().parents[2] / "samples/session-01.hex"
session = Band.replay(sample) if args.replay else Band.connect(transport=args.transport, address=args.address, port=args.port)
out = args.out or Path("recordings") / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
report_path = out / "quality.json"
if report_path.exists():
    parser.error("Use a new recording directory")
with session as band, Recorder(out, pose=args.pose) as recorder:
    finished = False
    try:
        for block in band.stream(seconds=args.seconds):
            recorder.write(block)
        finished = True
    finally:
        report = band.health()
        report["source"] = band.transport
        report["complete"] = finished and report["complete"]
        with report_path.open("x", encoding="utf-8") as f:
            json.dump(report, f, indent=2)
print(out, recorder.counts, "gaps", recorder.gaps, "rejected", band.rejected)
if not report["complete"]:
    raise SystemExit("Incomplete capture: inspect quality.json and retained CSV files")
