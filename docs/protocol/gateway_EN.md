# USB receivers

[简体中文](gateway.md) · **English**

[Protocol index](README_EN.md) · [Direct headers](usb_EN.md)

![BLE and ESP-NOW paths to the USB host](../assets/en/gateway.svg)

Check receiver type and firmware before selecting the band. Use **USB BLE gateway** or **Wi-Fi private** in the Viewer. **USB wired** and the Python USB transport connect directly to a band.

| Receiver | Radio side | Computer side |
| --- | --- | --- |
| BLE | Connect to the chosen band and receive GATT notifications | Read forwarded USB data |
| ESP-NOW | Discover with NBH1 and encapsulate wireless frames with NBR1 | Receive NBU1 and send addressed NBC1 commands |

A receiver and band can share USB identifiers. Check the diagnostic source and maintain independent state for each band address. The USB transport sequence is separate from the sensor sequence. Clear session state after receiver restart or target changes.
