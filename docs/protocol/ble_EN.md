# Direct BLE

[简体中文](ble.md) · **English**

[Protocol index](README_EN.md) · [USB](usb_EN.md)

These notes describe a compatible BLE client. The Python SDK currently uses USB only.

![Discover the service, read INFO, subscribe to each stream and reassemble separately](../assets/en/ble.svg)

| Role | UUID | Operation |
| --- | --- | --- |
| Primary service | `6a160001-47d8-4a10-92e5-b386aa160006` | Discover |
| EMG | `6a160002-47d8-4a10-92e5-b386aa160006` | Notify |
| IMU | `6a160003-47d8-4a10-92e5-b386aa160006` | Notify |
| INFO | `6a160004-47d8-4a10-92e5-b386aa160006` | Read, 48 B |

Select the service and target address, read INFO for capabilities and subscribe separately to EMG and IMU. One notification may contain only part of a block.

The 12-byte R6F2 fragment header contains marker `F2`, fragment number u8, initial sequence u16, block length u16, offset u16 and full-block CRC32 u32. Each fragment carries at most 232 data bytes. Assemble in fragment order and verify before decoding. Buffer IMU `F3` separately. Discard partial blocks on missing or conflicting fragments or reconnection. Never combine fragments from different sessions.
