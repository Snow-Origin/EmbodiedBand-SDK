# 选择连接方式

[English](connection_EN.md) · **简体中文**

[快速开始](../quick-start.md) · [按键速查](buttons-leds.md) · [可选链路协议](../protocol/README_ZH.md)

## 默认 USB 有线直连

![腕带直接连接电脑，无需接收器](../assets/usb-start.svg)

线缆一端接腕带，另一端接电脑。在 Viewer 选择「USB 有线」，点击「扫描」，选择腕带并连接。一个端口同时只由一个程序打开，运行 SDK 示例前先在 Viewer 断开。

等待连接时黄灯快闪。若是蓝灯或白灯快闪，先停录和断开，然后双击一次，等重新启动完成再看灯色。普通模式按有线、BLE、普通 Wi-Fi 的顺序循环，回到黄灯快闪后刷新串口。模式切换只在本次通电期间保留。

## 单手与双手连接

单手模式提供五种连接。[双手模式](dual-recording.md)只支持两只腕带都用 USB 直连（默认），或都用普通 Wi-Fi UDP。两只腕带不能混用连接方式。

![五种连接路径对照，USB 蓝牙网关和 Wi-Fi 私有协议需要接收器](../assets/paths.svg)

以下方式可在 V1.68 Viewer 左上角选择，需要相应的固件或配件。[Python](../../sdk/python/README_ZH.md) 和 [ROS 2](../../ros2/README_ZH.md) 可通过 transport 选择同样的五种连接。

| 接法 | 如何区分 |
| --- | --- |
| BLE 直连 | 通过电脑蓝牙连接，按设备地址区分同名腕带 |
| USB 蓝牙网关 | 电脑接入接收器，再由接收器连接 BLE 腕带 |
| Wi-Fi 私有协议 | 使用匹配的 ESP-NOW 模式和接收器，不在普通双击循环中 |
| Wi-Fi UDP | 腕带与电脑接入同一局域网，区分实时传输和间歇上传 |
