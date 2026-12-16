# Data and time

[简体中文](data-model.md) · **English**

[USB format](usb_EN.md) · [CSV columns](../data-files_EN.md) · [Electrode map and units](electrodes_EN.md)

- **EMG** uses signed 24-bit integer codes in CH1–CH16 order. Device filtering may already be applied. Converting to µV requires the correct reference voltage, gain and processing scale. Keep both status words. Zero channels may indicate invalid samples.
- **IMU** contains XYZ acceleration, angular velocity and magnetic field in that order. Integer codes use device coordinates without automatic left/right mirroring. Match ranges, orientation and units to the device setup. `block.q15` holds raw w, x, y, z quaternion components. Divide by 32767 for the reference firmware. Bit 5 marks fresh pose data. A zero vector is unusable.
- **Sample time** is `device_time_us`, an unsigned 32-bit microsecond clock wrapping about every 71.58 minutes. For adjacent points in a continuous session use `(next - prev) & 0xffffffff`. Restart the timeline after reboot. USB framing and host arrival times serve different purposes.
- **Sequences** are u16, wrapping from 65535 to 0. EMG increments per instant and IMU per packet. `gap_before` indicates a mismatch with the expected sequence. Loss, duplication and reordering are all possible.
- **IMU flags** use bits 0 and 1 for valid six-axis and magnetic time associations, bit 2 for a fresh magnetic sample, bits 3 and 4 for uncertain timing of each group and bit 5 for a new pose-engine result. Bits 6 and 7 are reserved. A time cannot be both valid and uncertain. Compare `mag_time_us` to detect reused magnetic readings.

## Align the streams

![EMG and IMU samples intersect at 102500 microseconds](../assets/en/sample-time.svg)

In the [sample files](../../samples/README_EN.md), 102500 µs corresponds to the sixth EMG point and third IMU point. Match by sample time within the device, even when the row numbers differ.

Separate bands have independent counters. [USB synchronization](usb_EN.md) estimates `host_time_us` on the same host timeline. Check [valid intervals](../sop/dual-recording_EN.md) before matching bands. Magnetic freshness still depends on the magnetic timestamp and flags.
