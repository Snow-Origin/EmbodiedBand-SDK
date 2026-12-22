"""Check the installation without a wristband."""
from pathlib import Path

from embodiedband import Band

sample = Path(__file__).resolve().parents[2] / "samples/session-01.hex"
with Band.replay(sample) as band:
    emg, imu = band.stream()
    assert emg.kind == "emg" and imu.kind == "imu"
    assert emg.values == tuple(tuple(i + ch - 8 for ch in range(16)) for i in range(16))
    assert imu.values == tuple(tuple(i + ch + 1 for ch in range(9)) for i in range(10))
    assert emg.device_time_us == tuple(range(100000, 108000, 500))
    assert imu.device_time_us == tuple(range(100000, 112500, 1250))
    print(f"EMG {len(emg.values)} / IMU {len(imu.values)} samples OK")
