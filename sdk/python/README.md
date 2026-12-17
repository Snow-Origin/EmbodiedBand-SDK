# EmbodiedBand Python SDK

**English** · [简体中文](README_ZH.md)

[Documentation](../../docs/README.md) · [SDK index](../README.md) · [Examples](../../examples/python/README.md) · [Protocols](../../docs/protocol/README.md) · [Electrodes and units](../../docs/protocol/electrodes_EN.md) · [ROS 2](../../ros2/README.md)

## Installation and self-check

Use Python 3.10+. You can run the SDK without installing the Viewer. Extract the [SDK ZIP](https://github.com/Snow-Origin/EmbodiedBand-SDK/releases) and run these commands in the folder containing `sdk` and `examples`. The SDK installation includes pySerial.

```shell
python -m pip install ./sdk/python
python examples/python/01_replay.py
```

Look for `EMG 16 / IMU 10 samples OK` before trying the Python snippets below. Replay uses synthetic data. Direct USB is the default. [Wireless and receiver options](#five-live-transports) are also available.

![Both file replay and USB capture yield sampling blocks](../../docs/assets/en/sdk.svg)

## Replay without hardware

```python
from embodiedband import Band

with Band.replay("samples/session-01.hex") as band:
    for block in band.stream():
        print(block.kind, block.seq, block.device_time_us[0], block.values[0])
```

## Direct USB

Disconnect the Viewer before opening the port. For scripts, see the [USB examples](../../examples/python/README.md#one-band).

### Find powered bands

```python
from embodiedband import discover

for info in discover():
    print(info.port, info.hand, info.firmware, info.battery_mv, info.battery_percent)
```

`ports()` only lists system ports. `discover()` actively queries candidates with USB ID `303A:1001` and requires a matching diagnostic source and 69-byte status. If other equipment shares this ID, use `discover(["COM5"])` with your known port. Queries may start brief data transmission. They do not change mode or identity. Busy and unresponsive ports generate warnings.

### Record one band

Run `python examples/python/02_stream.py` to list ports. Compare before and after plugging in the band. Close other serial clients and replace COM5 with the correct port.

```python
from embodiedband import Band, Recorder

with Band.connect(transport="usb", port="COM5") as band:
    with Recorder("recordings/first-run") as rec:
        for block in band.stream(sensors=("emg", "imu"), seconds=10):
            rec.write(block)
    print(rec.counts, rec.gaps, band.rejected, band.health())
```

## Five live transports

![Connection paths and transport values](../../docs/assets/en/paths.svg)

Omit transport for USB. Only direct BLE needs `python -m pip install "./sdk/python[ble]"` or `python -m pip install "./sdk/python/dist/embodiedband-0.4.12-py3-none-any.whl[ble]"` from the release.

| transport | port | address |
| --- | --- | --- |
| `usb` | Band serial port | — |
| `ble` | — | Band BLE address |
| `wifi` | — | Band STA address |
| `ble_dongle` | Receiver serial port | Paired band BLE address |
| `esp_now` | Receiver serial port | Band STA address |

Set the band and receiver to the target mode first. Discovery leaves pairing and mode unchanged. Replace sample addresses with the scanned device_id. The BLE address can differ from the factory MAC.

```python
from embodiedband import Band, discover

for device in discover(transport="wifi", timeout=4):
    print(device.device_id)

# USB                 Band.connect(port="COM5")
# BLE                Band.connect(transport="ble", address="02:00:00:00:00:02")
# BLE Dongle         Band.connect(transport="ble_dongle", port="COM6", address="020000000002")
# ESP-NOW Dongle     Band.connect(transport="esp_now", port="COM7", address="020000000001")
with Band.connect(transport="wifi", address="020000000001") as band:
    info = band.query_info()
    print(info.transport, info.hand, info.hand_code)
    for block in band.stream(seconds=10, sync=True):
        print(block.kind, block.seq, len(block.values), block.gap_before)
    print(band.health())
```

- Direct BLE on Windows or Linux filters by service UUID and address. Use live R6F2 and 20-sample IMU with F2/F3. Enable Bluetooth and use BlueZ on Linux. Scan calls are synchronous.
- Live Wi-Fi uses UDP on the same LAN as the provisioned band. Allow inbound 3399, 3333, 3334, 3340 and control replies from port 3335. Run one Wi-Fi receiver per host. Close any Viewer using those ports. Batch downloads are separate.
- Scan receiver ports with `discover(['COM6'], transport='ble_dongle')`. BLE receivers report the paired address. ESP-NOW uses the diagnostic source. Use exclusive port access and consume the iterator continuously. Context exit releases the claim.
- Wi-Fi and ESP-NOW request up to 200 missing EMG samples and wait about 80 ms before reporting a gap. Missing serial number, firmware or hand metadata remains None or unknown. Device time is preserved without a valid clock mapping. See [protocols](../../docs/protocol/README.md)

## Record two bands on one host

Two USB ports are the default. Dual wireless capture uses ordinary Wi-Fi only. The example expects exactly two intended bands in range and verifies hands after connecting. See [dual recording](../../docs/sop/dual-recording_EN.md) to select a pair by address.

```python
from embodiedband import discover, record_pair

bands = discover(transport="wifi")
if len(bands) != 2:
    raise RuntimeError("Select exactly two Wi-Fi bands")
report = record_pair(*bands, "recordings/pair-001", seconds=30)
print(report["complete"], report["synchronized"], report["overlap_us"])
```

Import `open_pair` from `embodiedband` and use `with open_pair(*bands) as devices` for live processing. Each of `devices['left']` and `devices['right']` holds a `(band, info)` tuple. Consume both `band.stream(sync=True)` iterators concurrently in that context. They share one set of UDP ports.

## API reference

| API | Behavior |
| --- | --- |
| `discover(candidates=None, *, transport="usb", timeout=4)` | Returns verified DeviceInfo entries with port, device_id, hand, firmware, battery_mv, battery_percent, vbus, emg_ready and imu_ready. Unavailable charge percentage is None. |
| `info.sn / hand_id / hand_code / hand_code_stored` | Numeric serial with leading zeros. Legacy replies leave hand_code as None. The stored flag reports whether the code was persisted. |
| `band.query_info()` | Query after opening the link and before capture. Samples received during the query are discarded. |
| `band.health()` | Current or last [quality report](../../docs/data-files_EN.md), including per-stream rates, stalls, timing and EMG RMS |
| `record_pair(left, right, directory, seconds=10)` | Two USB or two ordinary Wi-Fi DeviceInfo entries and a new directory. [Dual recording](../../docs/sop/dual-recording_EN.md) |
| `ports()` | Lists names without probing. Other devices may be present. |
| `Band.connect(port=..., transport="usb", address=..., expected_id=...)` | Probes and claims on context entry. Pass a previous `band.device_id` to verify a reconnect. |
| `Band.replay(path)` | Reads a hex file once in file order. Create a fresh session for each replay. |
| `band.stream(sensors=..., seconds=..., stop=..., sync=False)` | Iterates blocks. For live sessions, limit duration or pass a threading Event. Filtering occurs on the host. With sync, `block.host_time_us` contains aligned times or an empty tuple. |
| `block.kind / seq / values` | emg or imu, first sequence and integer rows of 16 or 9 values |
| `block.device_time_us / gap_before` | Per-point device times and a sequence discrepancy at the block start |
| `block.status / mag_time_us / time_flags` | EMG status strings or IMU magnetic times and flags. Unused fields are empty tuples. |
| `block.q15 / heading_unc_deg / mag_gain8` | Per-sample quaternion w, x, y, z and auxiliary fields. Use `pose=True` to append them to IMU CSV |
| `Recorder(directory, sync=False, pose=False)` | Call `write(block)` and exit the context to close files. Existing target files are protected. Sync appends host time and RTT. |

Consume the iterator continuously to renew the session. Move expensive work off the read loop. Expect `TimeoutError` after about three seconds without valid selected data during capture. Handle serial failures with `OSError`. Start fresh after reconnecting. Rejected candidates and sequence gaps are event counts, not exact packet losses.

Run `python -m unittest discover -s sdk/python/tests -v` from the repository root. These tests use simulated ports and synthetic samples.

## Temporary BLE session mode

`await embodiedband.request_ble_mode(address, mode, pair=False)` targets an idle BLE device with optional 0B. Select `usb`, `ble` or `wifi`. Explicit pairing is opt-in. A successful write requires separate verification on the target link. [Requirements](../../docs/protocol/ble_EN.md) · [Example 09](../../examples/python/09_ble_mode.py)
