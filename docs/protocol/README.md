# XJ002 V1.68 protocol reference

**English** · [简体中文](#简体中文)

[Home](../../README.md) · [Timing and data](data-model.md) · [Electrodes and units](electrodes.md) · [Test vectors](../../samples/README.md)

![Five acquisition paths](../assets/en/paths.svg)

Start with direct USB. Pick a transport below before interpreting shared payloads. Firmware version, build options and advertised capabilities determine available commands. This reference covers V1.68 acquisition and its gateways. Optional extensions vary by build.

| Transport | Session and framing | SDK support |
| --- | --- | --- |
| [USB CDC](usb.md) | NBC1 / NBU1 · probe, claim, renew, release | C · Python · ROS 2 · Viewer |
| [BLE](ble.md) | GATT · INFO · Notify · F2 / F3 | Python · ROS 2 · Viewer · C callbacks with platform BLE |
| [Wi-Fi](wifi.md) | UDP live, TCP compatibility, batch | Python · ROS 2 · Viewer · C Linux live UDP reference |
| [BLE Dongle](gateway.md) | USB ↔ GATT | Python · ROS 2 · Viewer · C frame and identity parsers |
| [ESP-NOW Dongle](gateway.md) | USB ↔ NBH1 / NBR1 | Python · ROS 2 · Viewer · C frame and identity parsers |

- [Shared payloads and controls](controls.md) · Identity, EMG codecs, IMU, synchronization, retransmission, rates, filters and maintenance.
- [Wire examples](../../samples/protocol.json) · Synthetic addresses, read-only requests, replies and samples. Run `python samples/check_protocol.py` offline without a device.
- Multibyte integers default to little-endian, packed, with zero-based offsets. Raw EMG channels use big-endian int24. Hex bytes are space-separated. Send ASCII magic strings literally. CRC32 follows zlib.crc32.
- Keep separate reassembly, duplicate detection and clocks per device and connection. [Python](../../sdk/python/README.md) and [ROS 2](../../ros2/README.md) support all five live transports. Wi-Fi uses UDP. USB is the default. The examples do not provision, flash or switch modes.

---

## 简体中文

[English](#xj002-v168-protocol-reference) · **XJ002 V1.68 通信协议**

[首页](../../README.md#简体中文) · [时间与数据](data-model.md#简体中文) · [电极与单位](electrodes.md#简体中文) · [测试向量](../../samples/README.md#简体中文)

![五种采集入口](../assets/paths.svg)

默认使用 USB 直连。先按实际接入方式选择下表中的协议，再查共享负载。固件版本、构建选项和设备能力决定可用命令。本文按 V1.68 采集端及配套网关的接口整理，不能据此推断每个固件都实现所有扩展。

| 路径 | 会话与封装 | 本版开发入口 |
| --- | --- | --- |
| [USB CDC](usb.md#简体中文) | NBC1 / NBU1 · 探测、认领、续租、释放 | C · Python · ROS 2 · Viewer |
| [BLE](ble.md#简体中文) | GATT · INFO · Notify · F2 / F3 | Python · ROS 2 · Viewer · C 接收回调，需平台 BLE 层 |
| [Wi-Fi](wifi.md#简体中文) | UDP 实时、TCP 兼容、间歇上传 | Python · ROS 2 · Viewer · C Linux 实时 UDP 参考 |
| [BLE Dongle](gateway.md#简体中文) | USB ↔ GATT | Python · ROS 2 · Viewer · C 可解析指定源的 USB 帧与身份 |
| [ESP-NOW Dongle](gateway.md#简体中文) | USB ↔ NBH1 / NBR1 | Python · ROS 2 · Viewer · C 可解析指定源的 USB 帧与身份 |

- [共享负载与控制](controls.md#简体中文) · 手别、EMG 编码、IMU、对时、补发、采样率、滤波、扩展控制与维护。
- [线格式样例](../../samples/protocol.json) · 仅含合成地址和只读请求、响应、采集样例。执行 `python samples/check_protocol.py` 离线核对，无需连接设备。
- 多字节整数默认小端、无对齐填充，偏移从 0 开始。EMG 原始通道为大端 int24。十六进制字段以空格分隔，ASCII 魔数按字面发送。CRC32 与 zlib.crc32 一致。
- 每台设备和每次连接独立维护重组、去重和时钟。[Python](../../sdk/python/README.md#简体中文) 和 [ROS 2](../../ros2/README.md#简体中文) 支持表中五种实时连接，普通 Wi-Fi 使用 UDP，默认仍为 USB。协议示例不执行配网、刷写或模式切换。
