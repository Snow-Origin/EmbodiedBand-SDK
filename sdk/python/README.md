# EmbodiedBand Python SDK

**English** · [简体中文](#简体中文)

[Documentation](../../docs/README.md) · [SDK index](../README.md) · [Examples](../../examples/python/README.md) · [Protocols](../../docs/protocol/README.md) · [Electrodes and units](../../docs/protocol/electrodes.md) · [ROS 2](../../ros2/README.md)

## Installation and self-check

Use Python 3.10+. You can run the SDK without installing the Viewer. Extract the [SDK ZIP](https://github.com/Snow-Origin/EmbodiedBand-SDK/releases) and run these commands in the folder containing `sdk` and `examples`. The SDK installation includes pySerial.

```shell
python -m pip install ./sdk/python
python examples/python/01_replay.py
```

Look for `EMG 16 / IMU 10 samples OK` before trying the Python snippets below. Replay uses synthetic data. Direct USB is the default. [Wireless and receiver options](#five-live-transports) are also available.

![Both file replay and USB capture yield sampling blocks](../../docs/assets/en/sdk.svg)

## Replay without hardware

```python
from embodiedband import Band

with Band.replay("samples/session-01.hex") as band:
    for block in band.stream():
        print(block.kind, block.seq, block.device_time_us[0], block.values[0])
```

## Direct USB

Disconnect the Viewer before opening the port. For scripts, see the [USB examples](../../examples/python/README.md#one-band).

### Find powered bands

```python
from embodiedband import discover

for info in discover():
    print(info.port, info.hand, info.firmware, info.battery_mv, info.battery_percent)
```

`ports()` only lists system ports. `discover()` actively queries candidates with USB ID `303A:1001` and requires a matching diagnostic source and 69-byte status. If other equipment shares this ID, use `discover(["COM5"])` with your known port. Queries may start brief data transmission. They do not change mode or identity. Busy and unresponsive ports generate warnings.

### Record one band

Run `python examples/python/02_stream.py` to list ports. Compare before and after plugging in the band. Close other serial clients and replace COM5 with the correct port.

```python
from embodiedband import Band, Recorder

with Band.connect(transport="usb", port="COM5") as band:
    with Recorder("recordings/first-run") as rec:
        for block in band.stream(sensors=("emg", "imu"), seconds=10):
            rec.write(block)
    print(rec.counts, rec.gaps, band.rejected, band.health())
```

## Five live transports

![Connection paths and transport values](../../docs/assets/en/paths.svg)

Omit transport for USB. Only direct BLE needs `python -m pip install "./sdk/python[ble]"` or `python -m pip install "./sdk/python/dist/embodiedband-0.4.16-py3-none-any.whl[ble]"` from the release.

| transport | port | address |
| --- | --- | --- |
| `usb` | Band serial port | — |
| `ble` | — | Band BLE address |
| `wifi` | — | Band STA address |
| `ble_dongle` | Receiver serial port | Paired band BLE address |
| `esp_now` | Receiver serial port | Band STA address |

Set the band and receiver to the target mode first. Discovery leaves pairing and mode unchanged. Replace sample addresses with the scanned device_id. The BLE address can differ from the factory MAC.

```python
from embodiedband import Band, discover

for device in discover(transport="wifi", timeout=4):
    print(device.device_id)

# USB                 Band.connect(port="COM5")
# BLE                Band.connect(transport="ble", address="02:00:00:00:00:02")
# BLE Dongle         Band.connect(transport="ble_dongle", port="COM6", address="020000000002")
# ESP-NOW Dongle     Band.connect(transport="esp_now", port="COM7", address="020000000001")
with Band.connect(transport="wifi", address="020000000001") as band:
    info = band.query_info()
    print(info.transport, info.hand, info.hand_code)
    for block in band.stream(seconds=10, sync=True):
        print(block.kind, block.seq, len(block.values), block.gap_before)
    print(band.health())
```

- Direct BLE on Windows or Linux filters by service UUID and address. Use live R6F2 and 20-sample IMU with F2/F3. Enable Bluetooth and use BlueZ on Linux. Scan calls are synchronous.
- Live Wi-Fi uses UDP on the same LAN as the provisioned band. Allow inbound 3399, 3333, 3334, 3340 and control replies from port 3335. Run one Wi-Fi receiver per host. Close any Viewer using those ports. Batch downloads are separate.
- Scan receiver ports with `discover(['COM6'], transport='ble_dongle')`. BLE receivers report the paired address. ESP-NOW uses the diagnostic source. Use exclusive port access and consume the iterator continuously. Context exit releases the claim.
- Wi-Fi and ESP-NOW request up to 200 missing EMG samples and wait about 80 ms before reporting a gap. Missing serial number, firmware or hand metadata remains None or unknown. Device time is preserved without a valid clock mapping. See [protocols](../../docs/protocol/README.md)

## Record two bands on one host

Two USB ports are the default. Dual wireless capture uses ordinary Wi-Fi only. The example expects exactly two intended bands in range and verifies hands after connecting. See [dual recording](../../docs/sop/dual-recording_EN.md) to select a pair by address.

```python
from embodiedband import discover, record_pair

bands = discover(transport="wifi")
if len(bands) != 2:
    raise RuntimeError("Select exactly two Wi-Fi bands")
report = record_pair(*bands, "recordings/pair-001", seconds=30)
print(report["complete"], report["synchronized"], report["overlap_us"])
```

Import `open_pair` from `embodiedband` and use `with open_pair(*bands) as devices` for live processing. Each of `devices['left']` and `devices['right']` holds a `(band, info)` tuple. Consume both `band.stream(sync=True)` iterators concurrently in that context. They share one set of UDP ports.

## API reference

| API | Behavior |
| --- | --- |
| `discover(candidates=None, *, transport="usb", timeout=4)` | Returns verified DeviceInfo entries with port, device_id, hand, firmware, battery_mv, battery_percent, vbus, emg_ready and imu_ready. Unavailable charge percentage is None. |
| `info.sn / hand_id / hand_code / hand_code_stored` | Numeric serial with leading zeros. Legacy replies leave hand_code as None. The stored flag reports whether the code was persisted. |
| `band.query_info()` | Query after opening the link and before capture. Samples received during the query are discarded. |
| `band.health()` | Current or last [quality report](../../docs/data-files_EN.md), including per-stream rates, stalls, timing and EMG RMS |
| `record_pair(left, right, directory, seconds=10)` | Two USB or two ordinary Wi-Fi DeviceInfo entries and a new directory. [Dual recording](../../docs/sop/dual-recording_EN.md) |
| `ports()` | Lists names without probing. Other devices may be present. |
| `Band.connect(port=..., transport="usb", address=..., expected_id=...)` | Probes and claims on context entry. Pass a previous `band.device_id` to verify a reconnect. |
| `Band.replay(path)` | Reads a hex file once in file order. Create a fresh session for each replay. |
| `band.stream(sensors=..., seconds=..., stop=..., sync=False)` | Iterates blocks. For live sessions, limit duration or pass a threading Event. Filtering occurs on the host. With sync, `block.host_time_us` contains aligned times or an empty tuple. |
| `block.kind / seq / values` | emg or imu, first sequence and integer rows of 16 or 9 values |
| `block.device_time_us / gap_before` | Per-point device times and a sequence discrepancy at the block start |
| `block.status / mag_time_us / time_flags` | EMG status strings or IMU magnetic times and flags. Unused fields are empty tuples. |
| `block.q15 / heading_unc_deg / mag_gain8` | Per-sample quaternion w, x, y, z and auxiliary fields. Use `pose=True` to append them to IMU CSV |
| `Recorder(directory, sync=False, pose=False)` | Call `write(block)` and exit the context to close files. Existing target files are protected. Sync appends host time and RTT. |

Consume the iterator continuously to renew the session. Move expensive work off the read loop. Expect `TimeoutError` after about three seconds without valid selected data during capture. Handle serial failures with `OSError`. Start fresh after reconnecting. Rejected candidates and sequence gaps are event counts, not exact packet losses.

Run `python -m unittest discover -s sdk/python/tests -v` from the repository root. These tests use simulated ports and synthetic samples.

## Temporary BLE session mode

`await embodiedband.request_ble_mode(address, mode, pair=False)` targets an idle BLE device with optional 0B. Select `usb`, `ble` or `wifi`. Explicit pairing is opt-in. A successful write requires separate verification on the target link. [Requirements](../../docs/protocol/ble.md) · [Example 09](../../examples/python/09_ble_mode.py)

---

## 简体中文

[English](#embodiedband-python-sdk) · **EmbodiedBand Python SDK**

[全部文档](../../docs/README.md#简体中文) · [SDK 总览](../README.md#简体中文) · [示例程序](../../examples/python/README.md#简体中文) · [通信协议](../../docs/protocol/README.md#简体中文) · [电极与单位](../../docs/protocol/electrodes.md#简体中文) · [ROS 2](../../ros2/README.md#简体中文)

### 安装与自检

使用 Python 3.10+，无需安装 Viewer。解压[SDK 完整包](https://github.com/Snow-Origin/EmbodiedBand-SDK/releases)，在包含 `sdk` 和 `examples` 的根目录运行。安装命令会自动获取 pySerial。

```shell
python -m pip install ./sdk/python
python examples/python/01_replay.py
```

看到 `EMG 16 / IMU 10 samples OK` 后即可运行下面的 Python 代码。回放使用合成数据，实时采集默认 USB 直连，也可选用[无线和接收器](#五种实时连接)。

![Band.replay 和 Band.connect 共用 band.stream 迭代接口，可按数据类型将采样块写入两份 CSV](../../docs/assets/sdk.svg)

### 无设备回放

```python
from embodiedband import Band

with Band.replay("samples/session-01.hex") as band:
    for block in band.stream():
        print(block.kind, block.seq, block.device_time_us[0], block.values[0])
```

### USB 直连

打开串口前请先断开 Viewer。要运行现成脚本，请看[USB 示例](../../examples/python/README.md#单腕带采集)。

#### 查询已开机的腕带

```python
from embodiedband import discover

for info in discover():
    print(info.port, info.hand, info.firmware, info.battery_mv, info.battery_percent)
```

`ports()` 仅读取系统串口列表。`discover()` 主动查询 USB 标识为 `303A:1001` 的候选端口，要求收到同源诊断与 69 字节状态回包。若连接了其他同标识设备，请显式使用 `discover(["COM5"])`。查询可能启动短时数据传输，不切换模式、不修改身份。占用或无响应的端口会产生警告。

#### 录制单台设备

先执行 `python examples/python/02_stream.py` 列出系统串口。对比插拔前后的列表，关闭占用端口的程序，再把下方示例的 COM5 换成目标端口。

```python
from embodiedband import Band, Recorder

with Band.connect(transport="usb", port="COM5") as band:
    with Recorder("recordings/first-run") as rec:
        for block in band.stream(sensors=("emg", "imu"), seconds=10):
            rec.write(block)
    print(rec.counts, rec.gaps, band.rejected, band.health())
```

### 五种实时连接

![连接路径和 transport 参数](../../docs/assets/paths.svg)

默认 USB 无需传 transport。只有电脑直连 BLE 需要额外安装 `python -m pip install "./sdk/python[ble]"`。使用发行包也可执行 `python -m pip install "./sdk/python/dist/embodiedband-0.4.16-py3-none-any.whl[ble]"`。

| transport | port | address |
| --- | --- | --- |
| `usb` | 腕带串口 | — |
| `ble` | — | 腕带 BLE 地址 |
| `wifi` | — | 腕带 STA 地址 |
| `ble_dongle` | 接收器串口 | 已配对腕带 BLE 地址 |
| `esp_now` | 接收器串口 | 腕带 STA 地址 |

先让腕带和接收器处于目标模式。扫描不写配对信息、不切换模式。以下地址均为示例，替换为扫描结果中的 device_id。BLE 地址和原厂 MAC 可能不同。

```python
from embodiedband import Band, discover

for device in discover(transport="wifi", timeout=4):
    print(device.device_id)

# USB                 Band.connect(port="COM5")
# BLE                Band.connect(transport="ble", address="02:00:00:00:00:02")
# BLE Dongle         Band.connect(transport="ble_dongle", port="COM6", address="020000000002")
# ESP-NOW Dongle     Band.connect(transport="esp_now", port="COM7", address="020000000001")
with Band.connect(transport="wifi", address="020000000001") as band:
    info = band.query_info()
    print(info.transport, info.hand, info.hand_code)
    for block in band.stream(seconds=10, sync=True):
        print(block.kind, block.seq, len(block.values), block.gap_before)
    print(band.health())
```

- BLE 直连在 Windows 或 Linux 上按服务 UUID 和地址筛选，使用实时 R6F2、20 点 IMU 与 F2/F3。保持蓝牙开启，Linux 需要 BlueZ。扫描采用同步调用。
- Wi-Fi 实时采集使用 UDP。腕带须已配网并与电脑同一局域网。允许入站 3399、3333、3334、3340 和腕带 3335 控制应答。同一主机仅运行一个 Wi-Fi 接收进程，关闭占用端口的 Viewer。此接口不下载历史批次。
- 接收器按串口扫描，例如 `discover(['COM6'], transport='ble_dongle')`。BLE 接收器读取已保存的配对地址，ESP-NOW 接收器按诊断源筛选。两者均需独占串口并持续迭代，关闭时自动释放。
- Wi-Fi 和 ESP-NOW 遇到肌电缺口时请求最近最多 200 点，等待最多约 80 ms 后保留缺口。无线设备不一定返回 SN、固件或手别，缺失字段为 None 或 unknown。未获得有效对时时保留设备时间。详见[协议](../../docs/protocol/README.md#简体中文)

### 同机双腕带录制

双腕带默认双 USB。双无线仅支持普通 Wi-Fi。以下示例要求扫描范围内恰好有两只目标腕带，手别在连接后核对。更多设备请按[双腕带录制指南](../../docs/sop/dual-recording.md)指定两只地址。

```python
from embodiedband import discover, record_pair

bands = discover(transport="wifi")
if len(bands) != 2:
    raise RuntimeError("Select exactly two Wi-Fi bands")
report = record_pair(*bands, "recordings/pair-001", seconds=30)
print(report["complete"], report["synchronized"], report["overlap_us"])
```

自定义实时处理时，先运行 `from embodiedband import open_pair`，再使用 `with open_pair(*bands) as devices`。`devices['left']` 与 `devices['right']` 分别返回 `(band, info)`。两路需并发消费，共用一组监听端口，分别调用 `band.stream(sync=True)`。

### 接口速查

| 接口 | 行为 |
| --- | --- |
| `discover(candidates=None, *, transport="usb", timeout=4)` | 返回已核验的 DeviceInfo 列表，含 port、device_id、hand、firmware、battery_mv、battery_percent、vbus、emg_ready 和 imu_ready。缺少电量百分比时返回 None |
| `info.sn / hand_id / hand_code / hand_code_stored` | 数字 SN 保留前导零。旧回包只有 ID 时 hand_code 为 None。存储标志说明完整码是否由设备持久保存 |
| `band.query_info()` | 建立连接且尚未开始采集时查询。查询期间的样本不进入录制 |
| `band.health()` | 获取当前或最近一次采集的[质量报告](../../docs/data-files.md)，分路记录样本率、停更、异常、肌电 RMS 等 |
| `record_pair(left, right, directory, seconds=10)` | 两只 USB 或两只普通 Wi-Fi 腕带的 DeviceInfo，按[双腕带指南](../../docs/sop/dual-recording.md)录制。目录须为新目录 |
| `ports()` | 列出串口名称，不发送探测帧。结果可能包含其他设备 |
| `Band.connect(port=..., transport="usb", address=..., expected_id=...)` | 进入上下文时探测并认领。可选 expected_id 为上次连接的 `band.device_id`，用于重连核对 |
| `Band.replay(path)` | 读取十六进制样本，按文件顺序一次性输出。每次回放创建新会话 |
| `band.stream(sensors=..., seconds=..., stop=..., sync=False)` | 迭代采样块。实时模式可设置秒数或线程 Event。筛选信号在主机侧完成。开启 sync 后，block.host_time_us 在有效同步时提供对齐时间元组，否则为空 |
| `block.kind / seq / values` | emg 或 imu、块首序号、每点一行的整数元组。EMG 为 16 列，IMU 为 9 列 |
| `block.device_time_us / gap_before` | 各采样点的设备时间与块首序号不连续标志 |
| `block.status / mag_time_us / time_flags` | EMG 状态文本或 IMU 磁场时间与标志，未使用的字段为空元组 |
| `block.q15 / heading_unc_deg / mag_gain8` | 逐点四元数 w、x、y、z 与两个辅助字段。使用 `pose=True` 追加到 IMU CSV |
| `Recorder(directory, sync=False, pose=False)` | 用 `write(block)` 保存数据。开启 sync 时追加主机时间与 RTT 列。退出上下文后关闭文件。目标 CSV 已存在时拒绝覆盖 |

实时采集持续消费迭代器才能定时续租。把耗时计算移出读循环。连接建立后约 3 秒收不到所选流的有效数据会抛出 `TimeoutError`。串口失败捕获 `OSError`。重新接入时创建新会话。`band.rejected` 统计被拒绝的候选帧，`rec.gaps` 统计序号不连续事件，均非精确丢包数。

从根目录运行 `python -m unittest discover -s sdk/python/tests -v`。测试使用合成数据和模拟串口，不向真实设备发送命令。

### BLE 临时切换

`await embodiedband.request_ble_mode(address, mode, pair=False)` 只适用于支持 0B 的 BLE 空闲设备。模式为 `usb`、`ble`、`wifi`。默认不主动发起配对。正常返回只表示收到写响应，实际模式须另行复查。[条件与回退](../../docs/protocol/ble.md#简体中文) · [示例 09](../../examples/python/09_ble_mode.py)
