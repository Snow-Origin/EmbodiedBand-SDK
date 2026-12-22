# EMG / IMU Viewer · V1.68

[English](README.md) · **简体中文**

[全部文档](../../docs/README_ZH.md) · [快速开始](../../docs/quick-start.md) · [连接方式](../../docs/sop/connection.md) · [录制和导出](../../docs/sop/recording.md)

XJ002 V1.68 的 Qt Quick 上位机提供「单手模式」「双手模式」和「固件烧录」三个入口。采集默认选择「USB 有线」。公开版不包含产测工站、擦除序列号或写入左右手标识的功能。

普通 Wi-Fi 实时 200 Hz 下，停止录制后可在「设置 IMU 档位」切换每包 20 点或 5 点，仅当前连接有效。时间同步栏区分 PTP 和 PTP 守时。Wi-Fi IMU CSV 增加逐点同步列。Viewer 对 EMG 进行分段补传，IMU 自动补传见 Python SDK。

> SDK 源码的 MIT 许可证不涵盖 Viewer 源码和启动脚本。请查阅[第三方组件声明](../../docs/Viewer-Third-Party-Notices.txt)。有关 Viewer 的使用及再分发授权，请联系[雪梦未来](https://snoworigin.tech/zh)。

## 运行

首次启动显示中文。在顶栏「设置」旁选择 **中文** 或 **English**，界面立即切换，下次启动会沿用当前 Windows 用户的选择。命令行参数 `--lang en` 或 `--lang zh` 仅覆盖本次启动的语言。原始日志、设备回报、部分诊断和系统对话框可能保留原文或使用系统语言。

在装有 Python 3.12 的 Windows 电脑上打开仓库根目录，执行以下命令。

```powershell
py -3.12 tools/viewer/EMGIMUViewer.py --install-deps
py -3.12 tools/viewer/EMGIMUViewer.py --selftest
py -3.12 tools/viewer/EMGIMUViewer.py
```

- 首次安装需要联网，程序会在脚本旁创建 `.emgimuviewer-venv`，安装 PySide6、NumPy、Bleak、pySerial 和 esptool 4.13.0。旧版用户请重新执行第一条命令补齐烧录依赖。
- 自检加载 QML、连接方式、配网、USB 模式工具和固件烧录页，不连接或写入设备。
- 后续可直接双击 [EMGIMUViewer.cmd](EMGIMUViewer.cmd)。单独复制 [EMGIMUViewer.py](EMGIMUViewer.py) 到其他目录使用时，请重新安装依赖。Viewer 无需安装本仓库 Python SDK。

## 采集和分析

![单手模式的肌电矩阵，左侧为当前设备与采集状态，顶部为录制控件](../../docs/assets/viewer-single.png)

1. 用数据线将腕带接到电脑并开机，在「USB 有线」下点击「扫描」，选中目标腕带后连接。其他入口有 USB 蓝牙网关、BLE 直连、Wi-Fi UDP 和 Wi-Fi 私有协议。
2. 在「肌电波形」和「IMU · 九轴」之间切换。可选 3、5 或 10 秒窗口，按需调整纵轴。点击肌电图卡可查看该通道的频谱。还可查看 16 通道频谱、测量信噪比或观察 3D 姿态。
3. 在「设置」中确认目录，点击「开始录制」并在完成后停止。普通实时录制的肌电值以 µV 表示，IMU 保留原始值。[文件说明](../../docs/data-files.md)
4. 在运行 SDK 示例前先断开 Viewer，避免占用同一串口。切换配网或开机模式可能改变设备下次启动时使用的链路，普通有线采集无需修改这些设置。

### 比较肌电通道

![对齐视图将各通道沿同一时间轴上下排列](../../docs/assets/viewer-aligned.png)

在单手肌电页右上角切换「矩阵视图」和「对齐视图」。矩阵便于逐路检查信号，对齐视图用同一时间轴显示各通道的变化。比较幅值时，请选择相同的固定量程。

在「设置」中打开「显示时间窗 RMS」，查看当前可见时段的均方根值。「冻结画面」只暂停时域波形显示，接收和录制继续。点击「恢复显示」回到最新数据。

BLE 直连会单独统计订阅启动阶段的数据。启动样本不写入正式录制。停止录制后，等文件写入完成，再查看同名前缀的 [`*.quality.json`](../../docs/data-files.md)。

## 双手模式

断开单手连接，点击「双手模式」。两只腕带均用 USB 直连（默认），或均用普通 Wi-Fi UDP 接入同一局域网。点击「扫描」，选择两只不同的腕带后点击「连接两只」。

「肌电显示」控制预览范围，「录制范围」决定写入哪些设备。两侧独立显示接收速率、收点和缺点，链路提供包数时同时显示收包数。样本缺失率按缺失样本数除以收到和缺失的样本总数计算。迟到的 Wi-Fi 补传可能补齐 CSV 中的数据，已绘制的波形不会回滚。[核对左右手、录制文件和异常情况](../../docs/sop/dual-recording.md)

## 固件烧录

停止录制并断开单手和双手采集。在「固件烧录」页顶部选择适配的 V1.68 格式 2 `.sofw` 包。下方「腕带 OTA 无线升级」支持 BLE 直连和普通 Wi-Fi。USB 区域的腕带和 Dongle 按钮会立即启动有线烧录。操作前请阅读[固件升级指南](../../docs/sop/firmware.md)。
