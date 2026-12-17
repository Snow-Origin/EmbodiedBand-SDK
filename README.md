<p align="left">
  <img src="docs/assets/snow-origin-on-black.svg" width="75%" alt="雪梦未来 · Snow Origin">
</p>

# Snow Origin EmbodiedBand SDK

**English** · [简体中文](README_ZH.md) · [All guides](docs/README.md)

The XJ002 V1.68 wristband records **16 channels of surface EMG at 2000 Hz per channel** and **nine axes of motion data (IMU)**.

**[Download ZK source](https://github.com/Snow-Origin/EmbodiedBand-SDK/archive/refs/heads/ZK.zip)** · [Offline replay](#replay-data-without-a-band) · [Connect a band](#live-usb-demo) · [Record in Viewer](#record-in-viewer)

## Compare movements

**EmgForce–4D** · Watch wrist EMG and fingertip forces change across five tasks, from grasping objects to unplugging a cable.

https://github.com/user-attachments/assets/d288c141-b7b4-4be7-90e6-34096e42c120

> Fingertip forces come from the [Snow Origin film](https://snoworigin.tech/zh). The live SDK demo shows EMG and motion data from the band. It does not estimate fingertip forces.

<details>
<summary>Explore the interactive demo offline without a band or Python</summary>

Extract the source ZIP, open [examples/motion/index.html](examples/motion/index.html) in a browser and select **EN**. In **Force replay**, hover over a fingertip to track it across views or click a panel to enlarge it. **Motion demo** and **Compare** use synthetic data in offline mode.

After the Python setup below, run `python examples/python/07_motion.py --demo --lang en` to create a portable `motion.html`.

</details>

## Start here

This guide covers **SDK 0.4.16 on the ZK branch**. Use the source ZIP linked above for the latest demos. [Published releases](https://github.com/Snow-Origin/EmbodiedBand-SDK/releases) may include different examples.

### Replay data without a band

Use Python 3.10 or later. Extract the ZIP and open a terminal in the folder containing `sdk`, `examples` and `samples`. A virtual environment is recommended. The first installation needs internet access.

```shell
python -m pip install ./sdk/python
python examples/python/01_replay.py
```

Look for `EMG 16 / IMU 10 samples OK`. The numbers count samples in the [EMG file](samples/emg.csv) and [IMU file](samples/imu.csv).

### Live USB demo

1. Complete the Python setup above. Connect a powered band in wired mode with a USB data cable. Close the Viewer if it is using the port.
2. Run `python examples/python/10_live_motion.py --lang en` from the SDK root. On Windows you can also double-click [Live.cmd](examples/motion/Live.cmd) and select **EN**.
3. Select **Connect USB** on the local page, choose the band port and start capture. Follow the prompts to rest, grip, relax and rotate your wrist. Open **Compare** to see how the signals changed during the same round.

Each round lasts 10 seconds. The hand animation provides cues only. [Check sample rates and stream warnings](examples/python/README.md#motion-comparison)

### Record in Viewer

On Windows with Python 3.12, [record your first 10 seconds](docs/quick-start_EN.md) or [record two bands together](docs/sop/dual-recording_EN.md#dual-recording-in-the-viewer). Disconnect before switching applications.

<details>
<summary>Preview single and dual modes in the Viewer (synthetic data)</summary>

![Viewer showing 16 channels of EMG for one band](docs/assets/en/viewer.png)

![Viewer showing two sets of EMG channels in dual mode](docs/assets/en/viewer-dual.png)

[See the nine-axis IMU view](docs/assets/en/viewer-imu.png) · [Viewer guide](tools/viewer/README.md)

</details>

## Fit and connections

![Illustration of the XJ002 on the forearm. Follow the markings on your band for orientation.](docs/assets/wearing.png)

Use the markings on your band to check orientation. [Wristband guide (Chinese PDF)](docs/EmbodiedBand-Guide-ZH.pdf) · [Electrodes and units](docs/protocol/electrodes.md)

- **One band** supports direct USB, direct BLE, Wi-Fi UDP, a BLE dongle or an ESP-NOW dongle. Start with USB.
- **Two bands** support dual USB or dual standard Wi-Fi UDP. [Compare connections](docs/sop/connection_EN.md)

## Quick navigation

[Python setup](sdk/python/README.md#installation-and-self-check) · [C / C++ build](sdk/c/README.md#1--build-and-replay) · [ROS 2 Jazzy](ros2/README.md#1--build) · [Python examples](examples/python/README.md)

**Band edition 0.4.16** · [Record one band](examples/python/README.md#one-band) · [Record two bands](examples/python/README.md#two-bands) <!-- band -->

**Band + Ego edition 0.4.16** · [Joint recording](ego/README.md) · [UVC (default)](ego/README.md#option-1--record-with-uvc-default) · [Native Orbbec SDK](ego/README.md#option-2--record-with-the-native-orbbec-ego-sdk) · [Synthetic demo](ego/README.md#try-a-two-second-synthetic-session) <!-- ego -->

<details>
<summary>Protocols, device controls and firmware updates</summary>

- [Protocols](docs/protocol/README.md) · [USB](docs/protocol/usb.md) · [BLE](docs/protocol/ble.md) · [Wi-Fi](docs/protocol/wifi.md) · [Gateways](docs/protocol/gateway.md) · [Commands](docs/protocol/controls.md)
- [Buttons and LEDs](docs/sop/buttons-leds_EN.md) · [Switch modes](docs/sop/buttons-leds_EN.md#buttons-and-mode-switching) · [Charging](docs/sop/charging_EN.md)
- [Wireless OTA](docs/sop/firmware_EN.md#band-ota-update) · [USB flashing](docs/sop/firmware_EN.md#usb-flash-preparation) · [Minute uploads (optional firmware)](docs/protocol/wifi.md#4--psram-minute-upload-extension)

Run `python examples/python/03_record.py --replay` to export `emg.csv`, `imu.csv` and `quality.json`. [Read the fields and units](docs/data-files_EN.md)

</details>

## Deploy with an AI agent

Open the project at the SDK root and give your agent the prompt below. [AGENTS.md](AGENTS.md) and the [SDK skill](.agents/skills/embodiedband-sdk/SKILL.md) also cover the Viewer, C/C++ and ROS 2.

> Read `.agents/skills/embodiedband-sdk/SKILL.md`. Install the Python SDK on this machine, run the offline replay and report the result. Leave device settings unchanged.

---

[Troubleshooting](docs/sop/troubleshooting_EN.md) · [Compatibility](docs/compatibility_EN.md) · [Changelog](CHANGELOG_EN.md) · [Downloads and verification](docs/release_EN.md) · [↑ Back to top](#snow-origin-embodiedband-sdk)
