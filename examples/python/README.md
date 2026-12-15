# Python 示例

完成 [SDK 安装](../../sdk/python/README.md) 后，在仓库根目录运行。COM5 为示例，请替换为腕带端口。

![无设备时可回放或离线导出，连接腕带后可实时读数、录制或测试重连](../../docs/assets/examples.svg)

| 命令 | 结果 |
| --- | --- |
| `python examples/python/01_replay.py` | 校验合成 EMG、IMU 样本与时间 |
| `python examples/python/02_stream.py` | 仅列出系统串口 |
| `python examples/python/02_stream.py --port COM5` | 持续接收，每秒打印样本计数、缺口和最近一行数据 |
| `python examples/python/03_record.py --replay` | 将合成数据导出为两份 CSV |
| `python examples/python/03_record.py --port COM5 --seconds 10` | 实时录制约 10 秒到 recordings 下的新目录 |
| `python examples/python/04_reconnect.py --port COM5` | 断开后每 2 秒重试原端口，已知设备地址变化时终止 |

按 Ctrl+C 结束持续运行的示例。重连示例仅演示会话恢复，端口号改变时需手动核对并重新指定。
