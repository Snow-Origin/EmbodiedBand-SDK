# 通信协议

**简体中文** · [English](README_EN.md)

[首页](../../README.md) · [数据定义](data-model.md) · [合成帧和预期输出](../../samples/README.md) · [电极对照与单位换算](electrodes.md)

![按连接路径选择协议，USB 直连腕带和通过 USB 接收器转发是两条不同路径](../assets/paths.svg)

| 接入方式 | 文档范围 | 本版 Python SDK |
| --- | --- | --- |
| [USB 有线直连](usb.md) | 会话、帧头、EMG 与 IMU 负载、异常恢复 | 默认实现 |
| [BLE](ble.md) | 服务、订阅与分片概要 | 未实现 |
| [USB 接收器](gateway.md) | BLE 和 ESP-NOW 转发路径 | 未实现 |
| [普通 Wi-Fi](wifi.md) | 发现、实时传输与时间同步端口 | 未实现 |

建议先将样例十六进制文本还原成字节流，按 USB 帧长切包，再与两份 CSV 逐行比较。协议版本由帧内字段决定，不要用 SDK 版本推断。
