# XJ002 V1.68 protocol reference

**English** · [简体中文](README_ZH.md)

[Home](../../README.md) · [Timing and data](data-model.md) · [Electrodes and units](electrodes.md) · [Test vectors](../../samples/README.md)

![Five acquisition paths](../assets/en/paths.svg)

Start with direct USB. Pick a transport below before interpreting shared payloads. Firmware version, build options and advertised capabilities determine available commands. This reference covers V1.68 acquisition and its gateways. Optional extensions vary by build.

| Transport | Session and framing | SDK support |
| --- | --- | --- |
| [USB CDC](usb.md) | NBC1 / NBU1 · probe, claim, renew, release | C · Python · ROS 2 · Viewer |
| [BLE](ble.md) | GATT · INFO · Notify · F2 / F3 | Python · ROS 2 · Viewer · C callbacks with platform BLE |
| [Wi-Fi](wifi.md) | Live UDP, PTP, EMG/IMU recovery, IMU grouping, legacy TCP and batch | Python · ROS 2 · Viewer · C Linux live UDP reference |
| [BLE Dongle](gateway.md) | USB ↔ GATT | Python · ROS 2 · Viewer · C frame and identity parsers |
| [ESP-NOW Dongle](gateway.md) | USB ↔ NBH1 / NBR1 | Python · ROS 2 · Viewer · C frame and identity parsers |

- [Shared payloads and controls](controls.md) · Identity, EMG codecs, IMU, synchronization, retransmission, rates, filters and maintenance.
- [Wire examples](../../samples/protocol.json) · Synthetic addresses, read-only requests, replies and samples. Run `python samples/check_protocol.py` offline without a device.
- Multibyte integers default to little-endian, packed, with zero-based offsets. Raw EMG channels use big-endian int24. Hex bytes are space-separated. Send ASCII magic strings literally. CRC32 follows zlib.crc32.
- Keep separate reassembly, duplicate detection and clocks per device and connection. [Python](../../sdk/python/README.md) and [ROS 2](../../ros2/README.md) support all five live transports. Wi-Fi uses UDP. USB is the default. The examples do not provision, flash or switch modes.
