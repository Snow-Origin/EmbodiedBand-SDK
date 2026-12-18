# EmbodiedBand SDK · 0.4.17

[English](README.md) · **简体中文**

[首页](../README_ZH.md) · [全部文档](../docs/README_ZH.md) · [兼容范围](../docs/compatibility.md)

请完整解压 ZIP。要查看波形和保存 CSV，可直接[使用 Viewer](../docs/quick-start.md)。

| 开发入口 | 环境与工作目录 | 连接手环 |
| --- | --- | --- |
| [Python](python/README_ZH.md) | Python 3.10+，仓库根目录 | [单手环采集](../examples/python/README_ZH.md#单腕带采集) |
| [C / C++](c/README_ZH.md) | CMake、C99 编译器，在 `sdk/c/` 下构建 | [USB 采集](c/README_ZH.md#2--确认手别与-usb-采集) |
| [ROS 2 Jazzy](../ros2/README_ZH.md) | Ubuntu 24.04、colcon，仓库根目录 | [USB 直连](../ros2/README_ZH.md#3--usb-直连) |

## 选择连接方式

- [Python](python/README_ZH.md#五种实时连接) 和 [ROS 2](../ros2/README_ZH.md) 共用五种连接参数，默认 USB 直连。两只手环请选择[双 USB 或双普通 Wi-Fi UDP](../docs/sop/dual-recording.md)。
- [C SDK](c/README_ZH.md) 提供 Windows、macOS、Linux 的 USB 示例，以及 macOS 和 Linux 的 UDP 示例。使用 BLE 或接收器时，需要应用端管理连接。[查看各协议的实现范围](../docs/protocol/README_ZH.md)

![连接方式与 transport 参数](../docs/assets/paths.svg)
