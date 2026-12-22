# EmbodiedBand 使用与开发

[首页](../README_ZH.md) · [English](README.md) · **简体中文**　｜　[SDK 总览](../sdk/README_ZH.md) · [兼容范围](compatibility.md) · [故障排查](sop/troubleshooting.md)

首次使用手环，请先[用 Viewer 录制 10 秒](quick-start.md)。

## 连接与录制

| 我想做什么 | 指南 |
| --- | --- |
| 戴好手环，确认方向 | [佩戴和信号检查](sop/wearing.md) · [按键与灯显](sop/buttons-leds.md) · [充电与关机](sop/charging.md) |
| 选用有线、蓝牙、Wi-Fi 或接收器 | [五种连接方式](sop/connection.md) · [兼容范围](compatibility.md) |
| 查看波形，比较肌电通道 | [Viewer 使用说明](../tools/viewer/README_ZH.md) · [对齐视图、RMS 与冻结画面](../tools/viewer/README_ZH.md#比较肌电通道) |
| 保存数据并检查缺口 | [录制与导出](sop/recording.md) · [Viewer 质量报告](data-files.md#v168-viewer-实时录制) |
| 同时录制两只手环 | [Viewer 双手模式](sop/dual-recording.md#viewer-双手录制) · [Python 双腕带](sop/dual-recording.md#python-sdk-录制) · [ROS 2 双手启动](../ros2/README_ZH.md#同机双腕带) |

双腕带请选择双 USB 直连或双普通 Wi-Fi UDP。两只手环须使用同一种连接方式。[检查时间同步和完整性](sop/dual-recording.md#检查录制和同步)

## 开发与示例

| 接入方式 | 从哪里开始 | 下一步 |
| --- | --- | --- |
| Python | [安装与自检](../sdk/python/README_ZH.md#安装与自检) · [接口速查](../sdk/python/README_ZH.md#接口速查) | [USB](../examples/python/README_ZH.md#单腕带采集) · [无线](../examples/python/README_ZH.md#无线示例) · [双腕带](../examples/python/README_ZH.md#双腕带采集) |
| C / C++ | [用 CMake 编译](../sdk/c/README_ZH.md) | [C 接口头文件](../sdk/c/include/wrist_sdk.h) · [桌面采集示例](../sdk/c/examples/capture.c) |
| ROS 2 Jazzy | [构建与录包](../ros2/README_ZH.md) | [无线启动](../ros2/README_ZH.md#无线启动) · [肌电消息定义](../ros2/embodiedband_ros/msg/EmgBlock.msg) |

## 数据与协议

- **读 CSV。** Viewer 普通录制的肌电单位是 µV，Python SDK 保存整数码值。[字段和质量报告](data-files.md) · [电极对照与标称换算](protocol/electrodes.md#简体中文)
- **对齐时间。** 同一手环的 EMG 和 IMU 采样间隔不同，请按采样时间关联。[对齐示例](protocol/data-model.md#简体中文) · [样本与预期结果](../samples/README_ZH.md)
- **实现接收端。** [协议总览](protocol/README_ZH.md) · [USB](protocol/usb.md#简体中文) · [BLE](protocol/ble.md#简体中文) · [Wi-Fi](protocol/wifi.md#简体中文) · [两种接收器](protocol/gateway.md#简体中文) · [数据与控制命令](protocol/controls.md#简体中文)

## 维护与反馈

- [下载与校验](release.md) · [更新记录](../CHANGELOG.md) · [固件升级](sop/firmware.md)。日常采集无需烧录，固件包单独获取。
- [按现象排查](sop/troubleshooting.md)后仍有问题，可以[提交 Issue](https://github.com/Snow-Origin/EmbodiedBand-SDK/issues/new)。请隐去设备标识、配网信息和个人采集数据。
