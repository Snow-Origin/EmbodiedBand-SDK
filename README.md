<p align="center">
  <img src="docs/assets/snow-origin-on-black.svg" width="100%" alt="雪梦未来 · Snow Origin">
</p>

# Snow Origin EmbodiedBand SDK

**English** · [简体中文](README_ZH.md)　｜　[All guides](docs/README.md) · [Troubleshooting](docs/sop/troubleshooting_EN.md)

The XJ002 V1.68 wristband records **16 channels of surface EMG and nine axes of motion data**. Start with a direct USB connection.

## Quick navigation

| Topic | Jump to |
| --- | --- |
| **[01 · SDK](sdk/README.md)** | [C / C++ build](sdk/c/README.md#1--build-and-replay) · [Python setup](sdk/python/README.md#installation-and-self-check) · [ROS 2](ros2/README.md#1--build) |
| **[02 · Protocols](docs/protocol/README.md)** | [USB](docs/protocol/usb.md) · [BLE](docs/protocol/ble.md) · [Wi-Fi](docs/protocol/wifi.md) · [Gateways](docs/protocol/gateway.md) · [Commands](docs/protocol/controls.md) |
| **[03 · Viewer & OTA](tools/viewer/README.md)** | [Install the Viewer](docs/quick-start_EN.md#1-install-and-launch) · [Record data](docs/quick-start_EN.md#4-save-a-short-recording) · [Wireless OTA](docs/sop/firmware_EN.md#band-ota-update) · [USB flashing](docs/sop/firmware_EN.md#usb-flash-preparation) |
| **[04 · Skills & demos](#deploy-with-an-ai-agent)** | [SDK Skill](.agents/skills/embodiedband-sdk/SKILL.md) · [Offline replay](#replay-data-without-a-band) · [Motion demo](#compare-movements) · [Python examples](examples/python/README.md) |
| **[05 · Connections](docs/sop/connection_EN.md)** | [USB (default)](docs/sop/connection_EN.md#direct-usb-by-default) · [Direct BLE](examples/python/README.md#direct-ble) · [Wi-Fi UDP](examples/python/README.md#wi-fi-udp) · [Minute uploads (optional firmware)](docs/protocol/wifi.md#4--psram-minute-upload-extension) |
| **[06 · Device status](docs/sop/buttons-leds_EN.md)** | [LED colors and patterns](docs/sop/buttons-leds_EN.md#led-status) · [Double-click to switch modes](docs/sop/buttons-leds_EN.md#buttons-and-mode-switching) · [Charging](docs/sop/charging_EN.md) |

**Band edition 0.4.16** · [Record one band](examples/python/README.md#one-band) · [Record two bands](examples/python/README.md#two-bands) <!-- band -->

**Band + Ego edition 0.4.16** · [Joint recording](ego/README.md) · [UVC (default)](ego/README.md#option-1--record-with-uvc-default) · [Native Orbbec SDK](ego/README.md#option-2--record-with-the-native-orbbec-ego-sdk) · [Synthetic demo](ego/README.md#try-a-two-second-synthetic-session) <!-- ego -->

[Wristband guide · PDF in Chinese](docs/EmbodiedBand-Guide-ZH.pdf) · [Published ZIPs](https://github.com/Snow-Origin/EmbodiedBand-SDK/releases) · [Compatibility](docs/compatibility_EN.md)

![Illustration of the XJ002 on the forearm. Follow the markings on your band for orientation.](docs/assets/wearing.png)

## Start here

| Goal | First step | What to expect |
| --- | --- | --- |
| Inspect data without a band | Open the [EMG sample](samples/emg.csv) or [IMU sample](samples/imu.csv) | One row per sample, no installation required |
| Record in the Viewer | [Record 10 seconds](docs/quick-start_EN.md) · [Record two bands](docs/sop/dual-recording_EN.md#dual-recording-in-the-viewer) | View both signals and save CSV files per device |
| Build an application | [Python](sdk/python/README.md) · [C / C++](sdk/c/README.md) | Replay a shared sample, then read live data |
| Connect a robot | [ROS 2 Jazzy](ros2/README.md) | Subscribe to EMG and IMU topics and record with rosbag2 |

The Viewer, Python SDK and ROS 2 default to direct USB. A single band supports [five connections](docs/sop/connection_EN.md). Two bands require two direct USB connections or two standard Wi-Fi UDP connections. Disconnect before switching applications.

<details open>
<summary>Preview single and dual modes in the Viewer (synthetic data)</summary>

![Viewer showing 16 channels of EMG for one band](docs/assets/en/viewer.png)

![Viewer showing two sets of EMG channels in dual mode](docs/assets/en/viewer-dual.png)

[See the nine-axis IMU view](docs/assets/en/viewer-imu.png) · [Viewer guide](tools/viewer/README.md)

</details>

## Deploy with an AI agent

Open this checkout at the SDK root and point your agent to the [EmbodiedBand SDK skill](.agents/skills/embodiedband-sdk/SKILL.md). If you are starting from the GitHub URL, clone the SDK branch explicitly: `git clone --branch ZK https://github.com/Snow-Origin/EmbodiedBand-SDK.git`. [AGENTS.md](AGENTS.md) is the repo entry point for agents.

> Read `.agents/skills/embodiedband-sdk/SKILL.md`. Set up the Python SDK on this machine, run the no-device replay, and report the result. Do not change device settings.

You can ask for Windows Viewer, C/C++, or ROS 2 Jazzy instead of Python.

## Replay data without a band

Use Python 3.10 or later. The Viewer is optional. Extract the SDK ZIP and open a terminal in the folder containing `sdk`, `examples` and `samples`. A virtual environment is recommended. The first installation needs internet access.

```shell
python -m pip install ./sdk/python
python examples/python/01_replay.py
```

Look for `EMG 16 / IMU 10 samples OK`. The numbers refer to **sample counts** for the two streams.

Run `python examples/python/03_record.py --replay` to export `emg.csv`, `imu.csv` and `quality.json` to the folder printed in the terminal. [Read the fields and units](docs/data-files_EN.md)

## Compare movements

After extracting the SDK, open [examples/motion/index.html](examples/motion/index.html) in a browser and select **EN**. **Force replay** shows five tasks from the [Snow Origin EmgForce–4D film](https://snoworigin.tech/zh). Hover over a fingertip to follow one finger across the views, or click a panel to enlarge it. The recorded forces are part of the film. The SDK does not infer them.

https://github.com/user-attachments/assets/d288c141-b7b4-4be7-90e6-34096e42c120

**Live USB.** After [Python setup](sdk/python/README.md), run `python examples/python/10_live_motion.py --lang en` or launch [Live.cmd](examples/motion/Live.cmd) on Windows. Choose **Connect USB** and select the band port. **Motion demo** and **Compare** share the live stream. The EMG reference is 2000 Hz per channel. [Live demo guide](examples/python/README.md#motion-comparison)

For offline presentations, run `python examples/python/07_motion.py --demo --lang en` to create a portable `motion.html`. The offline motion and comparison views use synthetic data.

[↑ Quick navigation](#quick-navigation) · [Electrodes and units](docs/protocol/electrodes.md) · [Changelog](CHANGELOG_EN.md) · [Downloads and verification](docs/release_EN.md)
