# Snow Origin EmbodiedBand SDK

**XJ002 具身手环 · V1.68　｜　USB 有线直连　｜　Python 开发预览**

用一根 Type-C 数据线将手环直接连接电脑，查看 16 通道表面肌电（EMG）和九轴运动数据（IMU），或把两路数据保存为 CSV。没有手环也可用合成样例回放。

| 你想做什么 | 从这里开始 |
| --- | --- |
| 第一次使用 | [快速开始](docs/quick-start.md) · [佩戴指南](docs/sop/wearing.md) · [打开 Viewer](tools/viewer/README.md) |
| 看懂手环反馈 | [按键、灯显与振动](docs/sop/buttons-leds.md) · [充电与关机](docs/sop/charging.md) |
| 连接并保存数据 | [连接方式](docs/sop/connection.md) · [录制与导出](docs/sop/recording.md) · [CSV 字段](docs/data-files.md) |
| 在自己的程序中采集 | [Python SDK](sdk/python/README.md) · [四个示例](examples/python/README.md) · [测试数据](samples/README.md) |
| 自行实现接收端 | [通信协议](docs/protocol/README.md) · [数据和时间定义](docs/protocol/data-model.md) |
| 遇到问题 | [故障排查](docs/sop/troubleshooting.md) · [兼容范围](docs/compatibility.md) · [更新记录](CHANGELOG.md) |

## 先试一次离线回放

在仓库根目录使用 Python 3.10 或更新版本。建议在虚拟环境中运行。

```powershell
python -m pip install ./sdk/python
python examples/python/01_replay.py
python tools/viewer/viewer.py
```

看到 `EMG 16 / IMU 10 samples OK` 后，点击 Viewer 的「离线样例」。要看实时数据，请选择手环端口并点击「连接」。

> 当前版本已用合成数据和模拟串口测试，实机兼容性待确认。Viewer 和 SDK 输出整数码值。无线方式仅提供协议参考。

## Viewer 离线预览

左侧可切换 16 路、8 路或单路肌电波形，右侧分别显示加速度、角速度和磁场。实时采集时可暂停显示，录制仍会继续。

![Viewer 合成波形预览，左侧为肌电，右侧为按传感器分组的三轴曲线](docs/assets/viewer.png)
