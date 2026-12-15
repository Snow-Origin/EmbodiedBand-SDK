"""Reopen the same wristband after a USB disconnect. Ctrl+C stops."""
import argparse
from time import sleep

from embodiedband import Band

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--port", required=True)
port = parser.parse_args().port
device_id = None
while True:
    try:
        with Band.connect(port=port, expected_id=device_id) as band:
            device_id = band.device_id
            print("New session. Sequence numbers restart independently.")
            for block in band.stream():
                if block.gap_before:
                    print("Gap:", block.kind, block.seq)
    except ConnectionError:
        raise SystemExit("Device changed. Verify the selected port.")
    except OSError as error:
        print("Disconnected:", error)
        sleep(2)
