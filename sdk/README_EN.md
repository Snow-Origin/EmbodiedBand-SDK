# EmbodiedBand SDK · 0.4.8

[简体中文](README.md) · **English**

[Home](../README_EN.md) · [Documentation](../docs/README_EN.md) · [Compatibility](../docs/compatibility_EN.md)

Extract the entire ZIP so all examples can read `samples/session-01.hex`. No code required? [Start the Viewer](../docs/quick-start_EN.md).

| Guide | Environment and working directory | First result without hardware |
| --- | --- | --- |
| [Python](python/README_EN.md) | Python 3.10+, repository root | Run [example 01](../examples/python/README_EN.md#without-a-band) and look for `EMG 16 / IMU 10 samples OK`. |
| [C / C++](c/README_EN.md) | CMake and a C99 compiler, `sdk/c/`. C++ can call the C API. | `wrist_replay` prints sample values and counts for both streams. |
| [ROS 2 Jazzy](../ros2/README_EN.md) | Ubuntu 24.04 with colcon, repository root | Subscribe before replay. The first EMG block has `first_seq=100`. |

## Choose a connection

- [Python](python/README_EN.md#five-live-transports) and [ROS 2](../ros2/README_EN.md) use the same five transport names. Direct USB is the default. For two bands use [dual USB or dual Wi-Fi UDP](../docs/sop/dual-recording_EN.md).
- The [C SDK](c/README_EN.md) includes Linux USB and UDP examples. Applications manage BLE connections and receiver sessions. [Check protocol coverage](../docs/protocol/README_EN.md).

![Connections and transport parameters](../docs/assets/en/paths.svg)
