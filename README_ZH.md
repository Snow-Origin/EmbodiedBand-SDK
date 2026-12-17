<p align="center">
  <img src="docs/assets/snow-origin-on-black.svg" width="100%" alt="雪梦未来 · Snow Origin">
</p>

# Snow Origin EmbodiedBand SDK

[English](README.md) · **简体中文**　｜　[全部文档](docs/README_ZH.md) · [故障排查](docs/sop/troubleshooting.md)

雪梦未来 XJ002 V1.68 手环可采集 **16 通道表面肌电（EMG）和九轴运动数据（IMU）**。首次使用建议通过 USB 有线直连。

## 快速导航

| 模块 | 直接跳转 |
| --- | --- |
| **[01 · SDK](sdk/README_ZH.md)** | [C / C++ 编译](sdk/c/README_ZH.md#1--编译与回放) · [Python 安装](sdk/python/README_ZH.md#安装与自检) · [ROS 2 构建](ros2/README_ZH.md#1--构建) |
| **[02 · 通信协议](docs/protocol/README_ZH.md)** | [USB](docs/protocol/usb.md#简体中文) · [BLE](docs/protocol/ble.md#简体中文) · [Wi-Fi](docs/protocol/wifi.md#简体中文) · [接收器](docs/protocol/gateway.md#简体中文) · [控制命令](docs/protocol/controls.md#简体中文) |
| **[03 · 上位机与 OTA](tools/viewer/README_ZH.md)** | [安装 Viewer](docs/quick-start.md#1-安装并试运行) · [录制数据](docs/quick-start.md#4-保存第一份数据) · [OTA 无线升级](docs/sop/firmware.md#腕带-ota-无线升级) · [USB 烧录](docs/sop/firmware.md#usb-烧录准备) |
| **[04 · Skills 与示例](#让-ai-部署-sdk)** | [SDK Skill](.agents/skills/embodiedband-sdk/SKILL.md) · [无设备回放](#无设备回放) · [动作 Demo](#看动作怎样影响信号) · [Python 示例](examples/python/README_ZH.md) |
| **[05 · 连接与上传](docs/sop/connection.md)** | [USB 有线（默认）](docs/sop/connection.md#默认-usb-有线直连) · [BLE 直连](examples/python/README_ZH.md#ble-直连) · [Wi-Fi UDP](examples/python/README_ZH.md#普通-wi-fi-udp) · [每分钟上传（需固件支持）](docs/protocol/wifi.md#4--psram-分钟上传扩展) |
| **[06 · 设备状态](docs/sop/buttons-leds.md)** | [LED 颜色与灯效](docs/sop/buttons-leds.md#led-状态指示) · [双击切换模式](docs/sop/buttons-leds.md#按键与模式切换) · [充电说明](docs/sop/charging.md) |

**手环版 0.4.16** · [单手环采集](examples/python/README_ZH.md#单腕带采集) · [双手环采集](examples/python/README_ZH.md#双腕带采集) <!-- band -->

**手环 + Ego 版 0.4.16** · [联合录制](ego/README_ZH.md) · [UVC（默认）](ego/README_ZH.md#方式一--uvc-实机录制默认) · [Orbbec 原生 SDK](ego/README_ZH.md#方式二--orbbec-ego-原生录制) · [合成示例](ego/README_ZH.md#先运行两秒合成示例) <!-- ego -->

[手环使用手册 · PDF](docs/EmbodiedBand-Guide-ZH.pdf) · [查看已发布的 ZIP](https://github.com/Snow-Origin/EmbodiedBand-SDK/releases) · [兼容范围](docs/compatibility.md)

![XJ002 手环佩戴位置示意，方向以实物标识为准](docs/assets/wearing.png)

## 从这里开始

| 我想做什么 | 第一步 | 预期结果 |
| --- | --- | --- |
| 没有手环，先看数据 | 打开 [EMG 样例](samples/emg.csv) 或 [IMU 样例](samples/imu.csv) | 无需安装，每行是一个采样点 |
| 用 Viewer 录制数据 | [单腕带录制 10 秒](docs/quick-start.md) · [双腕带录制](docs/sop/dual-recording.md#viewer-双手录制) | 看到两路波形，按设备保存 CSV |
| 接入自己的程序 | [Python](sdk/python/README_ZH.md) · [C / C++](sdk/c/README_ZH.md) | 回放同一份样例，再读取实时数据 |
| 接入机器人 | [ROS 2 Jazzy](ros2/README_ZH.md) | 订阅肌电和运动数据，用 rosbag2 录放 |

Viewer、Python 和 ROS 2 默认用 USB 直连。单腕带可选[五种连接方式](docs/sop/connection.md)，双腕带只支持双 USB 或双普通 Wi-Fi UDP。切换采集程序前请先断开当前连接。

<details open>
<summary>预览 Viewer 单手和双手界面（合成数据）</summary>

![Viewer 单手模式的 16 通道肌电波形](docs/assets/viewer.png)

![Viewer 双手模式的两组肌电波形](docs/assets/viewer-dual.png)

[查看九轴 IMU 界面](docs/assets/viewer-imu.png) · [Viewer 使用说明](tools/viewer/README_ZH.md)

</details>

## 让 AI 部署 SDK

在 SDK 根目录打开项目后，把 [EmbodiedBand SDK Skill](.agents/skills/embodiedband-sdk/SKILL.md) 给你的 AI。只有 GitHub 地址时，先克隆 SDK 所在分支：`git clone --branch ZK https://github.com/Snow-Origin/EmbodiedBand-SDK.git`。[AGENTS.md](AGENTS.md) 是仓库给 AI 的入口。

> 读 `.agents/skills/embodiedband-sdk/SKILL.md`，在这台机器上安装 Python SDK，运行无设备回放并报告结果，不改动设备设置。

也可以把 Python 换成 Windows Viewer、C/C++ 或 ROS 2 Jazzy。

## 无设备回放

准备 Python 3.10 或更高版本，无需安装 Viewer。解压 SDK 完整包，在包含 `sdk`、`examples` 和 `samples` 的目录打开终端。建议使用虚拟环境，首次安装需要联网。

```shell
python -m pip install ./sdk/python
python examples/python/01_replay.py
```

看到 `EMG 16 / IMU 10 samples OK` 就说明回放成功。这里的 16 和 10 是两路**样本数**。

要把样例导出为文件，运行 `python examples/python/03_record.py --replay`。打开终端打印的目录，查看 `emg.csv`、`imu.csv` 和 `quality.json`。[查看字段与单位](docs/data-files.md)

## 看动作怎样影响信号

解压 SDK 后，双击 [examples/motion/index.html](examples/motion/index.html) 即可离线演示，无需手环或 Python。**力感知回放**展示[雪梦未来官网](https://snoworigin.tech/zh) EmgForce–4D 的五段任务。鼠标悬停在指尖上可跨视图追踪同一根手指，点击任一画面可放大。力感知结果来自原片，SDK 未执行力解码。

https://github.com/user-attachments/assets/68df306d-b472-4968-b8f0-5586251f26e1

**USB 实时演示**。完成 [Python 环境安装](sdk/python/README_ZH.md)后，在 Windows 双击 [Live.cmd](examples/motion/Live.cmd)，或运行 `python examples/python/10_live_motion.py`。点击**连接手环**，选择手环串口。**动作示例**和**指标对比**共用实机数据，肌电基准为每通道 2000 Hz。[查看实机演示说明](examples/python/README_ZH.md#动作对照)

运行 `python examples/python/07_motion.py --demo` 可生成单文件 `motion.html`。该文件可离线演示，动作和对比页面使用合成数据。

[↑ 返回快速导航](#快速导航) · [电极与单位](docs/protocol/electrodes.md#简体中文) · [更新记录](CHANGELOG.md) · [下载与校验](docs/release.md)
