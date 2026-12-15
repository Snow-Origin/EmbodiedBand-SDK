# Regular Wi-Fi streaming

[简体中文](wifi.md) · **English**

[Protocol index](README_EN.md) · [Receivers](gateway_EN.md)

Place the band and host on a mutually reachable LAN. Live streaming and batch upload have different arrival and session behavior. Use **Wi-Fi setup** and **Wi-Fi UDP** in the Viewer. Python network capture is unavailable.

| UDP port | Purpose |
| --- | --- |
| 3399 | Discovery and claim |
| 3340 | Time sync |
| 3333 | EMG data |
| 3334 | IMU data |
| 3335 | EMG retransmission request |

![Live UDP port assignments](../assets/en/wifi.svg)

Separate devices and sessions and track each stream independently. Deduplicate and reorder packets before counting gaps. Use sample timestamps to compare EMG and IMU, since arrival order may differ.
