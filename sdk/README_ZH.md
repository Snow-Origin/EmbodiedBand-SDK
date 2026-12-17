# EmbodiedBand SDK · 0.4.12

[English](README.md) · **简体中文**

[首页](../README_ZH.md) · [全部文档](../docs/README_ZH.md) · [兼容范围](../docs/compatibility.md)

请完整解压 ZIP，各示例共用 `samples/session-01.hex`。只想看波形和保存 CSV，可以直接[使用 Viewer](../docs/quick-start.md)。

| 开发入口 | 环境与命令执行目录 | 无设备时如何判断成功 |
| --- | --- | --- |
| [Python](python/README_ZH.md) | Python 3.10+，仓库根目录 | [示例 01](../examples/python/README_ZH.md#无设备体验) 输出 `EMG 16 / IMU 10 samples OK` |
| [C / C++](c/README_ZH.md) | CMake、C99 编译器，在 `sdk/c/` 下构建，C++ 可调用 C 接口 | `wrist_replay` 输出采样值和两路样本数 |
| [ROS 2 Jazzy](../ros2/README_ZH.md) | Ubuntu 24.04、colcon，仓库根目录 | 先订阅再回放，收到的首个 EMG 块中 `first_seq=100` |

## 选择连接方式

- [Python](python/README_ZH.md#五种实时连接) 和 [ROS 2](../ros2/README_ZH.md) 共用五种连接参数，默认 USB 直连。两只手环请选择[双 USB 或双普通 Wi-Fi UDP](../docs/sop/dual-recording.md)。
- [C SDK](c/README_ZH.md) 提供 Windows、macOS、Linux 的 USB 示例，以及 macOS 和 Linux 的 UDP 示例。使用 BLE 或接收器时，需要应用端管理连接。[查看各协议的实现范围](../docs/protocol/README_ZH.md)

![连接方式与 transport 参数](../docs/assets/paths.svg)
