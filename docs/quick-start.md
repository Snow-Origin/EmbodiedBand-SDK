# 第一次用 USB 采集

[English](quick-start_EN.md) · **简体中文**

[首页](../README_ZH.md) · [全部文档](README_ZH.md) · [按键灯显速查](sop/buttons-leds.md) · [遇到问题](sop/troubleshooting.md)

准备 XJ002 V1.68、支持数据传输的 Type-C 线和装有 Python 3.12 的 Windows 电脑。默认流程不需要接收器、蓝牙配对或 Wi-Fi 配网。

以下步骤使用「单手模式」。同时连接两只腕带时，请参阅[双手录制指南](sop/dual-recording.md)。

## 1. 安装并试运行

[下载 SDK 完整包](https://github.com/Snow-Origin/EmbodiedBand-SDK/releases) 并解压，在能看到 `sdk`、`examples` 和 `tools` 的目录打开 PowerShell。以下命令使用单独的环境，无需修改系统脚本执行策略。

```powershell
py -3.12 tools/viewer/EMGIMUViewer.py --install-deps
py -3.12 tools/viewer/EMGIMUViewer.py --selftest
py -3.12 tools/viewer/EMGIMUViewer.py
```

前两条用于首次安装和界面自检。安装依赖需要联网，无需提前安装 SDK。以后可直接双击 [EMGIMUViewer.cmd](../tools/viewer/EMGIMUViewer.cmd)。在顶栏选择 **中文** 或 **English** 即时切换，下次启动会记住选择。没有手环时，查看[界面预览](../tools/viewer/README_ZH.md#采集界面预览)或运行 [SDK 离线样例](../README_ZH.md#无设备回放)。

如需更新腕带或 Dongle，请先阅读[USB 固件烧录指南](sop/firmware.md)。日常采集无需烧录。

## 2. 插线并开机

![腕带通过 Type-C 数据线直连电脑，长按约 1 秒松手开机，黄灯快闪表示有线等待连接](assets/usb-start.svg)

1. 按[佩戴指南](sop/wearing.md)核对左右手和电极方向。
2. 将腕带直接接入电脑。关机插线可能只进入充电待机，长按约 1 秒后松手开机。
3. 等待有线连接时黄灯快闪，支持新灯效的固件为黄色呼吸。若看到蓝灯或白灯，参照[模式切换](sop/connection.md)。已经连接时请先关闭占用端口的其他程序。

## 3. 看到两路数据

![Viewer 控件示意，选择 USB 有线，扫描并连接腕带，观察两路计数，再开始录制](assets/viewer-guide.svg)

*图中合并展示了两个波形页的位置。实际界面可分别查看[肌电波形](assets/viewer.png)和[九轴 IMU](assets/viewer-imu.png)。*

在左侧「设备」中保持「USB 有线」，点击「扫描」。核对设备列表里的腕带，选中后点击「连接」。如使用的是 USB 接收器，请先按[连接方式](sop/connection.md)选择对应入口。

观察左侧「采集状态」中 EMG 和 IMU 样本计数是否都增长。先静止，再轻握、放松，查看「肌电波形 · 16 通道」。切换到「IMU · 九轴」并转动手腕，观察三轴加速度、角速度和磁场的变化。

## 4. 保存第一份数据

![先检查两路数据，开始录制约 10 秒后停止，等写入完成再从设置打开目录](assets/recording.svg)

点击「开始录制」，约 10 秒后点击「停止录制」。等待写入完成，从右上角「设置」打开录制目录，检查同一时间戳对应的 `emg_*.csv` 和 `emg_*.imu.csv`，再点击「断开」。[录制与检查](sop/recording.md)
