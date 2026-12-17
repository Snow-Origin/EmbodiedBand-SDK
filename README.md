# Snow Origin EmbodiedBand SDK

**English** · [简体中文](#简体中文)　｜　[SDK index](sdk/README.md) · [Documentation](docs/README.md) · [Troubleshooting](docs/sop/troubleshooting_EN.md)

The XJ002 V1.68 wristband records **16 channels of surface EMG and nine axes of motion data**. Use the Viewer to inspect signals and save CSV files, or stream data to an application or robot with Python, C/C++ or ROS 2.

**Band edition 0.4.15** · Record one or two wristbands without camera dependencies. <!-- band -->

**Band + Ego edition 0.4.15** · [Record a USB band with a first-person camera](ego/README.md) using UVC (default) or the native Orbbec SDK. <!-- ego -->

[Wristband guide · PDF in Chinese](docs/EmbodiedBand-Guide-ZH.pdf) · [Published ZIPs](https://github.com/Snow-Origin/EmbodiedBand-SDK/releases) · [Compatibility](docs/compatibility_EN.md)

<p align="center">
  <img src="docs/assets/snow-origin-on-black.svg" width="100%" alt="雪梦未来 · Snow Origin">
</p>

![Illustration of the XJ002 on the forearm. Follow the markings on your band for orientation.](docs/assets/wearing.png)

## Start here

| Goal | First step | What to expect |
| --- | --- | --- |
| Inspect data without a band | Open the [EMG sample](samples/emg.csv) or [IMU sample](samples/imu.csv) | One row per sample, no installation required |
| Record in the Viewer | [Record 10 seconds](docs/quick-start_EN.md) · [Record two bands](docs/sop/dual-recording_EN.md#dual-recording-in-the-viewer) | View both signals and save CSV files per device |
| Build an application | [Python](sdk/python/README.md) · [C / C++](sdk/c/README.md) | Replay a shared sample, then read live data |
| Connect a robot | [ROS 2 Jazzy](ros2/README.md) | Subscribe to EMG and IMU topics and record with rosbag2 |

The Viewer, Python SDK and ROS 2 default to direct USB. A single band supports [five connections](docs/sop/connection_EN.md). Two bands require two direct USB connections or two standard Wi-Fi UDP connections. Disconnect before switching applications.

<details open>
<summary>Preview single and dual modes in the Viewer (synthetic data)</summary>

![Viewer showing 16 channels of EMG for one band](docs/assets/en/viewer.png)

![Viewer showing two sets of EMG channels in dual mode](docs/assets/en/viewer-dual.png)

[See the nine-axis IMU view](docs/assets/en/viewer-imu.png) · [Viewer guide](tools/viewer/README.md)

</details>

## Deploy with an AI agent

Open this checkout at the SDK root and point your agent to the [EmbodiedBand SDK skill](.agents/skills/embodiedband-sdk/SKILL.md). If you are starting from the GitHub URL, clone the SDK branch explicitly: `git clone --branch ZK https://github.com/Snow-Origin/EmbodiedBand-SDK.git`. [AGENTS.md](AGENTS.md) is the repo entry point for agents.

> Read `.agents/skills/embodiedband-sdk/SKILL.md`. Set up the Python SDK on this machine, run the no-device replay, and report the result. Do not change device settings.

You can ask for Windows Viewer, C/C++, or ROS 2 Jazzy instead of Python.

## Replay data without a band

Use Python 3.10 or later. The Viewer is optional. Extract the SDK ZIP and open a terminal in the folder containing `sdk`, `examples` and `samples`. A virtual environment is recommended. The first installation needs internet access.

```shell
python -m pip install ./sdk/python
python examples/python/01_replay.py
```

Look for `EMG 16 / IMU 10 samples OK`. The numbers refer to **sample counts** for the two streams.

Run `python examples/python/03_record.py --replay` to export `emg.csv`, `imu.csv` and `quality.json` to the folder printed in the terminal. [Read the fields and units](docs/data-files_EN.md)

## Compare movements

Run `python examples/python/07_motion.py --demo --lang en` and open `motion.svg` in the output folder. Look for a rise in EMG during a grip and in angular velocity during wrist rotation.

![Synthetic demo showing the EMG response to a grip and angular velocity during rotation](docs/assets/en/motion.svg)

These synthetic signals use separate scales. With a band, follow four prompts to compare your own movements. [See the motion example](examples/python/README.md#motion-comparison)

[Nine Python examples](examples/python/README.md) · [Electrodes and units](docs/protocol/electrodes.md) · [Protocols](docs/protocol/README.md) · [Changelog](CHANGELOG_EN.md) · [Downloads and verification](docs/release_EN.md)

---

## 简体中文

[English](#snow-origin-embodiedband-sdk) · **Snow Origin EmbodiedBand SDK**　｜　[SDK 总览](sdk/README.md#简体中文) · [全部文档](docs/README.md#简体中文) · [故障排查](docs/sop/troubleshooting.md)

雪梦未来 XJ002 V1.68 手环可采集 **16 通道表面肌电（EMG）和九轴运动数据（IMU）**。通过 Viewer 查看波形、录制 CSV，或用 Python、C/C++ 和 ROS 2 将数据接入应用或机器人。

**手环版 0.4.15** · 单手或双手采集，无需相机组件。 <!-- band -->

**手环 + Ego 版 0.4.15** · [USB 腕带与第一视角相机联合录制](ego/README.md#简体中文) · 默认 UVC，可选 Orbbec 原生 SDK。 <!-- ego -->

[手环使用手册 · PDF](docs/EmbodiedBand-Guide-ZH.pdf) · [查看已发布的 ZIP](https://github.com/Snow-Origin/EmbodiedBand-SDK/releases) · [兼容范围](docs/compatibility.md)

<p align="center">
  <img src="docs/assets/snow-origin-on-black.svg" width="100%" alt="雪梦未来 · Snow Origin">
</p>

![XJ002 手环佩戴位置示意，方向以实物标识为准](docs/assets/wearing.png)

### 从这里开始

| 我想做什么 | 第一步 | 预期结果 |
| --- | --- | --- |
| 没有手环，先看数据 | 打开 [EMG 样例](samples/emg.csv) 或 [IMU 样例](samples/imu.csv) | 无需安装，每行是一个采样点 |
| 用 Viewer 录制数据 | [单腕带录制 10 秒](docs/quick-start.md) · [双腕带录制](docs/sop/dual-recording.md#viewer-双手录制) | 看到两路波形，按设备保存 CSV |
| 接入自己的程序 | [Python](sdk/python/README.md#简体中文) · [C / C++](sdk/c/README.md#简体中文) | 回放同一份样例，再读取实时数据 |
| 接入机器人 | [ROS 2 Jazzy](ros2/README.md#简体中文) | 订阅肌电和运动数据，用 rosbag2 录放 |

Viewer、Python 和 ROS 2 默认用 USB 直连。单腕带可选[五种连接方式](docs/sop/connection.md)，双腕带只支持双 USB 或双普通 Wi-Fi UDP。切换采集程序前请先断开当前连接。

<details open>
<summary>预览 Viewer 单手和双手界面（合成数据）</summary>

![Viewer 单手模式的 16 通道肌电波形](docs/assets/viewer.png)

![Viewer 双手模式的两组肌电波形](docs/assets/viewer-dual.png)

[查看九轴 IMU 界面](docs/assets/viewer-imu.png) · [Viewer 使用说明](tools/viewer/README.md#简体中文)

</details>

### 让 AI 部署 SDK

在 SDK 根目录打开项目后，把 [EmbodiedBand SDK Skill](.agents/skills/embodiedband-sdk/SKILL.md) 给你的 AI。只有 GitHub 地址时，先克隆 SDK 所在分支：`git clone --branch ZK https://github.com/Snow-Origin/EmbodiedBand-SDK.git`。[AGENTS.md](AGENTS.md) 是仓库给 AI 的入口。

> 读 `.agents/skills/embodiedband-sdk/SKILL.md`，在这台机器上安装 Python SDK，运行无设备回放并报告结果，不改动设备设置。

也可以把 Python 换成 Windows Viewer、C/C++ 或 ROS 2 Jazzy。

### 无设备回放

准备 Python 3.10 或更高版本，无需安装 Viewer。解压 SDK 完整包，在包含 `sdk`、`examples` 和 `samples` 的目录打开终端。建议使用虚拟环境，首次安装需要联网。

```shell
python -m pip install ./sdk/python
python examples/python/01_replay.py
```

看到 `EMG 16 / IMU 10 samples OK` 就说明回放成功。这里的 16 和 10 是两路**样本数**。

要把样例导出为文件，运行 `python examples/python/03_record.py --replay`。打开终端打印的目录，查看 `emg.csv`、`imu.csv` 和 `quality.json`。[查看字段与单位](docs/data-files.md)

### 看动作怎样影响信号

运行 `python examples/python/07_motion.py --demo`，打开输出目录中的 `motion.svg`。轻握时看左图的肌电变化，转腕时看右图的角速度变化。

![合成数据演示，轻握时肌电增大，缓慢转腕时角速度增大](docs/assets/motion.svg)

图中为合成数据，两张图各自缩放。接入手环后，可以按提示完成四个动作，查看自己的结果。[查看动作示例](examples/python/README.md#动作对照)

[九个 Python 示例](examples/python/README.md#简体中文) · [电极与单位](docs/protocol/electrodes.md#简体中文) · [通信协议](docs/protocol/README.md#简体中文) · [更新记录](CHANGELOG.md) · [下载与校验](docs/release.md)
