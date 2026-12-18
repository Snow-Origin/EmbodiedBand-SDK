# Compatibility

**English** · [简体中文](compatibility.md)

[Home](../README.md) · [USB protocol](protocol/usb.md) · [Five protocol paths](protocol/README.md)

![Five transports in Viewer, Python and ROS 2](assets/en/paths.svg)

SDK **0.4.17** follows the communication protocol of XJ002 **V1.68** firmware **0.3.10**. This is an internal test reference. The minimum compatible build has yet to be determined. See the [matrix](compatibility.json) and [release process](release_EN.md).

| Configuration | Scope | Evidence |
| --- | --- | --- |
| [C / C++ SDK](../sdk/c/README.md) · 0.4.17 | C99, C++11 caller, Windows / macOS / Linux USB and replay | Desktop builds, Windows MinGW GCC, macOS and Linux pseudo-terminal tested. Cortex-M4 compile only. Live devices pending |
| C SDK · radio | Linux UDP example, BLE notification decoder and gateway USB parsing | Manage connections and reordering in the application. Live verification pending |
| [ROS 2 Jazzy](../ros2/README.md) · Ubuntu 24.04 | Five topics, five transports and replay | Offline CI. Live throughput pending |
| Windows, Python 3.12, pySerial 3.5 | Installation, replay, CSV, simulated serial | Offline tests |
| One USB band | 69-byte status, hand and battery fields | Simulated serial |
| Python / ROS 2 · Two ordinary Wi-Fi bands | Two STA addresses, shared UDP ports and separate timing and recording | Two-IP loopback tested. Live verification pending. Dual mode accepts USB pairs or Wi-Fi pairs only |
| Two USB ports | Left/right IDs, clock exchange and separate files | Simulated timing. Drift and accuracy need measurement. |
| Windows and Ubuntu SDK | Python 3.10 and 3.12 | Offline CI. Hardware and permissions require verification. |
| XJ002 V1.68 direct USB | EMG R6F2 / v2, IMU v6–v11 | Decoders implemented. Hardware pending. |
| Viewer, Windows, Python 3.12, PySide6 6.8.3 | USB wired, BLE, Wi-Fi UDP and two receiver modes | Offline interface checks |
| [Dual Viewer](sop/dual-recording_EN.md) | Two USB or two ordinary Wi-Fi UDP links, left/right or A/B recording | Simulated bands and two-IP loopback tested. Hardware pending. |
| [Viewer OTA](sop/firmware_EN.md) | Direct BLE or ordinary Wi-Fi on compatible bands, boot self-test and optional U8 checks | Simulated BLE, TCP loopback and UI tests. Hardware validation of this edition pending |
| [Firmware](sop/firmware_EN.md), esptool 4.13.0 | V1.68 format 2 `.sofw` for band and dongle | Imported 0.3.7 USB package offline. Simulated writes and readback. |
| Python / ROS 2 · BLE, Wi-Fi UDP and both receivers | [Wireless connections](../sdk/python/README.md) | Simulated BLE and receivers, UDP loopback. Live tests pending |

Hardware, SDK and each firmware have separate version numbers. Some builds such as 0.3.6 may start in BLE. Saved settings can also change the boot mode. Check the actual LED pattern.

This SDK release makes no hardware claims about sample rate, clock accuracy, battery life or electrode mapping. Record versions, startup mode, capture duration, gaps and reconnect behavior when qualifying a new combination.

BLE mode requests need optional 0B and authenticated pairing. Windows and Linux use BLE addresses. macOS CoreBluetooth identifiers are outside this BLE example. Live tests are pending.
