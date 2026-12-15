"""Record both streams to a new directory. Use --replay for a short offline example."""
import argparse
from datetime import datetime
from pathlib import Path

from embodiedband import Band, Recorder

parser = argparse.ArgumentParser(description=__doc__)
source = parser.add_mutually_exclusive_group(required=True)
source.add_argument("--port")
source.add_argument("--replay", action="store_true")
parser.add_argument("--seconds", type=float, default=10)
parser.add_argument("--out", type=Path)
args = parser.parse_args()
if not 0 < args.seconds < float("inf"):
    parser.error("Duration must be positive and finite")
sample = Path(__file__).resolve().parents[2] / "samples/session-01.hex"
session = Band.replay(sample) if args.replay else Band.connect(port=args.port)
out = args.out or Path("recordings") / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
with session as band, Recorder(out) as recorder:
    for block in band.stream(seconds=args.seconds):
        recorder.write(block)
print(out, recorder.counts, "gaps", recorder.gaps, "rejected", band.rejected)
if not all(recorder.counts.values()):
    raise SystemExit("Incomplete capture: check EMG and IMU streams")
