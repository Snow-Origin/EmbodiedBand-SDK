"""Record two USB or two ordinary Wi-Fi bands after checking their own left/right identity."""
import argparse
from datetime import datetime
from pathlib import Path

from embodiedband import PAIR_TRANSPORTS, DeviceInfo, discover, record_pair

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--transport", choices=PAIR_TRANSPORTS, default="usb")
parser.add_argument("--address", action="append", help="Repeat twice to choose Wi-Fi STA addresses")
parser.add_argument("--port", action="append", help="Repeat twice to limit discovery to two USB ports")
parser.add_argument("--seconds", type=float, default=10)
parser.add_argument("--out", type=Path, help="New session directory")
args = parser.parse_args()
if args.address and args.transport != "wifi" or args.port and args.transport != "usb":
    parser.error("Use --port with USB or --address with Wi-Fi")
if args.address and len(args.address) != 2:
    parser.error("Provide two Wi-Fi addresses or omit both")
if args.port and (len(args.port) != 2 or len(set(args.port)) != 2):
    parser.error("Specify two different --port values or omit both")
if not 0 < args.seconds < float("inf"):
    parser.error("Choose a positive finite duration")
if args.transport == "usb":
    found = discover(args.port)
    if len(found) != 2 or {d.hand for d in found} != {"left", "right"}:
        parser.error("Need exactly one verified left band and one verified right band")
    found.sort(key=lambda info: info.hand)
else:
    found = ([DeviceInfo("", mac, transport="wifi") for mac in args.address]
             if args.address else discover(transport="wifi"))
    if len(found) != 2:
        parser.error("Expected two Wi-Fi bands. Select them explicitly with two --address options.")
out = args.out or Path("recordings") / datetime.now().strftime("pair-%Y%m%d-%H%M%S-%f")
try:
    result = record_pair(*found, out, seconds=args.seconds)
except (OSError, ValueError) as exc:
    parser.error(str(exc))
print("Session:", out, "aligned overlap (us):", result["overlap_us"])
for side in ("left", "right"):
    r = result[side]
    print(side, "EMG", r["emg"]["samples"], "IMU", r["imu"]["samples"],
          "sync results", r["sync_results"], r["error"] or "")
if not result["complete"] or not result["synchronized"]:
    raise SystemExit("Check session.json: incomplete data or no common time range. Raw files retained.")
