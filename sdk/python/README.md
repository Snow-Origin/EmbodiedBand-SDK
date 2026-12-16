# EmbodiedBand Python SDK

**简体中文** · [English](README_EN.md)

[快速开始](../../docs/quick-start.md) · [示例程序](../../examples/python/README.md) · [USB 协议](../../docs/protocol/usb.md) · [电极对照与单位换算](../../docs/protocol/electrodes.md) · [ROS 2 SDK](../../ros2/README.md)

在仓库根目录运行 `python -m pip install ./sdk/python`。使用 Python 3.10+ 和 pySerial 3.5。SDK 无需图形界面。

![Band.replay 和 Band.connect 共用 band.stream 迭代接口，可按数据类型将采样块写入两份 CSV](../../docs/assets/sdk.svg)

## 无设备回放

```python
from embodiedband import Band

with Band.replay("samples/session-01.hex") as band:
    for block in band.stream():
        print(block.kind, block.seq, block.device_time_us[0], block.values[0])
```

## 使用 USB

### 查询已开机的腕带

```python
from embodiedband import discover

for info in discover():
    print(info.port, info.hand, info.firmware, info.battery_mv, info.battery_percent)
```

`ports()` 仅读取系统串口列表。`discover()` 主动查询 USB 标识为 `303A:1001` 的候选端口，要求收到同源诊断与 69 字节状态回包。若连接了其他同标识设备，请显式使用 `discover(["COM5"])`。查询可能启动短时数据传输，不切换模式、不修改身份。占用或无响应的端口会产生警告。

### 录制单台设备

先执行 `python examples/python/02_stream.py` 列出系统串口。对比插拔前后的列表，关闭占用端口的程序，再把下方示例的 COM5 换成目标端口。

```python
from embodiedband import Band, Recorder

with Band.connect(transport="usb", port="COM5") as band:
    with Recorder("recordings/first-run") as rec:
        for block in band.stream(sensors=("emg", "imu"), seconds=10):
            rec.write(block)
    print(rec.counts, rec.gaps, band.rejected)
```

| 接口 | 行为 |
| --- | --- |
| `discover(candidates=None)` | 返回已核验的 DeviceInfo 列表，含 port、device_id、hand、firmware、battery_mv、battery_percent、vbus、emg_ready 和 imu_ready。缺少电量百分比时返回 None |
| `info.sn / hand_id / hand_code / hand_code_stored` | 数字 SN 保留前导零。旧回包只有 ID 时 hand_code 为 None。存储标志说明完整码是否由设备持久保存 |
| `band.query_info()` | 已打开串口且尚未开始采集时查询。查询期间的样本不进入录制 |
| `band.health()` | 获取当前或最近一次采集的[质量报告](../../docs/data-files.md)，分路记录样本率、停更、异常、肌电 RMS 等 |
| `record_pair(left, right, directory, seconds=10)` | 两个已发现的 DeviceInfo，按[双腕带指南](../../docs/sop/dual-recording.md)录制。目录须为新目录 |
| `ports()` | 列出串口名称，不发送探测帧。结果可能包含其他设备 |
| `Band.connect(port=..., expected_id=...)` | 进入上下文时探测并认领。可选 expected_id 为上次连接的 `band.device_id`，用于重连核对 |
| `Band.replay(path)` | 读取十六进制样本，按文件顺序一次性输出。每次回放创建新会话 |
| `band.stream(sensors=..., seconds=..., stop=..., sync=False)` | 迭代采样块。实时模式可设置秒数或线程 Event。筛选信号在主机侧完成。开启 sync 后，block.host_time_us 在有效同步时提供对齐时间元组，否则为空 |
| `block.kind / seq / values` | emg 或 imu、块首序号、每点一行的整数元组。EMG 为 16 列，IMU 为 9 列 |
| `block.device_time_us / gap_before` | 各采样点的设备时间与块首序号不连续标志 |
| `block.status / mag_time_us / time_flags` | EMG 状态文本或 IMU 磁场时间与标志，未使用的字段为空元组 |
| `block.q15 / heading_unc_deg / mag_gain8` | 逐点四元数 w、x、y、z 与两个辅助字段。使用 `pose=True` 追加到 IMU CSV |
| `Recorder(directory, sync=False, pose=False)` | 用 `write(block)` 保存数据。开启 sync 时追加主机时间与 RTT 列。退出上下文后关闭文件。目标 CSV 已存在时拒绝覆盖 |

实时采集持续消费迭代器才能定时续租。把耗时计算移出读循环。约 3 秒未找到腕带或收不到所选流的有效数据会抛出 `TimeoutError`。串口失败捕获 `OSError`。重新接入时创建新会话。`band.rejected` 统计被拒绝的候选帧，`rec.gaps` 统计序号不连续事件，均非精确丢包数。

从根目录运行 `python -m unittest discover -s sdk/python/tests -v`。测试使用合成数据和模拟串口，不向真实设备发送命令。
