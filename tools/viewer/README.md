# XJ002 USB Viewer

[快速开始](../../docs/quick-start.md) · [录制指南](../../docs/sop/recording.md)

在仓库根目录运行 `python tools/viewer/viewer.py`。使用与 SDK 相同的 Python 环境并安装 Tkinter。无需额外下载可执行文件。

- **离线样例** 显示合成帧的静态曲线。`python tools/viewer/viewer.py --check` 可在无显示器环境检查回放。
- **刷新端口 → 连接** 选择直连腕带的 USB 串口，查看青色 CH1–CH16 和橙色 AX–MZ。每行独立缩放，右侧为最新整数码值。横轴按样本顺序排列，两组信号不共用时间刻度。
- **开始录制 → 停止录制** 记录接收线程读到的完整样本。界面只显示最近一段，刷新频率不等于采样率。请等到保存完成再断开。
- **断开** 释放端口。断线后重新选择端口并连接，上一段记录单独保留。

本工具只做单腕 USB 预览和 CSV 录制。程序不会执行固件更新或写入设备身份。

![合成波形预览](../../docs/assets/viewer.png)
