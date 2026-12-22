<p align="left">
  <img src="docs/assets/snow-origin-on-black.svg" width="75%" alt="雪梦未来 · Snow Origin">
</p>

# Snow Origin EmbodiedBand SDK

[English](README.md) · **简体中文** · [全部文档](docs/README_ZH.md) · [兼容范围](docs/compatibility.md)

用 EmbodiedBand 采集单手或双手的肌电与运动数据。搭配 Ego 扩展，还可以把第一视角视频中的动作与手环信号按时间关联。

**[下载源码](https://github.com/Snow-Origin/EmbodiedBand-SDK/archive/refs/heads/ZK.zip)** · [功能概览](#功能概览) · [首次录制](#viewer-录制) · [双手与相机](#具身数据采集) · [Python 接入](#python-接入) · [开发文档](#快速导航)

## EmgForce–4D · 多模态力感知

观察手部动作时，可以对照左下方的腕部肌电波形和右侧的指尖受力变化。

| 抓取与搬运 | 旋拧与按压 | 转动与倾倒 |
| :---: | :---: | :---: |
| <picture><img src="docs/assets/emgforce-grasp.gif" width="280" alt="抓起并移动水瓶时的腕部肌电和指尖受力"></picture> | <picture><img src="docs/assets/emgforce-twist.gif" width="280" alt="旋拧瓶盖时的腕部肌电和指尖受力"></picture> | <picture><img src="docs/assets/emgforce-pour.gif" width="280" alt="倾斜杯子时的腕部肌电和指尖受力"></picture> |

> 指尖力来自[雪梦未来官网原片](https://snoworigin.tech/zh)。SDK 提供手环采集的肌电与运动数据，不推算指尖力。

## 功能概览

| 功能 | 如何使用 |
| --- | --- |
| **SDK** | 用 [Python](#python-接入) 读取和录制信号，在 C / C++ 应用中调用 [C99 接收库](sdk/c/README_ZH.md)，或用 [ROS 2 Jazzy](ros2/README_ZH.md) 订阅话题并录包。 |
| **协议** | 开发接收端时，按[通信协议](docs/protocol/README_ZH.md)解析数据帧和控制命令，再用[序号与时间戳](docs/protocol/data-model.md#简体中文)检查数据连续性。 |
| **上位机** | 用 [Windows Viewer](#viewer-录制) 比较肌电波形、录制 CSV、检查采集质量。兼容手环可通过 BLE 直连或普通 Wi-Fi 进行 [OTA 无线升级](docs/sop/firmware.md#腕带-ota-无线升级)。 |
| **Skills** | 内置的 [SDK Skill](.agents/skills/embodiedband-sdk/SKILL.md) 指导 AI 助手检查环境、安装所需组件并验证结果。[查看指令示例](#使用-ai-助手安装) |
| **连接** | 默认用 USB 有线直连，也可通过 BLE 或 Wi-Fi 无线采集。固件支持时，可通过 Wi-Fi [每分钟上传一次](#wi-fi-实时传输与间歇上传)。 |

本页命令适用于顶部的源码包。若下载的是[已发布版本](https://github.com/Snow-Origin/EmbodiedBand-SDK/releases)，请按压缩包内的说明安装。[下载与校验](docs/release.md)

## 佩戴与连接

![手环贴合前臂，手腕可以自由转动](docs/assets/wearing.png)

按实物上的左右手标记佩戴，让电极贴合皮肤。轻轻转腕，确认表带不会滑动，数据线不会拉扯手环。[佩戴与信号检查](docs/sop/wearing.md) · [手环手册（PDF）](docs/EmbodiedBand-Guide-ZH.pdf)

- **单手环**默认用 USB 数据线直连电脑。无线采集可用电脑蓝牙直连（BLE）、同一局域网内的 Wi-Fi UDP，或配套的 BLE、ESP-NOW 接收器。[比较五种连接方式](docs/sop/connection.md)
- **双手环**须使用同一种连接方式。用两根 USB 数据线直连，或让两只手环都使用普通 Wi-Fi UDP。[双手录制指南](docs/sop/dual-recording.md)

### Wi-Fi 实时传输与间歇上传

要在 Viewer 中边做动作边看波形，请选择实时传输。若手环固件支持[分钟上传扩展](docs/protocol/wifi.md#4--psram-分钟上传扩展)，可开启「间歇上传」。手环会先将数据缓存在内存中，每分钟向电脑发送一批。关机前请确认数据已保存，断电会丢失尚未传出的数据。

## Viewer 录制

单手采集时，用矩阵视图逐路检查肌电，切到[对齐视图](tools/viewer/README_ZH.md#比较肌电通道)比较各通道的变化时间。双手采集时，可以分屏观察左右手，独立选择录制范围。

![Viewer 单手模式。左侧选择连接方式，右侧显示肌电矩阵，右上角可冻结画面或开始录制](docs/assets/viewer-single.png)

准备一根 USB-C 数据线和一台装有 Python 3.12 的 Windows 电脑。完整解压后，在包含 `tools` 的目录打开 PowerShell。首次安装依赖需要联网。

```powershell
py -3.12 tools/viewer/EMGIMUViewer.py --install-deps
py -3.12 tools/viewer/EMGIMUViewer.py --selftest
py -3.12 tools/viewer/EMGIMUViewer.py
```

1. **连接手环。** 接上数据线并开机。在「单手模式」选择「USB 有线」，点击「扫描」，选中手环后点击「连接」。
2. **检查信号。** 轻握再放松，观察肌电波形和当前时间窗的 RMS（均方根值）。切换到「IMU · 九轴」，缓慢转腕，确认运动数据随之变化。
3. **录制 10 秒。** 点击「开始录制」，约 10 秒后点击「停止录制」。需要仔细看波形时可用「冻结画面」，采集和写盘仍会继续。
4. **核对文件。** 等待写入完成，从「设置」打开录制目录。按同一前缀找到肌电和 IMU 文件，再查看 [`*.quality.json` 质量报告](docs/data-files.md#v168-viewer-实时录制)。两只手环同时录制时，另查 `pair.quality.json` 中的有效重叠区间。

下次可直接双击 [EMGIMUViewer.cmd](tools/viewer/EMGIMUViewer.cmd)。切换到其他采集程序前，先在 Viewer 中断开连接。

[图解首次录制](docs/quick-start.md) · [双手模式](docs/sop/dual-recording.md#viewer-双手录制) · [找不到串口或连接超时](docs/sop/troubleshooting.md)

## 具身数据采集

拧开瓶盖时，一只手扶住瓶身，另一只手旋转瓶盖。录制双手信号，可以比较两只手的分工。用 Ego 版同时录制一只手环和一台第一视角相机，可以观察手指接触瓶盖时的肌电变化。

![Python 双手录制流程。先核对左右手标记，再分别保存两路数据，并按有效的主机时间对齐](docs/assets/dual-recording.svg)

**手环版 0.4.17** · [单手环采集](examples/python/README_ZH.md#单腕带采集)或[双手环采集](examples/python/README_ZH.md#双腕带采集)。Python 双手录制把数据分别写入 `left/` 和 `right/`，用 `session.json` [检查时间覆盖与完整性](docs/sop/dual-recording.md#检查录制和同步)。 <!-- band -->

**手环 + Ego 版 0.4.17** · 包含手环版功能，另支持 [Python 联合录制](ego/README_ZH.md)。手环通过 USB 直连，相机默认使用 [UVC](ego/README_ZH.md#方式一--uvc-实机录制默认)，也可选 [Orbbec 原生 SDK](ego/README_ZH.md#方式二--orbbec-ego-原生录制)。通过 [`alignment.csv`](ego/README_ZH.md#按时间取样) 查找每帧对应的肌电和运动样本。 <!-- ego -->

比较左右手信号时，按 `host_time_us` 对齐，跳过该字段为空的样本。两份 CSV 的行号不能用来判断是否同时采样。实际同步精度需用目标设备验证。

## Python 接入

在源码根目录打开终端，使用 Python 3.10 或更高版本。建议在虚拟环境中安装 SDK。如果 Viewer 正占用串口，请先断开连接。安装完成后，在接入已开机的手环前后各运行一次第二条命令，对比串口列表。

```shell
python -m pip install ./sdk/python
python examples/python/02_stream.py
```

将下方的 `COM5` 换成手环的实际端口。以下代码读取 10 秒数据，结束后打印两路样本数和完整性检查结果。

```python
from embodiedband import Band

with Band.connect(port="COM5") as band:
    counts = {"emg": 0, "imu": 0}
    for block in band.stream(seconds=10):
        counts[block.kind] += len(block.values)
    print(counts)
    print("Complete", band.health()["complete"])
```

要保存数据，运行[录制脚本](examples/python/03_record.py)。同样需要替换端口号。

```shell
python examples/python/03_record.py --port COM5 --seconds 10
```

## 数据文件

上面的 Python 录制脚本会在 `recordings/` 下新建目录。正常收到两路数据时，目录中有以下三个文件。

| 文件 | 内容 |
| --- | --- |
| `emg.csv` | 各通道肌电原始码值、序号和设备时间 |
| `imu.csv` | 加速度、角速度、磁场和时间信息 |
| `quality.json` | 采集完整性、样本数、采样率估计和数据缺口 |

先查看 `quality.json` 中的 `complete`。若为 `false`，请查看各路的 `gaps`、`interruptions`、`time_errors` 和整次采集的 `rejected`。[检查采集质量](docs/data-files.md#如何检查采集质量)

> **比较肌电幅值前请核对单位。** Viewer 普通录制使用 µV，Python SDK 保存原始整数码值。[电极对照与单位换算](docs/protocol/electrodes.md#简体中文)

## 快速导航

[Python API](sdk/python/README_ZH.md#接口速查) · [Python 示例](examples/python/README_ZH.md) · [C / C++ 接入](sdk/c/README_ZH.md#3--接入工程) · [ROS 2 构建](ros2/README_ZH.md#1--构建) · [Viewer 指南](tools/viewer/README_ZH.md)

<details>
<summary>通信协议、设备操作与固件更新</summary>

- [协议总览](docs/protocol/README_ZH.md) · [USB](docs/protocol/usb.md#简体中文) · [BLE](docs/protocol/ble.md#简体中文) · [Wi-Fi](docs/protocol/wifi.md#简体中文) · [接收器](docs/protocol/gateway.md#简体中文) · [控制命令](docs/protocol/controls.md#简体中文)
- [按键与灯效](docs/sop/buttons-leds.md) · [切换模式](docs/sop/buttons-leds.md#按键与模式切换) · [充电](docs/sop/charging.md)
- [OTA 无线升级](docs/sop/firmware.md#腕带-ota-无线升级) · [USB 烧录](docs/sop/firmware.md#usb-烧录准备) · [每分钟上传（需固件支持）](docs/protocol/wifi.md#4--psram-分钟上传扩展)

</details>

### 使用 AI 助手安装

用 AI 编程助手打开源码根目录。[AGENTS.md](AGENTS.md) 会引导助手读取项目内置的 Skill，无需全局安装。以 Python 为例，可以直接发送下面这段指令。

> 读取 `.agents/skills/embodiedband-sdk/SKILL.md`，在当前项目的虚拟环境中安装 Python SDK，运行安装自检，报告 SDK 版本和检查结果。指出哪个示例可以录制 10 秒数据。不要连接设备或修改设备设置。

也可以指定 Viewer、C / C++ 或 ROS 2。[SDK Skill](.agents/skills/embodiedband-sdk/SKILL.md) 为每个组件提供了相应的安装步骤和自检通过条件。

## 技术支持

遇到问题时请先[按现象排查](docs/sop/troubleshooting.md)。若仍未解决，请[提交 Issue](https://github.com/Snow-Origin/EmbodiedBand-SDK/issues/new)，附上系统、SDK 与固件版本、连接方式和复现步骤。请隐去设备标识、配网信息及个人采集数据。

## 许可证

Snow Origin 的 SDK 源码和示例采用 [MIT 许可证](LICENSE)，包括 Python、C / C++、ROS 2 和 Ego 扩展。可商用、修改、再分发，也可集成到闭源产品中。复制或分发全部或实质性部分时，请保留版权声明和许可声明。

Viewer 源码和启动脚本、固件、商标、品牌图像和视频不在上述 MIT 授权范围内。第三方组件遵循各自的许可证。详见[授权范围](docs/release.md#固件支持与使用范围)和[第三方声明](docs/Viewer-Third-Party-Notices.txt)。其他授权与合作请联系[雪梦未来](https://snoworigin.tech/zh)。

[兼容范围](docs/compatibility.md) · [更新记录](CHANGELOG.md) · [↑ 返回顶部](#snow-origin-embodiedband-sdk)
