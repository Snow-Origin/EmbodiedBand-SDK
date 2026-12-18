"""Reopen the same wristband after a disconnect. Ctrl+C stops."""
import argparse
from time import sleep

from embodiedband import TRANSPORTS, Band

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--transport", choices=TRANSPORTS, default="usb")
parser.add_argument("--address", help="Selected wireless wristband MAC")
parser.add_argument("--port")
args = parser.parse_args()
device_id = None
while True:
    try:
        with Band.connect(transport=args.transport, port=args.port, address=args.address,
                          expected_id=device_id) as band:
            device_id = band.device_id
            print("New session. Sequence numbers restart independently.")
            for block in band.stream():
                if block.gap_before:
                    print("Gap:", block.kind, block.seq)
    except ConnectionError as error:
        if args.transport != "ble":
            raise SystemExit(f"Verify device and mode before retrying. {error}")
        print("BLE session ended", error)
        sleep(2)
    except OSError as error:
        print("Disconnected:", error)
        sleep(2)
