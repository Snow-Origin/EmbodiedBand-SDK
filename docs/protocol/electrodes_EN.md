# Electrodes and physical units

[简体中文](electrodes.md) · **English**

[Fit](../sop/wearing_EN.md) · [Timing](data-model_EN.md) · [ROS 2](../../ros2/README_EN.md)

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

Install the [Python SDK](../../sdk/python/README_EN.md) and run from the repository root.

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
