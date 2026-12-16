# Python 示例

**简体中文** · [English](README_EN.md)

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
| `python examples/python/03_record.py --replay --pose` | 保留原始 Q15 四元数和两个辅助字段 |
| `python examples/python/05_devices.py` | 默认遮盖 SN 和地址，使用 `--full-id` 查看完整值。主动查询腕带身份、手别、版本、电压和固件电量。可指定 `--port COM5` |
| `python examples/python/06_dual.py --seconds 30` | [左右双腕带同时采集](../../docs/sop/dual-recording.md)，每侧单独输出 CSV，共用会话报告 |
| `python examples/python/07_motion.py --demo` | 用合成数据输出动作对照图和 JSON 指标 |
| `python examples/python/07_motion.py --port COM5` | 按提示完成四个动作，保存原始数据和对照结果 |

按 Ctrl+C 结束持续运行的示例。重连示例仅演示会话恢复，端口号改变时需手动核对并重新指定。

## 如何看动作对照图

示例 07 默认使用中文，在 `--demo` 或 `--port COM5` 后加 `--lang en` 可切换到英文提示和图表。

![合成演示，静止、轻握、放松和转腕四个阶段的 RMS](../../docs/assets/motion.svg)

示例 07 依次提示静止、轻握、放松、缓慢转腕。实机默认每阶段 3 秒，可用 `--phase-seconds 5` 调整。打开终端输出目录中的 `motion.svg` 看图，`motion.json` 保留各阶段样本数和指标。实机还保存两份原始 CSV。

肌电按每通道去均值后计算 RMS，再对 16 路 RMS 求平方平均并开方。角速度取三轴向量模长的 RMS。两图独立缩放，均为设备码值。只在同一设置、同一信号内比较。阶段按主机收到采样块时的提示时间划分，未校正动作反应或传输延迟，不能当作自动手势识别结果。


## 无线示例

先用 05 扫描，确认地址后再连接。02、03、04、07 接受同一组连接参数。06 双腕带可选双 USB（默认）或双普通 Wi-Fi。示例地址需替换。

```bash
python examples/python/05_devices.py --transport wifi --full-id
python examples/python/06_dual.py --transport wifi --seconds 30
python examples/python/02_stream.py --transport wifi --address 020000000001
python examples/python/03_record.py --transport ble --address 020000000002 --seconds 10
python examples/python/05_devices.py --transport ble_dongle --port COM6 --full-id
python examples/python/02_stream.py --transport ble_dongle --port COM6 --address 020000000002
python examples/python/02_stream.py --transport esp_now --port COM7 --address 020000000001
```
