# Snow Origin EmbodiedBand SDK

[English](README.md) · **简体中文**　｜　[SDK 总览](sdk/README_ZH.md) · [全部文档](docs/README_ZH.md) · [故障排查](docs/sop/troubleshooting.md)

雪梦未来 XJ002 V1.68 手环可采集 **16 通道表面肌电（EMG）和九轴运动数据（IMU）**。通过 Viewer 查看波形、录制 CSV，或用 Python、C/C++ 和 ROS 2 将数据接入应用或机器人。

**手环版 0.4.14** · 单手或双手采集，无需相机组件。 <!-- band -->

**手环 + Ego 版 0.4.14** · [USB 腕带与第一视角相机联合录制](ego/README_ZH.md) · 默认 UVC，可选 Orbbec 原生 SDK。 <!-- ego -->

[手环使用手册 · PDF](docs/EmbodiedBand-Guide-ZH.pdf) · [查看已发布的 ZIP](https://github.com/Snow-Origin/EmbodiedBand-SDK/releases) · [兼容范围](docs/compatibility.md)

<p align="center">
  <img src="docs/assets/snow-origin-on-black.svg" width="100%" alt="雪梦未来 · Snow Origin">
</p>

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

运行 `python examples/python/07_motion.py --demo`，打开输出目录中的 `motion.svg`。轻握时看左图的肌电变化，转腕时看右图的角速度变化。

![合成数据演示，轻握时肌电增大，缓慢转腕时角速度增大](docs/assets/motion.svg)

图中为合成数据，两张图各自缩放。接入手环后，可以按提示完成四个动作，查看自己的结果。[查看动作示例](examples/python/README_ZH.md#动作对照)

[九个 Python 示例](examples/python/README_ZH.md) · [电极与单位](docs/protocol/electrodes.md) · [通信协议](docs/protocol/README_ZH.md) · [更新记录](CHANGELOG.md) · [下载与校验](docs/release.md)
