"""Identify XJ002 devices without claiming, resetting or configuring them."""
import argparse
from dataclasses import asdict
import json
from embodiedband import TRANSPORTS, discover

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--transport", choices=TRANSPORTS, default="usb")
parser.add_argument("--port", action="append", help="Explicit wristband port, repeatable")
parser.add_argument("--full-id", action="store_true", help="Include the full address in local output")
args = parser.parse_args()
found = discover(args.port, transport=args.transport)
for device in found:
    data = asdict(device)
    if device.hand_code is not None:
        data["hand_code"] = f"0x{device.hand_code:02X}"
    if not args.full_id:
        data["device_id"] = "********" + device.device_id[-4:]
        if device.sn:
            data["sn"] = "*" * (len(device.sn) - 4) + device.sn[-4:]
    print(json.dumps(data, ensure_ascii=False))
if not found:
    raise SystemExit("No matching wristband. Check mode, power and access to the selected link.")
