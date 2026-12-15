# 兼容范围

[首页](../README.md) · [USB 协议](protocol/usb.md)

![Viewer 提供五个连接入口，Python SDK 的实时接口目前只实现 USB 直连](assets/paths.svg)

| 组合 | 当前范围 | 验证状态 |
| --- | --- | --- |
| Windows · Python 3.12 · pySerial 3.5 | 安装、回放、CSV、模拟串口 | 已离线测试 |
| XJ002 V1.68 · 腕带 USB 直连 · 无接收器 | EMG R6F2 / v2，IMU v6–v11 | 已实现接收，实机待验 |
| V1.68 Viewer · Windows · Python 3.12 · PySide6 6.8.3 | 默认 USB 有线，另有 BLE、Wi-Fi UDP 和两种接收器入口 | 已离线检查 QML 加载和选项切换，实机待验 |
| [Viewer 烧录](sop/firmware.md) · esptool 4.13.0 | V1.68 格式 2 的 `.sofw`，腕带与 Dongle 分别通过 USB 写入 | 已离线导入 0.3.7 USB 包，模拟写入与回读，实机待验 |
| Python SDK · BLE、普通 Wi-Fi、BLE / ESP-NOW 接收器 | 通信参考 | SDK 暂无对应传输接口 |

V1.68 是产品硬件版本。SDK、腕带固件、接收器固件各自编号。使用指南以有线为默认入口。部分测试固件（例如 0.3.6）可能默认 BLE，重新开机还可能恢复设备保存的设置。请按实际灯色选模式。

本版未声明实测采样率、同步精度、续航、电极丝印映射或具体固件的兼容保证。验证新组合时应记录两端版本、默认模式、连续采集时长、双流缺口和断线重连结果。
