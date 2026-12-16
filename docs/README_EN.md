# EmbodiedBand guides

[Home](../README_EN.md) · [简体中文](README.md) · **English**　｜　[SDK index](../sdk/README_EN.md) · [Compatibility](compatibility_EN.md) · [Troubleshooting](sop/troubleshooting_EN.md)

With a band, [record 10 seconds in the Viewer](quick-start_EN.md). Without one, [replay synthetic samples in Python](../README_EN.md#replay-data-without-a-band).

## Connect and record

| Goal | Guide |
| --- | --- |
| Check fit and orientation | [Fit and signal checks](sop/wearing_EN.md) · [Buttons and LEDs](sop/buttons-leds_EN.md) · [Charging and shutdown](sop/charging_EN.md) |
| Choose wired, Bluetooth, Wi-Fi or a receiver | [Five connections](sop/connection_EN.md) · [Compatibility](compatibility_EN.md) |
| View signals and export data from one band | [Viewer guide](../tools/viewer/README_EN.md) · [Recording and export](sop/recording_EN.md) |
| Record two bands | [Viewer dual mode](sop/dual-recording_EN.md#dual-recording-in-the-viewer) · [Python](sop/dual-recording_EN.md#python-sdk-recording) · [ROS 2 dual launch](../ros2/README_EN.md#two-bands-on-one-computer) |

Use two direct USB connections or two standard Wi-Fi UDP connections. Both bands must use the same transport. [Check timing and completeness](sop/dual-recording_EN.md#check-timing-and-completeness)

## Development and examples

| Integration | Start here | Next steps |
| --- | --- | --- |
| Python | [Installation](../sdk/python/README_EN.md#installation-and-self-check) · [API reference](../sdk/python/README_EN.md#api-reference) | [Offline](../examples/python/README_EN.md#without-a-band) · [USB](../examples/python/README_EN.md#one-band) · [Wireless](../examples/python/README_EN.md#wireless-examples) · [Two bands](../examples/python/README_EN.md#two-bands) |
| C / C++ | [Build and replay with CMake](../sdk/c/README_EN.md) | [C header](../sdk/c/include/wrist_sdk.h) · [Linux capture example](../sdk/c/examples/linux_capture.c) |
| ROS 2 Jazzy | [Build, replay and record](../ros2/README_EN.md) | [Wireless startup](../ros2/README_EN.md#wireless-startup) · [EMG message](../ros2/embodiedband_ros/msg/EmgBlock.msg) |

## Data and protocols

- **Read CSV files.** Standard Viewer recordings store EMG in µV. The Python SDK stores integer counts. [Fields and quality reports](data-files_EN.md) · [Electrodes and nominal conversions](protocol/electrodes_EN.md)
- **Align streams.** Match EMG and IMU by sample time because their sampling intervals differ. [Timing example](protocol/data-model_EN.md) · [Samples and expected output](../samples/README_EN.md)
- **Build a receiver.** [Protocol index](protocol/README_EN.md) · [USB](protocol/usb_EN.md) · [BLE](protocol/ble_EN.md) · [Wi-Fi](protocol/wifi_EN.md) · [Receivers](protocol/gateway_EN.md) · [Payloads and controls](protocol/controls_EN.md)

## Maintenance and support

- [Downloads and verification](release_EN.md) · [Changelog](../CHANGELOG_EN.md) · [Firmware updates](sop/firmware_EN.md). Routine capture requires no update. Obtain firmware separately.
- If [troubleshooting](sop/troubleshooting_EN.md) does not solve the issue, [report it](https://github.com/Snow-Origin/EmbodiedBand-SDK/issues/new). Remove device identifiers, network settings and personal recordings before sharing.
