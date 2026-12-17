<p align="left">
  <img src="docs/assets/snow-origin-on-black.svg" width="75%" alt="雪梦未来 · Snow Origin">
</p>

# Snow Origin EmbodiedBand SDK

[English](README.md) · **简体中文** · [全部文档](docs/README_ZH.md)

XJ002 V1.68 手环可采集 **16 通道表面肌电**（EMG）和 **九轴运动数据**（IMU）。肌电采样率为 **每通道 2000 Hz**。

**[下载源码](https://github.com/Snow-Origin/EmbodiedBand-SDK/archive/refs/heads/ZK.zip)** · [离线回放](#无设备回放) · [连接手环](#usb-实时演示) · [Viewer 录制](#viewer-录制)

## 看动作怎样影响信号

**EmgForce–4D** · 从抓取到插拔，观察五个动作中的腕部肌电与指尖受力变化。

https://github.com/user-attachments/assets/68df306d-b472-4968-b8f0-5586251f26e1

> 视频中的指尖力来自[雪梦未来官网原片](https://snoworigin.tech/zh)。连接手环后，可实时查看肌电与运动数据。SDK 不推算指尖力。

<details>
<summary>离线体验交互演示，无需手环或 Python</summary>

解压源码后，用浏览器打开 [examples/motion/index.html](examples/motion/index.html)。在「力感知回放」中，将鼠标移到指尖可跨视图追踪同一根手指，点击画面可放大。「动作示例」和「指标对比」在离线模式下使用合成数据。

完成下方 Python 安装后，运行 `python examples/python/07_motion.py --demo` 可生成便于分享的单文件 `motion.html`。

</details>

## 从这里开始

本页对应 **ZK 分支的 SDK 0.4.16**。体验新版演示请使用顶部的「下载源码」。[已发布版本](https://github.com/Snow-Origin/EmbodiedBand-SDK/releases)中的示例可能不同。

### 无设备回放

准备 Python 3.10 或更高版本。解压后，在包含 `sdk`、`examples` 和 `samples` 的目录打开终端。建议使用虚拟环境，首次安装需要联网。

```shell
python -m pip install ./sdk/python
python examples/python/01_replay.py
```

看到 `EMG 16 / IMU 10 samples OK` 即回放成功。16 和 10 分别是 [EMG 样例](samples/emg.csv)和 [IMU 样例](samples/imu.csv)的样本数。

### USB 实时演示

1. 完成上方的 Python 安装。用 USB 数据线连接已开机、处于有线模式的手环，关闭占用串口的 Viewer。
2. 在 Windows 双击 [Live.cmd](examples/motion/Live.cmd)，或在源码根目录运行 `python examples/python/10_live_motion.py`。
3. 在本机网页点击「连接手环」，选择手环串口并开始采集。跟随提示完成静止、轻握、放松和转腕，在「指标对比」中查看同一轮的信号变化。

每轮 10 秒，手部动画仅用于提示动作。[查看采样率与断流提示](examples/python/README_ZH.md#动作对照)

### Viewer 录制

用 Windows 和 Python 3.12 [录制第一段 10 秒数据](docs/quick-start.md)，或[同时录制两只手环](docs/sop/dual-recording.md#viewer-双手录制)。切换采集程序前，请断开当前连接。

<details>
<summary>预览 Viewer 单手和双手界面（合成数据）</summary>

![Viewer 单手模式的 16 通道肌电波形](docs/assets/viewer.png)

![Viewer 双手模式的两组肌电波形](docs/assets/viewer-dual.png)

[查看九轴 IMU 界面](docs/assets/viewer-imu.png) · [Viewer 使用说明](tools/viewer/README_ZH.md)

</details>

## 佩戴与连接

![XJ002 手环佩戴位置示意，方向以实物标识为准](docs/assets/wearing.png)

请按手环实物标识确认方向。[佩戴手册（PDF）](docs/EmbodiedBand-Guide-ZH.pdf) · [电极与单位](docs/protocol/electrodes.md#简体中文)

- **单手环**支持 USB 直连、BLE 直连、Wi-Fi UDP、BLE 接收器和 ESP-NOW 接收器。首次使用建议选择 USB。
- **双手环**支持双 USB 或双普通 Wi-Fi UDP。[比较连接方式](docs/sop/connection.md)

## 快速导航

[Python 安装](sdk/python/README_ZH.md#安装与自检) · [C / C++ 编译](sdk/c/README_ZH.md#1--编译与回放) · [ROS 2 Jazzy](ros2/README_ZH.md#1--构建) · [Python 示例](examples/python/README_ZH.md)

**手环版 0.4.16** · [单手环采集](examples/python/README_ZH.md#单腕带采集) · [双手环采集](examples/python/README_ZH.md#双腕带采集) <!-- band -->

**手环 + Ego 版 0.4.16** · [联合录制](ego/README_ZH.md) · [UVC（默认）](ego/README_ZH.md#方式一--uvc-实机录制默认) · [Orbbec 原生 SDK](ego/README_ZH.md#方式二--orbbec-ego-原生录制) · [合成示例](ego/README_ZH.md#先运行两秒合成示例) <!-- ego -->

<details>
<summary>通信协议、设备操作与固件更新</summary>

- [通信协议](docs/protocol/README_ZH.md) · [USB](docs/protocol/usb.md#简体中文) · [BLE](docs/protocol/ble.md#简体中文) · [Wi-Fi](docs/protocol/wifi.md#简体中文) · [接收器](docs/protocol/gateway.md#简体中文) · [控制命令](docs/protocol/controls.md#简体中文)
- [按键与灯效](docs/sop/buttons-leds.md) · [切换模式](docs/sop/buttons-leds.md#按键与模式切换) · [充电](docs/sop/charging.md)
- [OTA 无线升级](docs/sop/firmware.md#腕带-ota-无线升级) · [USB 烧录](docs/sop/firmware.md#usb-烧录准备) · [每分钟上传（需固件支持）](docs/protocol/wifi.md#4--psram-分钟上传扩展)

运行 `python examples/python/03_record.py --replay` 可导出 `emg.csv`、`imu.csv` 和 `quality.json`。[查看字段与单位](docs/data-files.md)

</details>

## 让 AI 部署 SDK

在源码根目录打开项目，将下面的指令交给 AI 助手。[AGENTS.md](AGENTS.md) 和 [SDK Skill](.agents/skills/embodiedband-sdk/SKILL.md) 也提供 Viewer、C/C++ 和 ROS 2 的部署说明。

> 读取 `.agents/skills/embodiedband-sdk/SKILL.md`，在这台机器上安装 Python SDK，运行无设备回放并报告结果，不改动设备设置。

---

[故障排查](docs/sop/troubleshooting.md) · [兼容范围](docs/compatibility.md) · [更新记录](CHANGELOG.md) · [下载与校验](docs/release.md) · [↑ 返回顶部](#snow-origin-embodiedband-sdk)
