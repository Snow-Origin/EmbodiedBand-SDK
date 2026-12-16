# Snow Origin EmbodiedBand SDK

**简体中文** · [English](README_EN.md)

**XJ002 具身手环 · V1.68　｜　USB 有线直连　｜　SDK 0.4.8 预览**

[Releases](https://github.com/Snow-Origin/EmbodiedBand-SDK/releases) · [SDK 总览](sdk/README.md) · [兼容矩阵](docs/compatibility.md) · [发布与验收](docs/release.md)

用一根 Type-C 数据线将手环直接连接电脑，查看 16 通道表面肌电（EMG）和九轴运动数据（IMU），或把两路数据保存为 CSV。没有手环也可用合成样例回放。

![XJ002 腕带与电脑通过 USB 直连，黄灯快闪表示等待有线连接](docs/assets/usb-start.svg)

| 你想做什么 | 从这里开始 |
| --- | --- |
| 第一次使用 | [快速开始](docs/quick-start.md) · [佩戴指南](docs/sop/wearing.md) · [打开 Viewer](tools/viewer/README.md) |
| 看懂手环反馈 | [按键、灯显与振动](docs/sop/buttons-leds.md) · [充电与关机](docs/sop/charging.md) |
| 连接并保存数据 | [连接方式](docs/sop/connection.md) · [录制与导出](docs/sop/recording.md) · [CSV 字段](docs/data-files.md) |
| 更新腕带或 Dongle 固件 | [USB 固件烧录指南](docs/sop/firmware.md) · [烧录界面预览](docs/assets/viewer-flash.png) |
| 在自己的程序中采集 | [C / C++ SDK](sdk/c/README.md) · [Python SDK](sdk/python/README.md) · [七个示例](examples/python/README.md) · [测试数据](samples/README.md) |
| 接入机器人 | [ROS 2 SDK](ros2/README.md) · [电极对照与单位换算](docs/protocol/electrodes.md) |
| 同时记录左右腕带 | [双腕带连接、身份核对与时间同步](docs/sop/dual-recording.md) |
| 检查采集质量 | [质量报告字段](docs/data-files.md) · [动作对照示例](examples/python/README.md) |
| 自行实现接收端 | [通信协议](docs/protocol/README.md) · [数据和时间定义](docs/protocol/data-model.md) |
| 遇到问题 | [故障排查](docs/sop/troubleshooting.md) · [兼容范围](docs/compatibility.md) · [更新记录](CHANGELOG.md) |

## 用 V1.68 Viewer 采集

中文为默认语言。英文界面可在安装依赖后双击 [EMGIMUViewer_EN.cmd](tools/viewer/EMGIMUViewer_EN.cmd)，或在启动命令后加 `--lang en`。

在 Windows 上安装 Python 3.12，在仓库根目录打开 PowerShell。首次使用或从仅含采集功能的版本升级时，先运行第一条命令安装依赖，以后只需第二条。

```powershell
py -3.12 tools/viewer/EMGIMUViewer.py --install-deps
py -3.12 tools/viewer/EMGIMUViewer.py
```

将手环用 Type-C 数据线直接接入电脑并开机。保持默认的「USB 有线」，点击「扫描」，选择目标腕带后点击「连接」。查看[操作步骤](docs/quick-start.md)和[录制文件说明](docs/sop/recording.md)。

![V1.68 Viewer 肌电波形页，使用合成数据展示 16 通道](docs/assets/viewer.png)

上图使用合成数据演示界面。无设备启动时会等待连接。[查看九轴 IMU 页面](docs/assets/viewer-imu.png)

使用两只腕带时，先断开单手连接，再点「双手模式」。选择双 USB 有线或双普通 Wi-Fi UDP，扫描后选择两只不同的腕带，点击「连接两只」。[双手界面预览（合成数据）](docs/assets/viewer-dual.png) · [双手录制步骤](docs/sop/dual-recording.md)

## 用 Viewer 烧录固件

停止录制并断开采集，保持 USB 插线，点击顶部「固件烧录」。选择单独获取的 V1.68 `.sofw` 固件包，核对设备与目标版本后，按[烧录指南](docs/sop/firmware.md)操作。日常采集可以跳过此步骤。

## 用 Python SDK 离线回放

在仓库根目录使用 Python 3.10 或更新版本。建议在虚拟环境中运行。

```powershell
python -m pip install ./sdk/python
python examples/python/01_replay.py
python examples/python/07_motion.py --demo
```

看到 `EMG 16 / IMU 10 samples OK` 表示样例通过。[Python](sdk/python/README.md)、[ROS 2](ros2/README.md) 和 Viewer 默认有线直连，也支持 BLE、Wi-Fi UDP、BLE Dongle 和 ESP-NOW Dongle。当前为开发预览，实机兼容范围待验证。

动作示例使用合成数据生成下图。连接腕带时可按提示完成四个动作，查看自己的对照结果。

![合成动作对照，轻握阶段的肌电 RMS 和转腕阶段的角速度 RMS 分别升高](docs/assets/motion.svg)
