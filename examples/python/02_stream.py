"""List serial ports, or show a live summary once per second."""
import argparse
from time import monotonic

from embodiedband import TRANSPORTS, Band, ports

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--transport", choices=TRANSPORTS, default="usb")
parser.add_argument("--address", help="Selected wireless wristband MAC")
parser.add_argument("--port", help="Wristband or Dongle serial port")
args = parser.parse_args()
if args.transport == 'usb' and not args.port and not args.address:
    print("Serial ports:", ", ".join(ports()) or "none")
    raise SystemExit

counts = {"emg": 0, "imu": 0}
gaps = 0
next_report = monotonic() + 1
with Band.connect(transport=args.transport, address=args.address, port=args.port) as band:
    for block in band.stream():
        counts[block.kind] += len(block.values)
        gaps += int(block.gap_before)
        if monotonic() >= next_report:
            health = band.health()
            for kind in counts:
                data = health[kind]
                print(kind, data["state"], data["samples"], "Hz", data["sample_rate_hz"],
                      "gaps", data["gaps"], "age (s)", data["age_s"])
            print("rejected", band.rejected, "latest", block.kind, block.values[-1])
            next_report = monotonic() + 1
