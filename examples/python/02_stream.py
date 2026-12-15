"""List serial ports, or show a live USB summary once per second."""
import argparse
from time import monotonic

from embodiedband import Band, ports

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--port", help="Native USB wristband port, e.g. COM5")
args = parser.parse_args()
if not args.port:
    print("Serial ports:", ", ".join(ports()) or "none")
    raise SystemExit

counts = {"emg": 0, "imu": 0}
gaps = 0
next_report = monotonic() + 1
with Band.connect(port=args.port) as band:
    for block in band.stream():
        counts[block.kind] += len(block.values)
        gaps += int(block.gap_before)
        if monotonic() >= next_report:
            print(counts, "gaps", gaps, "rejected", band.rejected, "latest", block.kind, block.values[-1])
            next_report = monotonic() + 1
