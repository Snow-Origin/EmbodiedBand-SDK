"""Request a temporary mode from an idle band advertising optional BLE 0B."""
import argparse
import asyncio
from embodiedband import request_ble_mode

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--address", required=True, help="Explicit BLE address, 12 hex digits")
parser.add_argument("--mode", required=True, choices=["wifi", "usb", "ble"])
parser.add_argument("--pair", action="store_true", help="Request OS pairing on this host")
parser.add_argument("--apply", action="store_true", help="Send the request. A mode change restarts the band.")
args = parser.parse_args()
if not args.apply:
    print("Preview only. No device access. Target:", args.mode, "Add --apply to send.")
else:
    asyncio.run(request_ble_mode(args.address, args.mode, pair=args.pair))
    print("Request accepted. Verify the target connection and identity after any restart.")
