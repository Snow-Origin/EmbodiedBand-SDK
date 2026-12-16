# Protocol reference

[简体中文](README.md) · **English**

[Home](../../README_EN.md) · [Data and time](data-model_EN.md) · [Test vectors](../../samples/README_EN.md) · [Electrode map and units](electrodes_EN.md)

![Five Viewer connection paths](../assets/en/paths.svg)

| Transport | Coverage | Live Python SDK |
| --- | --- | --- |
| [Direct USB](usb_EN.md) | Sessions, headers, sensor payloads, recovery, queries and clock exchange | Default |
| [BLE](ble_EN.md) | Services, subscriptions and fragments | Unavailable |
| [USB receivers](gateway_EN.md) | BLE and ESP-NOW forwarding | Unavailable |
| [Regular Wi-Fi](wifi_EN.md) | Discovery, live UDP and time sync ports | Unavailable |

Start by converting the hex sample to bytes. Parse USB frames by length and compare the decoded rows with both CSV files. Read protocol versions from the frames independently of the SDK version.
