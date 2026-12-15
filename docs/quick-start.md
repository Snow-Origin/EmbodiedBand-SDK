# 第一次用 USB 采集

[首页](../README.md) · [按键灯显速查](sop/buttons-leds.md) · [遇到问题](sop/troubleshooting.md)

准备 XJ002 V1.68、支持数据传输的 Type-C 线和装有 Python 3.10+ 的电脑。默认流程不需要接收器、蓝牙配对或 Wi-Fi 配网。

## 1. 安装并试运行

下载并解压本仓库，在能看到 `sdk`、`examples` 和 `tools` 的目录打开 PowerShell。以下命令使用单独的环境，无需修改系统脚本执行策略。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install ./sdk/python
.\.venv\Scripts\python.exe examples/python/01_replay.py
.\.venv\Scripts\python.exe tools/viewer/viewer.py
```

看到 `EMG 16 / IMU 10 samples OK`，说明当前环境可以读取示例。点击「离线样例」查看合成数据。后文示例中的 `python` 应使用同一环境的解释器。

## 2. 插线并开机

1. 按[佩戴指南](sop/wearing.md)核对左右手和电极方向。
2. 将腕带直接接入电脑。关机插线可能只进入充电待机，长按约 1 秒后松手开机。
3. 有线模式等待连接时黄灯快闪。若看到蓝灯或白灯快闪，参照[模式切换](sop/connection.md)。已经连接时请先关闭占用端口的其他程序。

## 3. 看到两路数据

在 Viewer 点击「USB 端口」，选中腕带对应的 COM 口，再点击「连接」。可用旁边的环形箭头刷新端口，比较插线前后的列表，避免选中其他串口设备。

观察顶部 EMG 和 IMU 样本计数是否都增长。先静止，再轻握、放松，查看左侧肌电波形。转动手腕，观察右侧加速度、角速度和磁场的三轴曲线。点击任意肌电波形可以放大该通道，再次点击返回。

## 4. 保存第一份数据

点击「开始录制」，约 10 秒后点击「停止录制」。等界面显示保存位置，打开该目录的 `emg.csv` 和 `imu.csv` 核对行数、时间范围及缺口，再点击「断开」。[录制与检查](sop/recording.md)
