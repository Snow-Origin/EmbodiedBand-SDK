# EmbodiedBand SDK

**English** · [简体中文](README_ZH.md)　｜　Version 0.4.17

[Home](../README.md) · [Documentation](../docs/README.md) · [Compatibility](../docs/compatibility_EN.md)

Extract the entire ZIP. To view waveforms and record CSV files, [start the Viewer](../docs/quick-start_EN.md).

| Guide | Environment and working directory | Connect a band |
| --- | --- | --- |
| [Python](python/README.md) | Python 3.10+, repository root | [Single-band capture](../examples/python/README.md#one-band) |
| [C / C++](c/README.md) | CMake and a C99 compiler, `sdk/c/` | [USB capture](c/README.md#2--verify-the-side-and-capture-over-usb) |
| [ROS 2 Jazzy](../ros2/README.md) | Ubuntu 24.04 with colcon, repository root | [Direct USB](../ros2/README.md#3--direct-usb) |

## Choose a connection

- [Python](python/README.md#five-live-transports) and [ROS 2](../ros2/README.md) use the same five transport names. Direct USB is the default. For two bands use [dual USB or dual Wi-Fi UDP](../docs/sop/dual-recording_EN.md).
- The [C SDK](c/README.md) includes desktop USB and macOS/Linux UDP examples. Applications manage BLE connections and receiver sessions. [Check protocol coverage](../docs/protocol/README.md).

![Connections and transport parameters](../docs/assets/en/paths.svg)
