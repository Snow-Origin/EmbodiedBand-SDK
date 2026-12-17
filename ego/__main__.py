"""Capture one USB band + UVC or Orbbec camera or index an existing recording."""
import argparse
from datetime import datetime
import json
from pathlib import Path

from . import align, orbbec, record
from .recover import recover
from .replay import SIDES, VIEWS

parser = argparse.ArgumentParser(description=__doc__)
commands = parser.add_subparsers(dest="command", required=True)
demo = commands.add_parser("demo", help="Synthetic example without hardware")
demo.add_argument("--out", type=Path)
repair = commands.add_parser("recover", help="Rebuild an interrupted session offline in a fresh directory")
repair.add_argument("session", type=Path)
repair.add_argument("--out", required=True, type=Path)
repair.add_argument("--fps", type=int, help="Native FPS for old sessions without a saved rate")
live = commands.add_parser("record", help="Write a new session")
live.add_argument("out", type=Path)
live.add_argument("--port", required=True, help="USB band port, e.g. COM5 or /dev/ttyACM0")
live.add_argument("--backend", choices=("uvc", "orbbec"), default="uvc")
live.add_argument("--camera", type=int, help="Local UVC camera index")
live.add_argument("--uid", help="Orbbec device UID from the devices command")
live.add_argument("--stream", choices=orbbec.STREAMS, help="Native H.264 stream (default color)")
devices = commands.add_parser("devices", help="List Orbbec devices without recording")
for command in (live, devices):
    command.add_argument("--orbbec-sdk", type=Path, help="SDK root or library (default ORBBEC_SDK_ROOT)")
live.add_argument("--duration", type=float, default=10, help="Wristband capture seconds")
offline = commands.add_parser("replay", help="Build an alignment CSV from one unpacked part")
offline.add_argument("part", type=Path)
offline.add_argument("--out", type=Path, required=True, help="New alignment CSV path")
offline.add_argument("--check-video", action="store_true", help="Decode MP4 to verify frame count")
for command in (live, offline):
    command.add_argument("--side", choices=SIDES, required=True)
    command.add_argument("--view", choices=VIEWS, default="up" if command is offline else None)
    command.add_argument("--tolerance-us", type=int, default=5000)

args = parser.parse_args()
if args.command == "recover":
    print(json.dumps(recover(args.session, args.out, fps=args.fps)))
elif args.command == "devices":
    found = orbbec.list_devices(args.orbbec_sdk)
    print(f"Orbbec devices: {len(found)}")
    for device in found:
        print(device["name"], device["uid"], sep="\t")
elif args.command == "replay":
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
                        seconds=args.duration, tolerance_us=args.tolerance_us, backend=args.backend,
                        orbbec_sdk=args.orbbec_sdk, uid=args.uid, stream=args.stream)
    print(report["source"], "frames", report["frames"], "matched", report["matched_frames"])
    if not report["complete"]:
        raise SystemExit("Incomplete session: " + ", ".join(report["issues"]) + ". Check quality.json.")
