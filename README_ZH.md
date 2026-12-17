<p align="left">
  <img src="docs/assets/snow-origin-on-black.svg" width="75%" alt="雪梦未来 · Snow Origin">
</p>

# Snow Origin EmbodiedBand SDK

[English](README.md) · **简体中文** · [全部文档](docs/README_ZH.md) · [已发布版本](https://github.com/Snow-Origin/EmbodiedBand-SDK/releases)

**[下载源码](https://github.com/Snow-Origin/EmbodiedBand-SDK/archive/refs/heads/ZK.zip)** · [Viewer 录制](#viewer-录制) · [开发文档](#快速导航)

## 看动作怎样影响信号

**EmgForce–4D** · 从抓取到插拔，观察五个动作中的腕部肌电与指尖受力变化。

https://github.com/user-attachments/assets/68df306d-b472-4968-b8f0-5586251f26e1

> 视频中的指尖力来自[雪梦未来官网原片](https://snoworigin.tech/zh)。手环采集肌电与运动数据，SDK 不推算指尖力。

## Viewer 录制

用 Windows 和 Python 3.12 [录制第一段 10 秒数据](docs/quick-start.md)，或[同时录制两只手环](docs/sop/dual-recording.md#viewer-双手录制)。切换采集程序前，请断开当前连接。[Viewer 使用说明](tools/viewer/README_ZH.md)

## 佩戴与连接

![XJ002 手环佩戴位置示意，方向以实物标识为准](docs/assets/wearing.png)

请按手环实物标识确认方向。[佩戴手册（PDF）](docs/EmbodiedBand-Guide-ZH.pdf) · [电极与单位](docs/protocol/electrodes.md#简体中文)

- **单手环**支持 USB 直连、BLE 直连、Wi-Fi UDP、BLE 接收器和 ESP-NOW 接收器。首次使用建议选择 USB。
- **双手环**支持双 USB 或双普通 Wi-Fi UDP。[比较连接方式](docs/sop/connection.md)

## 快速导航

[Python 安装](sdk/python/README_ZH.md#安装与自检) · [C / C++ 编译](sdk/c/README_ZH.md) · [ROS 2 Jazzy](ros2/README_ZH.md#1--构建) · [Python 示例](examples/python/README_ZH.md)

**手环版 0.4.16** · [单手环采集](examples/python/README_ZH.md#单腕带采集) · [双手环采集](examples/python/README_ZH.md#双腕带采集) <!-- band -->

**手环 + Ego 版 0.4.16** · [联合录制](ego/README_ZH.md) · [UVC（默认）](ego/README_ZH.md#方式一--uvc-实机录制默认) · [Orbbec 原生 SDK](ego/README_ZH.md#方式二--orbbec-ego-原生录制) <!-- ego -->

<details>
<summary>通信协议、设备操作与固件更新</summary>

- [通信协议](docs/protocol/README_ZH.md) · [USB](docs/protocol/usb.md#简体中文) · [BLE](docs/protocol/ble.md#简体中文) · [Wi-Fi](docs/protocol/wifi.md#简体中文) · [接收器](docs/protocol/gateway.md#简体中文) · [控制命令](docs/protocol/controls.md#简体中文)
- [按键与灯效](docs/sop/buttons-leds.md) · [切换模式](docs/sop/buttons-leds.md#按键与模式切换) · [充电](docs/sop/charging.md)
- [OTA 无线升级](docs/sop/firmware.md#腕带-ota-无线升级) · [USB 烧录](docs/sop/firmware.md#usb-烧录准备) · [每分钟上传（需固件支持）](docs/protocol/wifi.md#4--psram-分钟上传扩展)

[查看字段与单位](docs/data-files.md)

</details>

## 让 AI 部署 SDK

在源码根目录打开项目，将下面的指令交给 AI 助手。[AGENTS.md](AGENTS.md) 和 [SDK Skill](.agents/skills/embodiedband-sdk/SKILL.md) 也提供 Viewer、C/C++ 和 ROS 2 的部署说明。

> 读取 `.agents/skills/embodiedband-sdk/SKILL.md`，在这台机器上安装 Python SDK，检查安装结果，不改动设备设置。

---

[故障排查](docs/sop/troubleshooting.md) · [兼容范围](docs/compatibility.md) · [更新记录](CHANGELOG.md) · [下载与校验](docs/release.md) · [↑ 返回顶部](#snow-origin-embodiedband-sdk)
