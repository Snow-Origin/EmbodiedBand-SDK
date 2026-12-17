# Data and time

**English** · [简体中文](#简体中文)

[USB format](usb.md) · [CSV columns](../data-files_EN.md) · [Electrode map and units](electrodes.md)

- **EMG** uses signed 24-bit integer codes in CH1–CH16 order. Device filtering may already be applied. Converting to µV requires the correct reference voltage, gain and processing scale. Keep both status words. Zero channels may indicate invalid samples.
- **IMU** contains XYZ acceleration, angular velocity and magnetic field in that order. Integer codes use device coordinates without automatic left/right mirroring. Match ranges, orientation and units to the device setup. `block.q15` holds raw w, x, y, z quaternion components. Divide by 32767 for the reference firmware. Bit 5 marks fresh pose data. A zero vector is unusable.
- **Sample time** is `device_time_us`, an unsigned 32-bit microsecond clock wrapping about every 71.58 minutes. For adjacent points in a continuous session use `(next - prev) & 0xffffffff`. Restart the timeline after reboot. USB framing and host arrival times serve different purposes.
- **Sequences** are u16, wrapping from 65535 to 0. EMG increments per instant and IMU per packet. `gap_before` indicates a mismatch with the expected sequence. Loss, duplication and reordering are all possible.
- **IMU flags** use bits 0 and 1 for valid six-axis and magnetic time associations, bit 2 for a fresh magnetic sample, bits 3 and 4 for uncertain timing of each group and bit 5 for a new pose-engine result. Bits 6 and 7 are reserved. A time cannot be both valid and uncertain. Compare `mag_time_us` to detect reused magnetic readings.

## Align the streams

![EMG and IMU samples intersect at 102500 microseconds](../assets/en/sample-time.svg)

In the [sample files](../../samples/README.md), 102500 µs corresponds to the sixth EMG point and third IMU point. Match by sample time within the device, even when the row numbers differ.

Separate bands have independent counters. [USB synchronization](usb.md) estimates `host_time_us` on the same host timeline. Check [valid intervals](../sop/dual-recording_EN.md) before matching bands. Magnetic freshness still depends on the magnetic timestamp and flags.

---

## 简体中文

[English](#data-and-time) · **数据和时间定义**

[USB 格式](usb.md#简体中文) · [CSV 列名](../data-files.md) · [电极对照与单位换算](electrodes.md#简体中文)

- **EMG** 每行依次为 CH1–CH16，保留有符号 24 位范围的整数码值。线上的码值可能已经过设备滤波，不代表未经处理的电极电压。只有在确认参考电压、增益及处理倍率后才能换算成 µV。保留两组状态字供检查；全零通道可能来自无效采样。
- **IMU** 依次为加速度 XYZ、角速度 XYZ、磁场 XYZ。输出设备坐标系下的整数码值，不自动镜像左右手。量程、佩戴坐标映射和物理单位需与设备设置匹配。`block.q15` 按 w、x、y、z 返回四元数原始整数。参考固件各分量除以 32767，bit5 表示本轮有新姿态。全零向量不能作为有效姿态。
- **采样时间** `device_time_us` 为设备 u32 微秒计数，每约 71.58 分钟回绕一次。在同一连续会话内可用 `(next - prev) & 0xffffffff` 计算相邻间隔。跨重启重新建轴。帧头 USB 时间、主机收包时间不能替代采样时间。
- **序号** EMG 按时刻递增，IMU 按包递增，均为 u16。65535 后为 0。`gap_before` 仅表示同一流与预期序号不同，可能来自缺失、重复或乱序，不代表确切丢失数。
- **时间标志** IMU 的 bit0 和 bit1 分别表示六轴和磁场时间关联有效，bit2 表示本轮新磁场，bit3 和 bit4 分别表示两类关联不确定，bit5 表示本轮姿态引擎有新数据。bit6、7 保留。有效与不确定不可同时置位。磁场可能复用旧值，按 `mag_time_us` 判断新鲜度。

### 如何对齐两路采样

![合成样例的时间轴，圆点表示 EMG，方块表示 IMU，圈出的两点在 102500 微秒时重合](../assets/sample-time.svg)

在[合成样例](../../samples/README.md#简体中文)中，`device_time_us = 102500` 对应 EMG 的第 6 个点和 IMU 的第 3 个点。同一设备内按采样时间关联，不能直接按 CSV 行号对齐。

两台腕带同时录制时，各自的计时起点可能不同。启用 [USB 同步](usb.md#简体中文)后，SDK 以同一台电脑的时间为参考，生成估算的 `host_time_us`。[双腕带指南](../sop/dual-recording.md)说明了如何检查有效区间。磁场的新鲜度仍需单独看 `mag_time_us` 和时间标志。
