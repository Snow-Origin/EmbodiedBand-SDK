# 兼容范围

[English](compatibility_EN.md) · **简体中文**

[首页](../README.md#简体中文) · [USB 协议](protocol/usb.md#简体中文) · [五种连接协议](protocol/README.md#简体中文)

![Viewer、Python、ROS 2 均提供五种连接，默认有线](assets/paths.svg)

SDK **0.4.15** 对照 XJ002 **V1.68** 腕带固件 **0.3.7** 的通信协议开发。0.3.7 是参考版本，尚未确定最低兼容固件。查看[机器可读矩阵](compatibility.json)和[版本发布说明](release.md)。

| 组合 | 当前范围 | 验证状态 |
| --- | --- | --- |
| [C / C++ SDK](../sdk/c/README.md#简体中文) · 0.4.15 | C99，C++11 调用，Windows / macOS / Linux USB，离线回放 | 三平台编译和回放、Windows MinGW GCC、macOS 与 Linux 虚拟串口已测，USB 实机待验。Cortex-M4 仅交叉编译，实机待验 |
| C SDK · 无线 | Linux UDP 示例、BLE 通知解码、网关 USB 帧解析 | 需自行管理连接与重排，实机待验 |
| [ROS 2 Jazzy](../ros2/README.md#简体中文) · Ubuntu 24.04 | 五个话题、五种连接、回放 | 离线 CI，实机吞吐待验 |
| Windows · Python 3.12 · pySerial 3.5 | 安装、回放、CSV、模拟串口 | 已离线测试 |
| SDK · 单腕带主动发现 | 69 B 状态、手别查询、电量字段 | 模拟串口已测，实机待验 |
| Python / ROS 2 · 同机双普通 Wi-Fi | 两只 STA 地址、共享 UDP 端口、独立对时和录制 | 双 IP 回环已测，实机待验。双腕带只支持双 USB 或双普通 Wi-Fi |
| SDK · 两个原生 USB 串口 | 左右手 ID、双路时钟交换与分目录录制 | 模拟时序已测，同步精度与长期漂移待实测 |
| SDK · Windows 和 Ubuntu | Python 3.10、3.12 持续集成 | 仅离线，串口权限和硬件兼容需另验 |
| XJ002 V1.68 · 腕带 USB 直连 · 无接收器 | EMG R6F2 / v2，IMU v6–v11 | 已实现接收，实机待验 |
| V1.68 Viewer · Windows · Python 3.12 · PySide6 6.8.3 | 默认 USB 有线，另有 BLE、Wi-Fi UDP 和两种接收器入口 | 已离线检查 QML 加载和选项切换，实机待验 |
| [Viewer 双手模式](sop/dual-recording.md) | 双 USB 直连或双普通 Wi-Fi UDP，按左右手或 A/B 录制 | 模拟设备与双 IP 回环已测，双腕带实机待验 |
| [Viewer 无线升级](sop/firmware.md) | 兼容腕带的 BLE 直连和普通 Wi-Fi，支持启动自检与可选 U8 核验 | 模拟 BLE、TCP 回环和界面测试通过。对外版实机升级待验 |
| [Viewer 烧录](sop/firmware.md) · esptool 4.13.0 | V1.68 格式 2 的 `.sofw`，腕带与 Dongle 分别通过 USB 写入 | 已离线导入 0.3.7 USB 包，模拟写入与回读，实机待验 |
| Python / ROS 2 · BLE、Wi-Fi UDP、BLE / ESP-NOW 接收器 | [无线连接](../sdk/python/README.md#简体中文) | BLE 模拟、UDP 回环和接收器模拟已测，实机待验 |

V1.68 是产品硬件版本。SDK、腕带固件、接收器固件各自编号。使用指南以有线为默认入口。部分测试固件（例如 0.3.6）可能默认 BLE，重新开机还可能恢复设备保存的设置。请按实际灯色选模式。

本版未声明实测采样率、同步精度、续航、电极丝印映射或具体固件的兼容保证。验证新组合时应记录两端版本、默认模式、连续采集时长、双流缺口和断线重连结果。

BLE 模式请求依赖可选特征 0B 和认证配对。示例针对使用 BLE 地址的 Windows 和 Linux，不支持 macOS 的 CoreBluetooth 标识符。BLE 切换、呼吸灯和双 Wi-Fi 精度均待实机验证。
