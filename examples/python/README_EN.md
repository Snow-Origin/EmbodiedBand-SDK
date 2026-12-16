# Python examples

[简体中文](README.md) · **English**　｜　[Home](../../README_EN.md) · [Documentation](../../docs/README_EN.md) · [SDK installation and API](../../sdk/python/README_EN.md)

Install the SDK and run each command from the repository root. Numbers identify scripts. Start with any task below.

![Offline and USB workflows](../../docs/assets/en/examples.svg)

## Without a band

| Task | Command | What to expect |
| --- | --- | --- |
| [Replay](01_replay.py) | `python examples/python/01_replay.py` | Look for `EMG 16 / IMU 10 samples OK`. |
| [Export](03_record.py) | `python examples/python/03_record.py --replay` | Get `emg.csv`, `imu.csv` and the [quality report](../../docs/data-files_EN.md#inspect-quality) `quality.json`. |
| [Export pose](03_record.py) | `python examples/python/03_record.py --replay --pose` | Append raw Q15 quaternion values and two auxiliary fields to `imu.csv`. |
| [Compare movements](07_motion.py) | `python examples/python/07_motion.py --demo --lang en` | Get `motion.svg` and `motion.json`. |

The export and motion examples print the output folder. Replay uses [synthetic USB samples](../../samples/README_EN.md). The motion example generates its own four phases of synthetic signals.

## One band

Disconnect the Viewer. Run “List ports” once before connecting the band and again after powering it on over a direct USB connection. Replace `COM5` below with the new port. For connections without a direct USB cable, see [wireless examples](#wireless-examples).

| Task | Command | What to expect |
| --- | --- | --- |
| [List ports](02_stream.py) | `python examples/python/02_stream.py` | List system ports without querying devices. |
| [Verify the band](05_devices.py) | `python examples/python/05_devices.py --port COM5` | Read side, firmware, voltage and charge. |
| [Stream](02_stream.py) | `python examples/python/02_stream.py --port COM5` | See counts, rates, gaps and the latest sample every second. |
| [Record 10 seconds](03_record.py) | `python examples/python/03_record.py --port COM5 --seconds 10` | Find CSV files and a quality report in a new folder under `recordings/`. |
| [Test reconnects](04_reconnect.py) | `python examples/python/04_reconnect.py --port COM5` | Retry the same port every two seconds. Stop if the known device address changes. |
| [Compare movements](07_motion.py) | `python examples/python/07_motion.py --port COM5 --lang en` | Follow four prompts to save samples, a chart and metrics. |

Press Ctrl+C to stop streaming or reconnecting before starting another example. If the port changes, verify it and specify the new port.

## Wireless examples

Put the band and receiver in the [correct mode](../../docs/sop/connection_EN.md) first. Close other capture programs. Only direct BLE requires `python -m pip install "./sdk/python[ble]"`. Wi-Fi requires a provisioned band on the same network.

Use [05](05_devices.py) to discover devices. It masks the serial number and address by default. Use `--full-id` locally and redact identifiers before sharing output. Choose one connection below. Run the first command, then substitute your own address and port before running the second.

### Wi-Fi UDP

```shell
python examples/python/05_devices.py --transport wifi --full-id
python examples/python/02_stream.py --transport wifi --address 020000000001
```

### Direct BLE

```shell
python examples/python/05_devices.py --transport ble --full-id
python examples/python/03_record.py --transport ble --address 020000000002 --seconds 10
```

### BLE Dongle

```shell
python examples/python/05_devices.py --transport ble_dongle --port COM6 --full-id
python examples/python/02_stream.py --transport ble_dongle --port COM6 --address 020000000002
```

### ESP-NOW Dongle

```shell
python examples/python/05_devices.py --transport esp_now --port COM7 --full-id
python examples/python/02_stream.py --transport esp_now --port COM7 --address 020000000001
```

Scripts 02, 03, 04 and 07 share the same [connection options](../../sdk/python/README_EN.md#five-live-transports). Use the BLE address for BLE and its receiver, and the STA address for Wi-Fi and ESP-NOW.

## Two bands

Check that you have one left and one right band. Choose **one** command for [example 06](06_dual.py). If the scan can see more than two bands, [select the pair explicitly](../../docs/sop/dual-recording_EN.md#python-sdk-recording).

| Connection | Record 30 seconds |
| --- | --- |
| Two direct USB connections | `python examples/python/06_dual.py --seconds 30` |
| Two standard Wi-Fi UDP connections | `python examples/python/06_dual.py --transport wifi --seconds 30` |

Look for CSV files under `left/` and `right/` in the same session. Check `session.json` for [completeness and timing](../../docs/sop/dual-recording_EN.md#check-timing-and-completeness).

## Motion comparison

![Synthetic EMG and angular velocity RMS during rest, grip, relaxation and rotation](../../docs/assets/en/motion.svg)

Example 07 prompts you to rest, grip gently, relax and rotate slowly. Each live phase lasts three seconds by default. Change this with `--phase-seconds 5`. Open `motion.svg` in the printed folder. `motion.json` stores counts and metrics. Live runs also save the two CSV files.

EMG uses per-channel RMS after mean removal, then takes the root mean square across all 16 channels. The gyroscope metric is the RMS magnitude of the angular velocity vector. The plots have separate scales in raw counts. Compare like signals at the same settings. Phase assignment follows host arrival time without compensating for reaction or transfer delays. These are prompted movements, not automatic gesture classification.
