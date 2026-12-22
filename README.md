<p align="left">
  <img src="docs/assets/snow-origin-on-black.svg" width="75%" alt="雪梦未来 · Snow Origin">
</p>

# Snow Origin EmbodiedBand SDK

**English** · [简体中文](README_ZH.md) · [All guides](docs/README.md) · [Compatibility](docs/compatibility_EN.md)

Record EMG and motion from one or both wrists. Add Ego to match wrist signals to first-person video frames.

**[Download source](https://github.com/Snow-Origin/EmbodiedBand-SDK/archive/refs/heads/ZK.zip)** · [Overview](#overview) · [Viewer](#record-in-viewer) · [Dual recording and Ego](#embodied-data-collection) · [Python](#python-integration) · [Guides](#quick-navigation)

## EmgForce–4D · Multimodal force sensing

Watch how wrist EMG (lower left) and fingertip forces (right) change as the hand grips, twists and tilts each object.

| Grasp & move | Twist & press | Turn & pour |
| :---: | :---: | :---: |
| <picture><img src="docs/assets/emgforce-grasp.gif" width="280" alt="Moving a bottle with the corresponding wrist EMG and fingertip forces"></picture> | <picture><img src="docs/assets/emgforce-twist.gif" width="280" alt="Twisting a lid with the corresponding wrist EMG and fingertip forces"></picture> | <picture><img src="docs/assets/emgforce-pour.gif" width="280" alt="Tilting a cup with the corresponding wrist EMG and fingertip forces"></picture> |

> The fingertip forces come from the [Snow Origin film](https://snoworigin.tech/zh). The SDK provides EMG and motion data from the band. It does not estimate fingertip forces.

## Overview

| Feature | How to use it |
| --- | --- |
| **SDK** | Record in [Python](#python-integration), use the [C99 library](sdk/c/README.md) from C or C++, or subscribe to topics and record bags in [ROS 2 Jazzy](ros2/README.md). |
| **Protocols** | Decode [frames and commands](docs/protocol/README.md) in your receiver. Check [sequence numbers and timestamps](docs/protocol/data-model.md) for gaps. |
| **Viewer** | Compare EMG traces, record CSV files and check recording quality in [Windows Viewer](#record-in-viewer). Compatible bands support [OTA firmware updates](docs/sop/firmware_EN.md#band-ota-update) via direct BLE or standard Wi-Fi. |
| **AI skills** | The [SDK skill](.agents/skills/embodiedband-sdk/SKILL.md) helps a coding assistant check your environment, install components and verify the setup. [Example prompt](#install-with-an-ai-assistant) |
| **Transport** | Stream over USB (default), BLE or Wi-Fi. Compatible firmware also supports [one upload per minute](#live-streaming-and-batch-uploads-over-wi-fi) over Wi-Fi. |

The examples on this page use the source ZIP linked above. For a [published release](https://github.com/Snow-Origin/EmbodiedBand-SDK/releases), follow the guide inside that ZIP. [Downloads and verification](docs/release_EN.md)

## Fit and connections

![Band fitted to the forearm with the wrist free to move](docs/assets/wearing.png)

Check the left or right marking on the band and make sure the electrodes touch your skin. Turn your wrist gently. The strap should stay in place without the cable pulling on it. [Fit and signal checks](docs/sop/wearing_EN.md) · [Wristband guide (Chinese PDF)](docs/EmbodiedBand-Guide-ZH.pdf)

- **One band** connects directly over USB by default. Wireless options include direct BLE via your computer’s Bluetooth adapter, Wi-Fi UDP on the same local network, a BLE dongle and an ESP-NOW dongle. [Compare all five connections](docs/sop/connection_EN.md)
- **Two bands** must use the same transport. Connect both over direct USB or both over standard Wi-Fi UDP. [Dual recording guide](docs/sop/dual-recording_EN.md)

### Live streaming and batch uploads over Wi-Fi

Choose live streaming to watch waveforms in Viewer as you move. If your firmware supports the [minute upload extension](docs/protocol/wifi.md#4--psram-minute-upload-extension), choose **Enable batch upload** to buffer samples in the band’s memory and send them to the computer once a minute. Confirm that the data is saved before powering off the band. Any samples left in memory will be lost.

## Record in Viewer

In **Single** mode, inspect individual EMG channels in the grid or switch to [Aligned view](tools/viewer/README.md#compare-emg-channels) to compare when they change. In **Dual** mode, view both wrists side by side and choose which ones to record.

![Viewer in Single mode with connection controls on the left, the EMG grid on the right and recording controls above](docs/assets/en/viewer-single.png)

Use a USB-C data cable and a Windows computer with Python 3.12. Extract the ZIP and open PowerShell in the folder containing `tools`. The first installation needs internet access.

```powershell
py -3.12 tools/viewer/EMGIMUViewer.py --install-deps
py -3.12 tools/viewer/EMGIMUViewer.py --selftest
py -3.12 tools/viewer/EMGIMUViewer.py
```

1. **Connect the band.** Plug it in and power it on. Choose **English** in the top bar. In **Single** mode, select **USB wired**, click **Scan**, choose your band and click **Connect**.
2. **Check the signals.** Grip gently and relax. Watch the EMG traces and the root mean square (RMS) for the visible time window. Switch to **IMU · 9 axes** and turn your wrist slowly to check the motion data.
3. **Record 10 seconds.** Click **Record**, then **Stop recording** after about 10 seconds. Use **Freeze** to inspect a waveform while capture and recording continue.
4. **Check the files.** Wait for writing to finish. Open the recording folder in **Settings** and match the EMG and IMU files by prefix. Inspect the [`*.quality.json` report](docs/data-files_EN.md#viewer-live-recordings). When recording both wrists, check `pair.quality.json` for valid overlap intervals.

For later sessions, double-click [EMGIMUViewer.cmd](tools/viewer/EMGIMUViewer.cmd). Disconnect in Viewer before opening the port in another application.

[Illustrated guide](docs/quick-start_EN.md) · [Dual mode](docs/sop/dual-recording_EN.md#dual-recording-in-the-viewer) · [Missing ports and timeouts](docs/sop/troubleshooting_EN.md)

## Embodied data collection

When opening a bottle, one hand steadies it while the other turns the cap. Record both wrists to compare their signals. To see how EMG changes as the fingers touch the cap, use the Ego edition with one band and a first-person camera.

![Python dual recording checks each band’s side, saves separate streams and aligns samples using valid host timestamps](docs/assets/en/dual-recording.svg)

**Band edition 0.4.17** · Record [one band](examples/python/README.md#one-band) or [two bands](examples/python/README.md#two-bands). The dual Python example writes separate `left/` and `right/` folders. Use `session.json` to [check timing and completeness](docs/sop/dual-recording_EN.md#check-timing-and-completeness). <!-- band -->

**Band + Ego edition 0.4.17** · Includes the band features and [joint recording in Python](ego/README.md) with one USB band and one camera. Use [UVC](ego/README.md#option-1--record-with-uvc-default) by default or select the [native Orbbec SDK](ego/README.md#option-2--record-with-the-native-orbbec-ego-sdk). Use [`alignment.csv`](ego/README.md#read-the-timeline) to find the EMG and IMU samples for each frame. <!-- ego -->

To compare wrists, match samples by `host_time_us` and skip rows where it is empty. Equal row numbers in the two CSV files do not imply simultaneous sampling. Verify synchronization accuracy on your hardware.

## Python integration

Open a terminal at the SDK root. Use Python 3.10 or later, preferably in a virtual environment. Disconnect Viewer and install the SDK. Run the second command before and after plugging in the powered band to identify its port.

```shell
python -m pip install ./sdk/python
python examples/python/02_stream.py
```

Replace `COM5` with your band’s port. This example reads data for 10 seconds, then prints the sample counts and the result of the completeness check.

```python
from embodiedband import Band

with Band.connect(port="COM5") as band:
    counts = {"emg": 0, "imu": 0}
    for block in band.stream(seconds=10):
        counts[block.kind] += len(block.values)
    print(counts)
    print("Complete", band.health()["complete"])
```

To save the data, run the [recording script](examples/python/03_record.py) with your port.

```shell
python examples/python/03_record.py --port COM5 --seconds 10
```

## Data files

The Python recording script creates a new folder under `recordings/`. When it receives both streams, the folder contains three files.

| File | Contents |
| --- | --- |
| `emg.csv` | Raw EMG counts for each channel, sequence numbers and device timestamps |
| `imu.csv` | Acceleration, angular velocity, magnetic field and timing data |
| `quality.json` | Completeness, sample counts, estimated sample rates and gaps |

Start with `complete` in `quality.json`. If it is `false`, inspect `gaps`, `interruptions` and `time_errors` for each stream, plus `rejected` for the session. [Inspect recording quality](docs/data-files_EN.md#inspect-quality)

> **Check units before comparing EMG amplitudes.** Standard Viewer recordings use µV. The Python SDK saves raw integer counts. [Electrodes and unit conversion](docs/protocol/electrodes.md)

## Quick navigation

[Python API](sdk/python/README.md#api-reference) · [Python examples](examples/python/README.md) · [C / C++ integration](sdk/c/README.md#3--integration) · [ROS 2 build](ros2/README.md#1--build) · [Viewer guide](tools/viewer/README.md)

<details>
<summary>Protocols, device controls and firmware updates</summary>

- [Protocols](docs/protocol/README.md) · [USB](docs/protocol/usb.md) · [BLE](docs/protocol/ble.md) · [Wi-Fi](docs/protocol/wifi.md) · [Gateways](docs/protocol/gateway.md) · [Commands](docs/protocol/controls.md)
- [Buttons and LEDs](docs/sop/buttons-leds_EN.md) · [Switch modes](docs/sop/buttons-leds_EN.md#buttons-and-mode-switching) · [Charging](docs/sop/charging_EN.md)
- [Wireless OTA](docs/sop/firmware_EN.md#band-ota-update) · [USB flashing](docs/sop/firmware_EN.md#usb-flash-preparation) · [Minute uploads (optional firmware)](docs/protocol/wifi.md#4--psram-minute-upload-extension)

</details>

### Install with an AI assistant

Open the SDK root in your coding assistant. [AGENTS.md](AGENTS.md) points to the bundled skill, so no global skill installation is needed. For Python, try this prompt.

> Read `.agents/skills/embodiedband-sdk/SKILL.md`. Install the Python SDK in the project’s virtual environment, run the self-check and report the SDK version and results. Identify the example that records 10 seconds of data. Leave the device disconnected and its settings unchanged.

You can also specify Viewer, C/C++ or ROS 2. The [SDK skill](.agents/skills/embodiedband-sdk/SKILL.md) lists setup steps and expected self-check results for each component.

## Support

Start with [troubleshooting](docs/sop/troubleshooting_EN.md). If the problem persists, [open an issue](https://github.com/Snow-Origin/EmbodiedBand-SDK/issues/new) with your OS, SDK and firmware versions, connection type and steps to reproduce. Remove device identifiers, network credentials and personal recordings before sharing.

## License

Snow Origin licenses its SDK source code and examples under the [MIT License](LICENSE), including Python, C/C++, ROS 2 and the Ego extension. You may use, modify and redistribute the code commercially, including in closed-source products. Keep the copyright and permission notices with all copies or substantial portions.

This MIT grant excludes the Viewer source code and launcher, firmware, trademarks, brand imagery and videos. Third-party components retain their own licenses. See the [scope of the license](docs/release_EN.md#firmware-support-and-usage-terms) and [third-party notices](docs/Viewer-Third-Party-Notices.txt). For other permissions or partnerships, contact [Snow Origin](https://snoworigin.tech/zh).

[Compatibility](docs/compatibility_EN.md) · [Changelog](CHANGELOG_EN.md) · [↑ Back to top](#snow-origin-embodiedband-sdk)
