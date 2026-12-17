"""Capture one USB band + UVC camera or index an existing recording."""
import argparse
from datetime import datetime
import json
from pathlib import Path

from . import align, record
from .replay import SIDES, VIEWS

parser = argparse.ArgumentParser(description=__doc__)
commands = parser.add_subparsers(dest="command", required=True)
demo = commands.add_parser("demo", help="Synthetic example without hardware")
demo.add_argument("--out", type=Path)
live = commands.add_parser("record", help="Write a new session")
live.add_argument("out", type=Path)
live.add_argument("--port", required=True, help="USB band port, e.g. COM5 or /dev/ttyACM0")
live.add_argument("--camera", type=int, required=True, help="Local UVC camera index")
live.add_argument("--duration", type=float, default=10, help="Wristband capture seconds")
offline = commands.add_parser("replay", help="Build an alignment CSV from one unpacked part")
offline.add_argument("part", type=Path)
offline.add_argument("--out", type=Path, required=True, help="New alignment CSV path")
offline.add_argument("--check-video", action="store_true", help="Decode MP4 to verify frame count")
for command in (live, offline):
    command.add_argument("--side", choices=SIDES, required=True)
    command.add_argument("--view", choices=VIEWS, default="up")
    command.add_argument("--tolerance-us", type=int, default=5000)

args = parser.parse_args()
if args.command == "replay":
    result = align(args.part, args.out, side=args.side, view=args.view,
                   tolerance_us=args.tolerance_us, check_video=args.check_video)
    print(json.dumps(result))
    if not result["matched_frames"]:
        raise SystemExit("No matching samples. Check clock domains and time validity.")
else:
    out = args.out or Path("recordings") / datetime.now().strftime("ego-%Y%m%d-%H%M%S-%f")
    print(out, flush=True)
    if args.command == "demo":
        report = record(out, demo=True)
    else:
        report = record(out, port=args.port, camera=args.camera, side=args.side, view=args.view,
                        seconds=args.duration, tolerance_us=args.tolerance_us)
    print(report["source"], "frames", report["frames"], "matched", report["matched_frames"])
    if not report["complete"]:
        raise SystemExit("Incomplete session. Check quality.json and the retained files.")
