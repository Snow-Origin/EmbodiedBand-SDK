# Electrodes and physical units

**English** · [简体中文](#简体中文)

[Fit](../sop/wearing_EN.md) · [Timing](data-model.md) · [ROS 2](../../ros2/README.md)

**Scope**　XJ002 V1.68 with reference firmware 0.3.7. The current Viewer supplies candidate electrode labels and nominal scales. Assembly orientation, continuity, P/N polarity, gain and positive axes on the wearer still need physical checks.

![Strap and case electrode pairs by channel](../assets/en/electrodes.svg)

## Look up an electrode pair

CH identifies a wire column. S identifies a differential pair. The diagram groups pairs by number without implying a clockwise direction. Read CH10 for S1 and CH3 for S14. Both hands retain wire order. Verify the marking and device hand before use. Never infer the hand or reverse columns from port order.

| Channel | ADS | Left | Right | Region |
| --- | --- | --- | --- | --- |
| CH1 | A1 | S16 | S16 | Case base |
| CH2 | A2 | S15 | S15 | Case base |
| CH3 | A3 | S14 | S14 | Case base |
| CH4 | A4 | S2 | S2 | Strap |
| CH5 | A5 | S4 | S4 | Strap |
| CH6 | A6 | S6 | S6 | Strap |
| CH7 | A7 | S8 | S8 | Strap |
| CH8 | A8 | S10 | S10 | Strap |
| CH9 | B1 | S12 | S12 | Strap |
| CH10 | B2 | S1 | S1 | Strap |
| CH11 | B3 | S3 | S3 | Strap |
| CH12 | B4 | S5 | S5 | Strap |
| CH13 | B5 | S7 | S7 | Strap |
| CH14 | B6 | S9 | S9 | Strap |
| CH15 | B7 | S11 | S11 | Strap |
| CH16 | B8 | S13 | S13 | Strap |

## Convert wire codes

| Data | Reference profile | Scale per count |
| --- | --- | --- |
| EMG · CH1–16 | int24, 2.4 V, PGA ×12 | 2,400,000 / (12 × 2²³) ≈ 0.023841858 µV |
| ax, ay, az | int16, ±16 g | 0.000488 × 9.80665 m/s² |
| gx, gy, gz | int16, ±4000 °/s | 0.14 × π / 180 rad/s |
| mx, my, mz | int16, LIS2MDL | 0.15 µT = 1.5 × 10⁻⁷ T |

SDK CSV files retain integer codes. Standard Viewer EMG recordings already use µV. Do not scale them again. Firmware may filter or correct values. Nominal conversion cannot recover absolute skin voltage.

Each XYZ triple follows the device-reported positive axes. Reference firmware already applies installation corrections to magnetic data. Do not swap X and Y again. To match the reference external-sync fusion body frame, apply (x, −y, −z) to each triple. The SDK and ROS 2 keep device axes by default. Calibrate mounting and fit separately before mapping into forearm or robot frames.

## Check against the synthetic sample

Install the [Python SDK](../../sdk/python/README.md) and run from the repository root.

```python
from embodiedband import Band, v168

emg, imu = Band.replay("samples/session-01.hex").stream()
row = emg.values[0]
print(v168.ELECTRODES[0], row[0], round(v168.emg_uv(row[0]), 6))
print(v168.by_electrode(row)[0])
accel, gyro, mag = v168.imu_si(imu.values[0])
print(accel, gyro, mag)
```

CH1 maps to S16. The first −8 counts give about −0.190735 µV. The reordered first value is S1, one count from CH10. The original tuple stays unchanged.

---

## 简体中文

[English](#electrodes-and-physical-units) · **电极位置与物理单位**

[佩戴检查](../sop/wearing.md) · [采样时间](data-model.md#简体中文) · [ROS 2](../../ros2/README.md#简体中文)

**适用范围**　XJ002 V1.68，参考固件 0.3.7。以下为现行 Viewer 的候选电极标签和标称换算。装配方向、逐路导通、P/N 极性、增益与佩戴后的正轴仍需实机核对。

![表带和机壳底板的电极对与通道编号](../assets/electrodes.svg)

### 查找一对电极

CH 是传输列号。S 是差分电极对的编号，编号顺序不代表沿手腕的顺时针方向。例：S1 看 CH10，S14 看 CH3。左右手均保持 CH 顺序，不能根据端口、发现顺序或左右手自动翻转数据。先核对腕带标记和设备报告的手别。

| 通道 | ADS | 左手 | 右手 | 区域 |
| --- | --- | --- | --- | --- |
| CH1 | A1 | S16 | S16 | 机壳底板 |
| CH2 | A2 | S15 | S15 | 机壳底板 |
| CH3 | A3 | S14 | S14 | 机壳底板 |
| CH4 | A4 | S2 | S2 | 表带 |
| CH5 | A5 | S4 | S4 | 表带 |
| CH6 | A6 | S6 | S6 | 表带 |
| CH7 | A7 | S8 | S8 | 表带 |
| CH8 | A8 | S10 | S10 | 表带 |
| CH9 | B1 | S12 | S12 | 表带 |
| CH10 | B2 | S1 | S1 | 表带 |
| CH11 | B3 | S3 | S3 | 表带 |
| CH12 | B4 | S5 | S5 | 表带 |
| CH13 | B5 | S7 | S7 | 表带 |
| CH14 | B6 | S9 | S9 | 表带 |
| CH15 | B7 | S11 | S11 | 表带 |
| CH16 | B8 | S13 | S13 | 表带 |

### 从原始码值换算

| 数据 | 参考配置 | 每码换算系数 |
| --- | --- | --- |
| EMG · CH1–16 | int24, 2.4 V, PGA ×12 | 2,400,000 / (12 × 2²³) ≈ 0.023841858 µV |
| ax, ay, az | int16, ±16 g | 0.000488 × 9.80665 m/s² |
| gx, gy, gz | int16, ±4000 °/s | 0.14 × π / 180 rad/s |
| mx, my, mz | int16, LIS2MDL | 0.15 µT = 1.5 × 10⁻⁷ T |

SDK 的 CSV 保留码值。Viewer 常规肌电录制已经是 µV，不要二次换算。设备可能已经滤波或校正。换算结果仅表示该配置下的标称读数，不能据此反推出皮肤输入端绝对电压。

三组 XYZ 均沿用设备上报的正轴。磁场已由参考固件做安装方向处理和校正，不再交换 X/Y。与参考固件外同步姿态算法的机体轴对齐时，三组向量各用 (x, −y, −z)。SDK 与 ROS 2 默认不做这一旋转。要映射至前臂或机器人坐标，请分别标定佩戴方向和安装变换。

### 用合成样例复核

在仓库根目录安装 [Python SDK](../../sdk/python/README.md#简体中文) 后运行。

```python
from embodiedband import Band, v168

emg, imu = Band.replay("samples/session-01.hex").stream()
row = emg.values[0]
print(v168.ELECTRODES[0], row[0], round(v168.emg_uv(row[0]), 6))
print(v168.by_electrode(row)[0])
accel, gyro, mag = v168.imu_si(imu.values[0])
print(accel, gyro, mag)
```

首行 CH1 对应 S16，−8 码约为 −0.190735 µV。重排后第一列 S1 为 CH10 的 1 码。原始元组保持不变。
