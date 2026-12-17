<p align="left">
  <img src="docs/assets/snow-origin-on-black.svg" width="75%" alt="雪梦未来 · Snow Origin">
</p>

# Snow Origin EmbodiedBand SDK

**English** · [简体中文](README_ZH.md) · [All guides](docs/README.md) · [Releases](https://github.com/Snow-Origin/EmbodiedBand-SDK/releases)

**[Download source](https://github.com/Snow-Origin/EmbodiedBand-SDK/archive/refs/heads/ZK.zip)** · [Record in Viewer](#record-in-viewer) · [Developer guides](#quick-navigation)

## Compare movements

**EmgForce–4D** · Watch wrist EMG and fingertip forces change across five tasks, from grasping objects to unplugging a cable.

https://github.com/user-attachments/assets/d288c141-b7b4-4be7-90e6-34096e42c120

> Fingertip forces come from the [Snow Origin film](https://snoworigin.tech/zh). The band records EMG and motion data. The SDK does not estimate fingertip forces.

## Record in Viewer

On Windows with Python 3.12, [record your first 10 seconds](docs/quick-start_EN.md) or [record two bands together](docs/sop/dual-recording_EN.md#dual-recording-in-the-viewer). Disconnect before switching applications. [Viewer guide](tools/viewer/README.md)

## Fit and connections

![Illustration of the XJ002 on the forearm. Follow the markings on your band for orientation.](docs/assets/wearing.png)

Use the markings on your band to check orientation. [Wristband guide (Chinese PDF)](docs/EmbodiedBand-Guide-ZH.pdf) · [Electrodes and units](docs/protocol/electrodes.md)

- **One band** supports direct USB, direct BLE, Wi-Fi UDP, a BLE dongle or an ESP-NOW dongle. Start with USB.
- **Two bands** support dual USB or dual standard Wi-Fi UDP. [Compare connections](docs/sop/connection_EN.md)

## Quick navigation

[Python setup](sdk/python/README.md#installation-and-self-check) · [C / C++ build](sdk/c/README.md) · [ROS 2 Jazzy](ros2/README.md#1--build) · [Python examples](examples/python/README.md)

**Band edition 0.4.16** · [Record one band](examples/python/README.md#one-band) · [Record two bands](examples/python/README.md#two-bands) <!-- band -->

**Band + Ego edition 0.4.16** · [Joint recording](ego/README.md) · [UVC (default)](ego/README.md#option-1--record-with-uvc-default) · [Native Orbbec SDK](ego/README.md#option-2--record-with-the-native-orbbec-ego-sdk) <!-- ego -->

<details>
<summary>Protocols, device controls and firmware updates</summary>

- [Protocols](docs/protocol/README.md) · [USB](docs/protocol/usb.md) · [BLE](docs/protocol/ble.md) · [Wi-Fi](docs/protocol/wifi.md) · [Gateways](docs/protocol/gateway.md) · [Commands](docs/protocol/controls.md)
- [Buttons and LEDs](docs/sop/buttons-leds_EN.md) · [Switch modes](docs/sop/buttons-leds_EN.md#buttons-and-mode-switching) · [Charging](docs/sop/charging_EN.md)
- [Wireless OTA](docs/sop/firmware_EN.md#band-ota-update) · [USB flashing](docs/sop/firmware_EN.md#usb-flash-preparation) · [Minute uploads (optional firmware)](docs/protocol/wifi.md#4--psram-minute-upload-extension)

[Read the fields and units](docs/data-files_EN.md)

</details>

## Deploy with an AI agent

Open the project at the SDK root and give your agent the prompt below. [AGENTS.md](AGENTS.md) and the [SDK skill](.agents/skills/embodiedband-sdk/SKILL.md) also cover the Viewer, C/C++ and ROS 2.

> Read `.agents/skills/embodiedband-sdk/SKILL.md`. Install the Python SDK on this machine, verify the installation and report the result. Leave device settings unchanged.

---

[Troubleshooting](docs/sop/troubleshooting_EN.md) · [Compatibility](docs/compatibility_EN.md) · [Changelog](CHANGELOG_EN.md) · [Downloads and verification](docs/release_EN.md) · [↑ Back to top](#snow-origin-embodiedband-sdk)
