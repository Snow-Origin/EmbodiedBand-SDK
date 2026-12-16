# Python 示例

[English](README.md) · **简体中文**　｜　[首页](../../README_ZH.md) · [全部文档](../../docs/README_ZH.md) · [SDK 安装与接口](../../sdk/python/README_ZH.md)

先安装 SDK，再从仓库根目录运行所选示例。编号对应脚本文件名，无需按顺序运行。

![无设备时可回放或离线导出，连接腕带后可实时读数、录制或测试重连](../../docs/assets/examples.svg)

## 无设备体验

| 任务 | 命令 | 预期结果 |
| --- | --- | --- |
| [回放](01_replay.py) | `python examples/python/01_replay.py` | 显示 `EMG 16 / IMU 10 samples OK` |
| [导出](03_record.py) | `python examples/python/03_record.py --replay` | 生成 `emg.csv`、`imu.csv` 和 [质量报告](../../docs/data-files.md#如何检查采集质量) `quality.json` |
| [导出姿态](03_record.py) | `python examples/python/03_record.py --replay --pose` | 在 `imu.csv` 中追加原始 Q15 四元数和两个辅助字段 |
| [比较动作](07_motion.py) | `python examples/python/07_motion.py --demo` | 生成 `motion.svg` 和 `motion.json` |

导出和动作示例会在终端打印结果目录。回放使用[合成 USB 样本](../../samples/README_ZH.md)，动作示例自行生成四个阶段的合成信号。

## 单腕带采集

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

## 无线示例

先将手环和接收器切换到[对应模式](../../docs/sop/connection.md)，关闭其他采集程序。只有 BLE 直连需要额外执行 `python -m pip install "./sdk/python[ble]"`。普通 Wi-Fi 要先配网，让手环和电脑接入同一局域网。

用[示例 05](05_devices.py)扫描设备。默认隐藏部分序列号和地址，`--full-id` 用于在本机查看完整值，分享前请脱敏。只选下方一种连接。先运行第一行扫描，再将第二行的示例地址换成扫描结果中的设备地址。使用接收器时，两行都要换成实际端口。

### 普通 Wi-Fi UDP

```shell
python examples/python/05_devices.py --transport wifi --full-id
python examples/python/02_stream.py --transport wifi --address 020000000001
```

### BLE 直连

```shell
python examples/python/05_devices.py --transport ble --full-id
python examples/python/03_record.py --transport ble --address 020000000002 --seconds 10
```

### BLE 接收器

```shell
python examples/python/05_devices.py --transport ble_dongle --port COM6 --full-id
python examples/python/02_stream.py --transport ble_dongle --port COM6 --address 020000000002
```

### ESP-NOW 接收器

```shell
python examples/python/05_devices.py --transport esp_now --port COM7 --full-id
python examples/python/02_stream.py --transport esp_now --port COM7 --address 020000000001
```

示例 02、03、04、07 共用[连接参数](../../sdk/python/README_ZH.md#五种实时连接)。BLE 直连和 BLE 接收器使用 BLE 地址，Wi-Fi 和 ESP-NOW 使用 STA 地址。

## 双腕带采集

核对两只手环一左一右，按实际连接方式选择下方**一条**命令运行[示例 06](06_dual.py)。扫描范围内超过两只时，请[手动指定两只设备](../../docs/sop/dual-recording.md#python-sdk-录制)。

| 连接方式 | 录制 30 秒 |
| --- | --- |
| 双 USB 直连 | `python examples/python/06_dual.py --seconds 30` |
| 双普通 Wi-Fi UDP | `python examples/python/06_dual.py --transport wifi --seconds 30` |

在同一次录制的 `left/` 和 `right/` 目录中查看 CSV，通过 `session.json` [检查完整性和时间重叠范围](../../docs/sop/dual-recording.md#检查录制和同步)。

## 动作对照

示例 07 默认使用中文，在 `--demo` 或 `--port COM5` 后加 `--lang en` 可切换到英文提示和图表。

![合成演示，静止、轻握、放松和转腕四个阶段的 RMS](../../docs/assets/motion.svg)

示例 07 依次提示静止、轻握、放松、缓慢转腕。实机默认每阶段 3 秒，可用 `--phase-seconds 5` 调整。打开终端输出目录中的 `motion.svg` 看图，`motion.json` 保留各阶段样本数和指标。实机还保存两份原始 CSV。

肌电按每通道去均值后计算 RMS，再对 16 路 RMS 求平方平均并开方。角速度取三轴向量模长的 RMS。两图独立缩放，均为设备码值。只在同一设置、同一信号内比较。阶段按主机收到采样块时的提示时间划分，未校正动作反应或传输延迟，不能当作自动手势识别结果。
