# Python examples

**English** · [简体中文](#简体中文)　｜　[Home](../../README.md) · [Documentation](../../docs/README.md) · [SDK installation and API](../../sdk/python/README.md)

Install the SDK and run each command from the repository root. Numbers identify scripts. Start with any task below.

![Offline and USB workflows](../../docs/assets/en/examples.svg)

## Without a band

| Task | Command | What to expect |
| --- | --- | --- |
| [Replay](01_replay.py) | `python examples/python/01_replay.py` | Look for `EMG 16 / IMU 10 samples OK`. |
| [Export](03_record.py) | `python examples/python/03_record.py --replay` | Get `emg.csv`, `imu.csv` and the [quality report](../../docs/data-files_EN.md#inspect-quality) `quality.json`. |
| [Export pose](03_record.py) | `python examples/python/03_record.py --replay --pose` | Append raw Q15 quaternion values and two auxiliary fields to `imu.csv`. |
| [Compare movements](07_motion.py) | `python examples/python/07_motion.py --demo --lang en` | Get `motion.svg` and `motion.json`. |

The export and motion examples print the output folder. Replay uses [synthetic USB samples](../../samples/README.md). The motion example generates its own four phases of synthetic signals.

## One band

Disconnect the Viewer. Run “List ports” once before connecting the band and again after powering it on over a direct USB connection. Replace `COM5` below with the new port. For connections without a direct USB cable, see [wireless examples](#wireless-examples).

| Task | Command | What to expect |
| --- | --- | --- |
| [List ports](02_stream.py) | `python examples/python/02_stream.py` | List system ports without querying devices. |
| [Verify the band](05_devices.py) | `python examples/python/05_devices.py --port COM5` | Read side, firmware, voltage and charge. |
| [Stream](02_stream.py) | `python examples/python/02_stream.py --port COM5` | See counts, rates, gaps and the latest sample every second. |
| [Record 10 seconds](03_record.py) | `python examples/python/03_record.py --port COM5 --seconds 10` | Find CSV files and a quality report in a new folder under `recordings/`. |
| [Test reconnects](04_reconnect.py) | `python examples/python/04_reconnect.py --port COM5` | Retry the same port every two seconds. Stop if the known device address changes. |
| [Compare movements](07_motion.py) | `python examples/python/07_motion.py --port COM5 --lang en` | Follow four prompts to save samples, a chart and metrics. |

Press Ctrl+C to stop streaming or reconnecting before starting another example. If the port changes, verify it and specify the new port.

## Wireless examples

Put the band and receiver in the [correct mode](../../docs/sop/connection_EN.md) first. Close other capture programs. Only direct BLE requires `python -m pip install "./sdk/python[ble]"`. Wi-Fi requires a provisioned band on the same network.

Use [05](05_devices.py) to discover devices. It masks the serial number and address by default. Use `--full-id` locally and redact identifiers before sharing output. Choose one connection below. Run the first command, then substitute your own address and port before running the second.

### Wi-Fi UDP

```shell
python examples/python/05_devices.py --transport wifi --full-id
python examples/python/02_stream.py --transport wifi --address 020000000001
```

### Direct BLE

```shell
python examples/python/05_devices.py --transport ble --full-id
python examples/python/03_record.py --transport ble --address 020000000002 --seconds 10
```

### BLE Dongle

```shell
python examples/python/05_devices.py --transport ble_dongle --port COM6 --full-id
python examples/python/02_stream.py --transport ble_dongle --port COM6 --address 020000000002
```

### ESP-NOW Dongle

```shell
python examples/python/05_devices.py --transport esp_now --port COM7 --full-id
python examples/python/02_stream.py --transport esp_now --port COM7 --address 020000000001
```

Scripts 02, 03, 04 and 07 share the same [connection options](../../sdk/python/README.md#five-live-transports). Use the BLE address for BLE and its receiver, and the STA address for Wi-Fi and ESP-NOW.

## Two bands

Check that you have one left and one right band. Choose **one** command for [example 06](06_dual.py). If the scan can see more than two bands, [select the pair explicitly](../../docs/sop/dual-recording_EN.md#python-sdk-recording).

| Connection | Record 30 seconds |
| --- | --- |
| Two direct USB connections | `python examples/python/06_dual.py --seconds 30` |
| Two standard Wi-Fi UDP connections | `python examples/python/06_dual.py --transport wifi --seconds 30` |

Look for CSV files under `left/` and `right/` in the same session. Check `session.json` for [completeness and timing](../../docs/sop/dual-recording_EN.md#check-timing-and-completeness).

## Motion comparison

![Synthetic EMG and angular velocity RMS during rest, grip, relaxation and rotation](../../docs/assets/en/motion.svg)

Example 07 prompts you to rest, grip gently, relax and rotate slowly. Each live phase lasts three seconds by default. Change this with `--phase-seconds 5`. Open `motion.svg` in the printed folder. `motion.json` stores counts and metrics. Live runs also save the two CSV files.

EMG uses per-channel RMS after mean removal, then takes the root mean square across all 16 channels. The gyroscope metric is the RMS magnitude of the angular velocity vector. The plots have separate scales in raw counts. Compare like signals at the same settings. Phase assignment follows host arrival time without compensating for reaction or transfer delays. These are prompted movements, not automatic gesture classification.

## 08 · Dual Wi-Fi alignment

Run the first line alone for a synthetic session. For live data, close the Viewer, put both bands and the host on one LAN, then run the last two lines. Use fresh directories.

```shell
python examples/python/08_wifi_align.py --demo --out recordings/demo-align
python examples/python/06_dual.py --transport wifi --seconds 30 --out recordings/pair01
python examples/python/08_wifi_align.py --session recordings/pair01 --out recordings/align01
```

Inspect `timeline.svg` for mapped spans and `aligned.csv` for fine gaps. Each mapped left EMG timestamp selects the nearest sample in the other three streams. Row numbers start at zero without the header. Delta is target minus reference time in µs. Unmapped spans, marked gaps, extrapolation and differences beyond `--tolerance-us` (default 5000) produce blank matches. IMU samples may repeat. `summary.json` divides full matches by all left EMG rows and counts gap events. Measure physical timing and drift with shared events separately.

## 09 · Temporary BLE mode

```shell
python -m pip install "./sdk/python[ble]"
python examples/python/05_devices.py --transport ble --full-id
python examples/python/09_ble_mode.py --address 020000000002 --mode usb
```

The last command previews a synthetic address without device access. Read [pairing requirements](../../docs/protocol/ble.md), stop streaming, verify 0B, substitute the BLE address and add `--apply` to send. Use `--pair` for initial pairing if required. A change restarts the band. Use USB or the button on older firmware.

---

## 简体中文

[English](#python-examples) · **Python 示例**　｜　[首页](../../README.md#简体中文) · [全部文档](../../docs/README.md#简体中文) · [SDK 安装与接口](../../sdk/python/README.md#简体中文)

先安装 SDK，再从仓库根目录运行所选示例。编号对应脚本文件名，无需按顺序运行。

![无设备时可回放或离线导出，连接腕带后可实时读数、录制或测试重连](../../docs/assets/examples.svg)

### 无设备体验

| 任务 | 命令 | 预期结果 |
| --- | --- | --- |
| [回放](01_replay.py) | `python examples/python/01_replay.py` | 显示 `EMG 16 / IMU 10 samples OK` |
| [导出](03_record.py) | `python examples/python/03_record.py --replay` | 生成 `emg.csv`、`imu.csv` 和 [质量报告](../../docs/data-files.md#如何检查采集质量) `quality.json` |
| [导出姿态](03_record.py) | `python examples/python/03_record.py --replay --pose` | 在 `imu.csv` 中追加原始 Q15 四元数和两个辅助字段 |
| [比较动作](07_motion.py) | `python examples/python/07_motion.py --demo` | 生成 `motion.svg` 和 `motion.json` |

导出和动作示例会在终端打印结果目录。回放使用[合成 USB 样本](../../samples/README.md#简体中文)，动作示例自行生成四个阶段的合成信号。

### 单腕带采集

先断开 Viewer。用 USB 数据线直连腕带并开机，在连接前后各运行一次「列出串口」，找出新增的端口。将下面的 `COM5` 换成实际端口。使用蓝牙、Wi-Fi 或接收器时请看[无线示例](#无线示例)。

| 任务 | 命令 | 预期结果 |
| --- | --- | --- |
| [列出串口](02_stream.py) | `python examples/python/02_stream.py` | 只列出系统串口，不查询设备 |
| [核对设备](05_devices.py) | `python examples/python/05_devices.py --port COM5` | 查看手别、固件版本、电压和电量 |
| [实时读取](02_stream.py) | `python examples/python/02_stream.py --port COM5` | 每秒显示两路样本数、采样率、缺口和最近一条数据 |
| [录制 10 秒](03_record.py) | `python examples/python/03_record.py --port COM5 --seconds 10` | 在 `recordings/` 的新目录下保存 CSV 和质量报告 |
| [测试重连](04_reconnect.py) | `python examples/python/04_reconnect.py --port COM5` | 断开后每 2 秒重试原端口，已知设备地址变化时停止 |
| [比较动作](07_motion.py) | `python examples/python/07_motion.py --port COM5` | 按提示完成四个动作，保存原始数据、图表和指标 |

按 Ctrl+C 停止持续读取或重连，再启动下一个示例。若端口号改变，请重新核对并指定端口。

### 无线示例

先将手环和接收器切换到[对应模式](../../docs/sop/connection.md)，关闭其他采集程序。只有 BLE 直连需要额外执行 `python -m pip install "./sdk/python[ble]"`。普通 Wi-Fi 要先配网，让手环和电脑接入同一局域网。

用[示例 05](05_devices.py)扫描设备。默认隐藏部分序列号和地址，`--full-id` 用于在本机查看完整值，分享前请脱敏。只选下方一种连接。先运行第一行扫描，再将第二行的示例地址换成扫描结果中的设备地址。使用接收器时，两行都要换成实际端口。

#### 普通 Wi-Fi UDP

```shell
python examples/python/05_devices.py --transport wifi --full-id
python examples/python/02_stream.py --transport wifi --address 020000000001
```

#### BLE 直连

```shell
python examples/python/05_devices.py --transport ble --full-id
python examples/python/03_record.py --transport ble --address 020000000002 --seconds 10
```

#### BLE 接收器

```shell
python examples/python/05_devices.py --transport ble_dongle --port COM6 --full-id
python examples/python/02_stream.py --transport ble_dongle --port COM6 --address 020000000002
```

#### ESP-NOW 接收器

```shell
python examples/python/05_devices.py --transport esp_now --port COM7 --full-id
python examples/python/02_stream.py --transport esp_now --port COM7 --address 020000000001
```

示例 02、03、04、07 共用[连接参数](../../sdk/python/README.md#五种实时连接)。BLE 直连和 BLE 接收器使用 BLE 地址，Wi-Fi 和 ESP-NOW 使用 STA 地址。

### 双腕带采集

核对两只手环一左一右，按实际连接方式选择下方**一条**命令运行[示例 06](06_dual.py)。扫描范围内超过两只时，请[手动指定两只设备](../../docs/sop/dual-recording.md#python-sdk-录制)。

| 连接方式 | 录制 30 秒 |
| --- | --- |
| 双 USB 直连 | `python examples/python/06_dual.py --seconds 30` |
| 双普通 Wi-Fi UDP | `python examples/python/06_dual.py --transport wifi --seconds 30` |

在同一次录制的 `left/` 和 `right/` 目录中查看 CSV，通过 `session.json` [检查完整性和时间重叠范围](../../docs/sop/dual-recording.md#检查录制和同步)。

### 动作对照

示例 07 默认使用中文，在 `--demo` 或 `--port COM5` 后加 `--lang en` 可切换到英文提示和图表。

![合成演示，静止、轻握、放松和转腕四个阶段的 RMS](../../docs/assets/motion.svg)

示例 07 依次提示静止、轻握、放松、缓慢转腕。实机默认每阶段 3 秒，可用 `--phase-seconds 5` 调整。打开终端输出目录中的 `motion.svg` 看图，`motion.json` 保留各阶段样本数和指标。实机还保存两份原始 CSV。

肌电按每通道去均值后计算 RMS，再对 16 路 RMS 求平方平均并开方。角速度取三轴向量模长的 RMS。两图独立缩放，均为设备码值。只在同一设置、同一信号内比较。阶段按主机收到采样块时的提示时间划分，未校正动作反应或传输延迟，不能当作自动手势识别结果。

### 08 · 双 Wi-Fi 时间对齐

第一行可单独离线运行。实录时让左右两只腕带和电脑加入同一局域网，退出 Viewer，再运行后两行。所有输出均使用新目录。

```shell
python examples/python/08_wifi_align.py --demo --out recordings/demo-align
python examples/python/06_dual.py --transport wifi --seconds 30 --out recordings/pair01
python examples/python/08_wifi_align.py --session recordings/pair01 --out recordings/align01
```

打开 `timeline.svg` 看四路对时覆盖，灰色表示没有映射，窄缺口请查看 CSV。`aligned.csv` 以有效左 EMG 采样时间为基准，关联另三路最近样本，行号从 0 开始且不计表头。差值为目标时间减基准时间，单位 µs。越界、跨无效段、跨标记缺口或超出 `--tolerance-us`（默认 5000）时留空。多个 EMG 点可关联同一个 IMU 点。`summary.json` 的覆盖率为四路匹配数除以全部左 EMG 点数，gaps 是缺口事件次数。匹配差值受采样间隔影响，物理同步精度和长期漂移需另用共同事件测量。

### 09 · BLE 临时切换

```shell
python -m pip install "./sdk/python[ble]"
python examples/python/05_devices.py --transport ble --full-id
python examples/python/09_ble_mode.py --address 020000000002 --mode usb
```

示例地址为合成值。最后一行仅预览，不访问设备。先看[配对和能力要求](../../docs/protocol/ble.md#简体中文)，确认选中正确的 BLE 地址、已停录且设备支持 0B，替换地址后加 `--apply` 才会写入。首次配对可另加 `--pair`。切换会重启并断开。旧固件请使用双击或 USB。
