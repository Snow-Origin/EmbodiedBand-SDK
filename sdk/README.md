# EmbodiedBand SDK

**English** · [简体中文](#简体中文)　｜　Version 0.4.16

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

---

## 简体中文

[English](#embodiedband-sdk) · **EmbodiedBand SDK · 0.4.16**

[首页](../README.md#简体中文) · [全部文档](../docs/README.md#简体中文) · [兼容范围](../docs/compatibility.md)

请完整解压 ZIP，各示例共用 `samples/session-01.hex`。只想看波形和保存 CSV，可以直接[使用 Viewer](../docs/quick-start.md)。

| 开发入口 | 环境与命令执行目录 | 无设备时如何判断成功 |
| --- | --- | --- |
| [Python](python/README.md#简体中文) | Python 3.10+，仓库根目录 | [示例 01](../examples/python/README.md#无设备体验) 输出 `EMG 16 / IMU 10 samples OK` |
| [C / C++](c/README.md#简体中文) | CMake、C99 编译器，在 `sdk/c/` 下构建，C++ 可调用 C 接口 | `wrist_replay` 输出采样值和两路样本数 |
| [ROS 2 Jazzy](../ros2/README.md#简体中文) | Ubuntu 24.04、colcon，仓库根目录 | 先订阅再回放，收到的首个 EMG 块中 `first_seq=100` |

### 选择连接方式

- [Python](python/README.md#五种实时连接) 和 [ROS 2](../ros2/README.md#简体中文) 共用五种连接参数，默认 USB 直连。两只手环请选择[双 USB 或双普通 Wi-Fi UDP](../docs/sop/dual-recording.md)。
- [C SDK](c/README.md#简体中文) 提供 Windows、macOS、Linux 的 USB 示例，以及 macOS 和 Linux 的 UDP 示例。使用 BLE 或接收器时，需要应用端管理连接。[查看各协议的实现范围](../docs/protocol/README.md#简体中文)

![连接方式与 transport 参数](../docs/assets/paths.svg)
