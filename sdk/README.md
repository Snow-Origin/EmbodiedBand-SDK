# EmbodiedBand SDK

**English** · [简体中文](README_ZH.md)　｜　Version 0.4.16

[Home](../README.md) · [Documentation](../docs/README.md) · [Compatibility](../docs/compatibility_EN.md)

Extract the entire ZIP so all examples can read `samples/session-01.hex`. No code required? [Start the Viewer](../docs/quick-start_EN.md).

| Guide | Environment and working directory | First result without hardware |
| --- | --- | --- |
| [Python](python/README.md) | Python 3.10+, repository root | Run [example 01](../examples/python/README.md#without-a-band) and look for `EMG 16 / IMU 10 samples OK`. |
| [C / C++](c/README.md) | CMake and a C99 compiler, `sdk/c/`. C++ can call the C API. | `wrist_replay` prints sample values and counts for both streams. |
| [ROS 2 Jazzy](../ros2/README.md) | Ubuntu 24.04 with colcon, repository root | Subscribe before replay. The first EMG block has `first_seq=100`. |

## Choose a connection

- [Python](python/README.md#five-live-transports) and [ROS 2](../ros2/README.md) use the same five transport names. Direct USB is the default. For two bands use [dual USB or dual Wi-Fi UDP](../docs/sop/dual-recording_EN.md).
- The [C SDK](c/README.md) includes desktop USB and macOS/Linux UDP examples. Applications manage BLE connections and receiver sessions. [Check protocol coverage](../docs/protocol/README.md).

![Connections and transport parameters](../docs/assets/en/paths.svg)
