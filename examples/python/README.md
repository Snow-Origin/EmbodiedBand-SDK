# Python examples

**English** · [简体中文](README_ZH.md)　｜　[Home](../../README.md) · [Documentation](../../docs/README.md) · [SDK installation and API](../../sdk/python/README.md)

Install the SDK and run each command from the repository root. Numbers identify scripts. Start with any task below.

![Offline and USB workflows](../../docs/assets/en/examples.svg)

## Without a band

| Task | Command | What to expect |
| --- | --- | --- |
| [Replay](01_replay.py) | `python examples/python/01_replay.py` | Look for `EMG 16 / IMU 10 samples OK`. |
| [Export](03_record.py) | `python examples/python/03_record.py --replay` | Get `emg.csv`, `imu.csv` and the [quality report](../../docs/data-files_EN.md#inspect-quality) `quality.json`. |
| [Export pose](03_record.py) | `python examples/python/03_record.py --replay --pose` | Append raw Q15 quaternion values and two auxiliary fields to `imu.csv`. |
| [Compare movements](07_motion.py) | `python examples/python/07_motion.py --demo --lang en` | Open `motion.html` for playback. Keep `motion.svg` and `motion.json` for analysis. |

The export and motion examples print the output folder. Replay uses [synthetic USB samples](../../samples/README.md). The motion example generates its own four phases of synthetic signals.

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

Scripts 02, 03, 04 and 07 share the same [connection options](../../sdk/python/README.md#five-live-transports). Use the BLE address for BLE and its receiver, and the STA address for Wi-Fi and ESP-NOW.

## Two bands

Check that you have one left and one right band. Choose **one** command for [example 06](06_dual.py). If the scan can see more than two bands, [select the pair explicitly](../../docs/sop/dual-recording_EN.md#python-sdk-recording).

| Connection | Record 30 seconds |
| --- | --- |
| Two direct USB connections | `python examples/python/06_dual.py --seconds 30` |
| Two standard Wi-Fi UDP connections | `python examples/python/06_dual.py --transport wifi --seconds 30` |

Look for CSV files under `left/` and `right/` in the same session. Check `session.json` for [completeness and timing](../../docs/sop/dual-recording_EN.md#check-timing-and-completeness).

## Motion comparison

**Live USB.** With the Python SDK installed, run `python examples/python/10_live_motion.py --lang en` from the SDK root. On Windows you can also double-click [Live.cmd](../motion/Live.cmd) and switch to English. Use the local browser page opened by the launcher. Connect the powered band in wired mode, close the Viewer, then select **Connect USB**, choose the band port and start. No port is opened until you start.

Follow the four prompts for 2.5 seconds each. Switch between **Motion demo** and **Compare** during capture. Continuous mode replaces the previous round every 10 seconds. Uncheck it for one round. Stop to review the current round in memory. Close the terminal or press Ctrl+C to exit. The launcher binds to loopback only, saves no recordings and leaves device settings unchanged.

The 16 EMG channels use a 2000 Hz reference (200 samples per 100 ms at that rate). The page reports EMG and IMU rates separately from device timestamps and flags EMG deviations above 2%, packet gaps and rejects. Missing samples are not filled. Treat interrupted or incomplete rounds as partial. The animated hand follows prompts, with no automatic recognition. Visual cues can lag acquisition due to buffering.

![Synthetic EMG and angular velocity RMS during rest, grip, relaxation and rotation](../../docs/assets/en/motion.svg)

**Force replay.** Open [../motion/index.html](../motion/index.html) locally and select **EN**, or open the standalone `motion.html` generated by `--demo`. The six panels share frames from 00:24–00:48 of [Snow Origin's public S01 film](https://snoworigin.tech/figs/redesign/media/emgforce-4d.mp4), packaged as WebM. Choose a task, loop it, or step through it with the arrow keys. Labels inside the recording remain in Chinese. The SDK does not compute the forces shown in the film.

**Motion demo.** Select a phase to pause at its midpoint. This separate 10-second loop shows synthetic signals and scripted gestures. Click a trace or a sector of the ring to inspect 100 ms of a single EMG channel. The ring shows centered RMS in consecutive 100 ms windows. The gyroscope shows the magnitude of angular velocity. The JSON and SVG summarize this loop only.

![Wrist signals with 16-channel EMG, channel detail and gyro magnitude](../../docs/assets/en/motion-signals.png)

**Compare.** Hover over the heatmap to align the selected channel across movements. Click the value under the heatmap to replay that window. Toggle movements in the radar chart legend to compare smaller signals. In the overview, EMG and gyro have separate scales shared across all four phases.

![Four movements, channel heatmap, aligned EMG traces and channel profiles](../../docs/assets/en/motion-compare.png)

**With a band.** Run `python examples/python/07_motion.py --port COM5 --lang en` with your port. Rest, grip gently, relax and rotate slowly when prompted. Each live phase lasts three seconds by default. Change this with `--phase-seconds 5`. Open `motion.svg` in the printed folder. `motion.json` stores counts and metrics. Live runs save two CSV files and omit the synthetic animation.

EMG uses per-channel RMS after mean removal, then takes the root mean square across all 16 channels. The gyroscope metric is the RMS magnitude of the angular velocity vector. The plots have separate scales in raw counts. Compare like signals at the same settings. Phase assignment follows host arrival time without compensating for reaction or transfer delays. These are prompted movements, not automatic gesture classification.

## 08 · Dual Wi-Fi alignment

Run the first line alone for a synthetic session. For live data, close the Viewer, put both bands and the host on one LAN, then run the last two lines. Use fresh directories.

```shell
python examples/python/08_wifi_align.py --demo --out recordings/demo-align
python examples/python/06_dual.py --transport wifi --seconds 30 --out recordings/pair01
python examples/python/08_wifi_align.py --session recordings/pair01 --out recordings/align01
```

Inspect `timeline.svg` for mapped spans and `aligned.csv` for fine gaps. Each mapped left EMG timestamp selects the nearest sample in the other three streams. Row numbers start at zero without the header. Delta is target minus reference time in µs. Unmapped spans, marked gaps, extrapolation and differences beyond `--tolerance-us` (default 5000) produce blank matches. IMU samples may repeat. `summary.json` divides full matches by all left EMG rows and counts gap events. Measure physical timing and drift with shared events separately.

## 09 · Temporary BLE mode

```shell
python -m pip install "./sdk/python[ble]"
python examples/python/05_devices.py --transport ble --full-id
python examples/python/09_ble_mode.py --address 020000000002 --mode usb
```

The last command previews a synthetic address without device access. Read [pairing requirements](../../docs/protocol/ble.md), stop streaming, verify 0B, substitute the BLE address and add `--apply` to send. Use `--pair` for initial pairing if required. A change restarts the band. Use USB or the button on older firmware.
