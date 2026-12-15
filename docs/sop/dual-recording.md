# 左右腕带同时录制

**简体中文** · [English](dual-recording_EN.md)

[Python SDK](../../sdk/python/README.md) · [设备佩戴](wearing.md) · [数据文件](../data-files.md)

![两台腕带分别核对设备身份、独立采集和同步，左右按目录保存](../assets/dual-recording.svg)

## 连接两台腕带

两台 V1.68 腕带分别用 USB 数据线直连同一台电脑，确认两台均进入有线模式。先退出占用串口的 Viewer，再在仓库根目录执行以下命令。双设备功能由 Python 示例提供，Viewer 继续用于单设备采集。

```powershell
python -m pip install ./sdk/python
python examples/python/05_devices.py
python examples/python/06_dual.py --seconds 30
```

自动扫描会向 USB 标识为 `303A:1001` 的候选串口发送查询。若接有其他使用同一 USB 芯片的设备，请指定两个已确认的腕带端口，例如 `python examples/python/06_dual.py --port COM5 --port COM8 --seconds 30`。此处的端口顺序不决定手别。

- 扫描结果需恰好有一台 `left` 和一台 `right`。设备身份重复、未分配、无效或手别冲突会停止启动。请核对实物标记并联系产品支持，示例不写入身份。
- 重新打开时校验设备地址并复查手别。拔插后端口变化，请重新扫描并另起一次录制。
- 两个采集线程独立读数。录制中一侧断线时，另一侧继续到指定时长。按 Ctrl+C 可提前结束。已写数据保留。

## 检查录制和同步

默认写到 `recordings/pair-*/`，`left/` 和 `right/` 各自按收到的信号生成 `emg.csv` 和 `imu.csv`。根目录的 `session.json` 含设备标识，分享前请脱敏。

| 字段 | 使用方法 |
| --- | --- |
| `complete` | 检查采集是否中断、缺流、出现拒收或序号和时间异常。不能用它判断电极接触或同步精度 |
| `aligned_samples` / `samples` | 每个流的同步覆盖情况。初次同步前和同步失效时保留原始行 |
| `host_time_us` | 每个采样点的主机时间估计，单位 µs。空值表示没有有效同步，应跳过该行的跨设备对齐 |
| `sync_rtt_us` | 最近一次有效交换的往返时延，不能据此给出同步精度 |
| `synchronized` / `overlap_us` | 四个流已对齐样本的首末时间范围是否交叠，以及交叠跨度。区间内仍可能存在缺口 |

配对时先剔除空时间和异常段，再按 `host_time_us` 及应用允许的最大时间差关联。两台腕带各有独立时钟，不直接比较设备时间或行号。同步结果超过 3 秒未更新即失效。短录制可能来不及建立同步，请查看各路覆盖情况。硬件同步误差、长期漂移和 USB 延迟仍需用共同事件实测。
