# EmbodiedBand Python SDK

[简体中文](README.md) · **English**

[Quick start](../../docs/quick-start_EN.md) · [Examples](../../examples/python/README_EN.md) · [USB protocol](../../docs/protocol/usb_EN.md) · [Electrode map and units](../../docs/protocol/electrodes_EN.md) · [ROS 2 SDK](../../ros2/README_EN.md)

Run `python -m pip install ./sdk/python` from the repository root. Use Python 3.10+ with pySerial 3.5. No graphical environment is needed.

![Both file replay and USB capture yield sampling blocks](../../docs/assets/en/sdk.svg)

## Replay without hardware

```python
from embodiedband import Band

with Band.replay("samples/session-01.hex") as band:
    for block in band.stream():
        print(block.kind, block.seq, block.device_time_us[0], block.values[0])
```

## Find powered bands

```python
from embodiedband import discover

for info in discover():
    print(info.port, info.hand, info.firmware, info.battery_mv, info.battery_percent)
```

`ports()` only lists system ports. `discover()` actively queries candidates with USB ID `303A:1001` and requires a matching diagnostic source and 69-byte status. If other equipment shares this ID, use `discover(["COM5"])` with your known port. Queries may start brief data transmission. They do not change mode or identity. Busy and unresponsive ports generate warnings.

## Record over USB

Run `python examples/python/02_stream.py` to list ports. Compare before and after plugging in the band. Close other serial clients and replace COM5 with the correct port.

```python
from embodiedband import Band, Recorder

with Band.connect(transport="usb", port="COM5") as band:
    with Recorder("recordings/first-run") as rec:
        for block in band.stream(sensors=("emg", "imu"), seconds=10):
            rec.write(block)
    print(rec.counts, rec.gaps, band.rejected, band.health())
```

| API | Behavior |
| --- | --- |
| `discover(candidates=None)` | Returns verified DeviceInfo entries with port, device_id, hand, firmware, battery_mv, battery_percent, vbus, emg_ready and imu_ready. Unavailable charge percentage is None. |
| `info.sn / hand_id / hand_code / hand_code_stored` | Numeric serial with leading zeros. Legacy replies leave hand_code as None. The stored flag reports whether the code was persisted. |
| `band.query_info()` | Query after opening USB and before capture. Samples received during the query are discarded. |
| `band.health()` | Current or last [quality report](../../docs/data-files_EN.md), including per-stream rates, stalls, timing and EMG RMS |
| `record_pair(left, right, directory, seconds=10)` | Two verified DeviceInfo entries and a new directory. [Dual recording](../../docs/sop/dual-recording_EN.md) |
| `ports()` | Lists names without probing. Other devices may be present. |
| `Band.connect(port=..., expected_id=...)` | Probes and claims on context entry. Pass a previous `band.device_id` to verify a reconnect. |
| `Band.replay(path)` | Reads a hex file once in file order. Create a fresh session for each replay. |
| `band.stream(sensors=..., seconds=..., stop=..., sync=False)` | Iterates blocks. For live sessions, limit duration or pass a threading Event. Filtering occurs on the host. With sync, `block.host_time_us` contains aligned times or an empty tuple. |
| `block.kind / seq / values` | emg or imu, first sequence and integer rows of 16 or 9 values |
| `block.device_time_us / gap_before` | Per-point device times and a sequence discrepancy at the block start |
| `block.status / mag_time_us / time_flags` | EMG status strings or IMU magnetic times and flags. Unused fields are empty tuples. |
| `block.q15 / heading_unc_deg / mag_gain8` | Per-sample quaternion w, x, y, z and auxiliary fields. Use `pose=True` to append them to IMU CSV |
| `Recorder(directory, sync=False, pose=False)` | Call `write(block)` and exit the context to close files. Existing target files are protected. Sync appends host time and RTT. |

Consume the iterator continuously to renew the session. Move expensive work off the read loop. Expect `TimeoutError` after about three seconds without discovery or valid selected data. Handle serial failures with `OSError`. Start fresh after reconnecting. Rejected candidates and sequence gaps are event counts, not exact packet losses.

Run `python -m unittest discover -s sdk/python/tests -v` from the repository root. These tests use simulated ports and synthetic samples.
