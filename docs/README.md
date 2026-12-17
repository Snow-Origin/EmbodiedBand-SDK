# EmbodiedBand guides

[Home](../README.md) · **English** · [简体中文](#简体中文)　｜　[SDK index](../sdk/README.md) · [Compatibility](compatibility_EN.md) · [Troubleshooting](sop/troubleshooting_EN.md)

With a band, [record 10 seconds in the Viewer](quick-start_EN.md). Without one, [replay synthetic samples in Python](../README.md#replay-data-without-a-band).

## Connect and record

| Goal | Guide |
| --- | --- |
| Check fit and orientation | [Fit and signal checks](sop/wearing_EN.md) · [Buttons and LEDs](sop/buttons-leds_EN.md) · [Charging and shutdown](sop/charging_EN.md) |
| Choose wired, Bluetooth, Wi-Fi or a receiver | [Five connections](sop/connection_EN.md) · [Compatibility](compatibility_EN.md) |
| View signals and export data from one band | [Viewer guide](../tools/viewer/README.md) · [Recording and export](sop/recording_EN.md) |
| Record two bands | [Viewer dual mode](sop/dual-recording_EN.md#dual-recording-in-the-viewer) · [Python](sop/dual-recording_EN.md#python-sdk-recording) · [ROS 2 dual launch](../ros2/README.md#two-bands-on-one-computer) |

Use two direct USB connections or two standard Wi-Fi UDP connections. Both bands must use the same transport. [Check timing and completeness](sop/dual-recording_EN.md#check-timing-and-completeness)

## Development and examples

| Integration | Start here | Next steps |
| --- | --- | --- |
| Python | [Installation](../sdk/python/README.md#installation-and-self-check) · [API reference](../sdk/python/README.md#api-reference) | [Offline](../examples/python/README.md#without-a-band) · [USB](../examples/python/README.md#one-band) · [Wireless](../examples/python/README.md#wireless-examples) · [Two bands](../examples/python/README.md#two-bands) |
| C / C++ | [Build and replay with CMake](../sdk/c/README.md) | [C header](../sdk/c/include/wrist_sdk.h) · [Desktop capture example](../sdk/c/examples/capture.c) |
| ROS 2 Jazzy | [Build, replay and record](../ros2/README.md) | [Wireless startup](../ros2/README.md#wireless-startup) · [EMG message](../ros2/embodiedband_ros/msg/EmgBlock.msg) |

## Data and protocols

- **Read CSV files.** Standard Viewer recordings store EMG in µV. The Python SDK stores integer counts. [Fields and quality reports](data-files_EN.md) · [Electrodes and nominal conversions](protocol/electrodes.md)
- **Align streams.** Match EMG and IMU by sample time because their sampling intervals differ. [Timing example](protocol/data-model.md) · [Samples and expected output](../samples/README.md)
- **Build a receiver.** [Protocol index](protocol/README.md) · [USB](protocol/usb.md) · [BLE](protocol/ble.md) · [Wi-Fi](protocol/wifi.md) · [Receivers](protocol/gateway.md) · [Payloads and controls](protocol/controls.md)

## Maintenance and support

- [Downloads and verification](release_EN.md) · [Changelog](../CHANGELOG_EN.md) · [Firmware updates](sop/firmware_EN.md). Routine capture requires no update. Obtain firmware separately.
- If [troubleshooting](sop/troubleshooting_EN.md) does not solve the issue, [report it](https://github.com/Snow-Origin/EmbodiedBand-SDK/issues/new). Remove device identifiers, network settings and personal recordings before sharing.

---

## 简体中文

[首页](../README.md#简体中文) · [English](#embodiedband-guides) · **EmbodiedBand 使用与开发**　｜　[SDK 总览](../sdk/README.md#简体中文) · [兼容范围](compatibility.md) · [故障排查](sop/troubleshooting.md)

第一次使用？有手环可以[用 Viewer 录制 10 秒](quick-start.md)，没有手环可以[用 Python 回放合成样本](../README.md#无设备回放)。

### 连接与录制

| 我想做什么 | 指南 |
| --- | --- |
| 戴好手环，确认方向 | [佩戴和信号检查](sop/wearing.md) · [按键与灯显](sop/buttons-leds.md) · [充电与关机](sop/charging.md) |
| 选用有线、蓝牙、Wi-Fi 或接收器 | [五种连接方式](sop/connection.md) · [兼容范围](compatibility.md) |
| 查看波形，导出一只手环的数据 | [Viewer 使用说明](../tools/viewer/README.md#简体中文) · [录制与导出](sop/recording.md) |
| 同时录制两只手环 | [Viewer 双手模式](sop/dual-recording.md#viewer-双手录制) · [Python 双腕带](sop/dual-recording.md#python-sdk-录制) · [ROS 2 双手启动](../ros2/README.md#同机双腕带) |

双腕带请选择双 USB 直连或双普通 Wi-Fi UDP。两只手环须使用同一种连接方式。[检查时间同步和完整性](sop/dual-recording.md#检查录制和同步)

### 开发与示例

| 接入方式 | 从哪里开始 | 下一步 |
| --- | --- | --- |
| Python | [安装与自检](../sdk/python/README.md#安装与自检) · [接口速查](../sdk/python/README.md#接口速查) | [离线体验](../examples/python/README.md#无设备体验) · [USB](../examples/python/README.md#单腕带采集) · [无线](../examples/python/README.md#无线示例) · [双腕带](../examples/python/README.md#双腕带采集) |
| C / C++ | [用 CMake 编译和回放](../sdk/c/README.md#简体中文) | [C 接口头文件](../sdk/c/include/wrist_sdk.h) · [桌面采集示例](../sdk/c/examples/capture.c) |
| ROS 2 Jazzy | [构建、回放与录包](../ros2/README.md#简体中文) | [无线启动](../ros2/README.md#无线启动) · [肌电消息定义](../ros2/embodiedband_ros/msg/EmgBlock.msg) |

### 数据与协议

- **读 CSV。** Viewer 普通录制的肌电单位是 µV，Python SDK 保存整数码值。[字段和质量报告](data-files.md) · [电极对照与标称换算](protocol/electrodes.md#简体中文)
- **对齐时间。** 同一手环的 EMG 和 IMU 采样间隔不同，请按采样时间关联。[对齐示例](protocol/data-model.md#简体中文) · [样本与预期结果](../samples/README.md#简体中文)
- **实现接收端。** [协议总览](protocol/README.md#简体中文) · [USB](protocol/usb.md#简体中文) · [BLE](protocol/ble.md#简体中文) · [Wi-Fi](protocol/wifi.md#简体中文) · [两种接收器](protocol/gateway.md#简体中文) · [数据与控制命令](protocol/controls.md#简体中文)

### 维护与反馈

- [下载与校验](release.md) · [更新记录](../CHANGELOG.md) · [固件升级](sop/firmware.md)。日常采集无需烧录，固件包单独获取。
- [按现象排查](sop/troubleshooting.md)后仍有问题，可以[提交 Issue](https://github.com/Snow-Origin/EmbodiedBand-SDK/issues/new)。请隐去设备标识、配网信息和个人采集数据。
