# Choose a connection

> Fast flashes describe earlier firmware. The new design uses a two-second breathing cycle while waiting, yellow for USB, blue for BLE and white for Wi-Fi. Streaming stays green. A double-click changes this power session only. Cold starts restore the saved mode. Hardware verification is pending.

**English** · [简体中文](connection.md)

[Quick start](../quick-start_EN.md) · [Button](buttons-leds_EN.md) · [Protocols](../protocol/README.md)

## Direct USB by default

![Band connected to a PC with a USB-C data cable](../assets/en/usb-start.svg)

Connect the band directly, select **USB wired**, click **Scan**, select the band and click **Connect**. Only one program can use the port at a time. Disconnect the Viewer before running SDK examples.

A fast yellow flash means wired mode is ready. If blue or white flashes quickly, stop recording and disconnect. Double-click once and wait for the restart. Repeat until yellow flashes, then refresh the list. The ordinary cycle is wired → BLE → Wi-Fi → wired. A button change lasts only for the current power session.

## Single and Dual connections

Single mode offers all five connections. [Dual mode](dual-recording_EN.md) accepts two direct USB links (default) or two ordinary Wi-Fi UDP links. Both bands must use the same transport.

![Five connection paths and Python SDK coverage](../assets/en/paths.svg)

| Viewer mode | Use it when |
| --- | --- |
| Direct BLE | You use the computer's Bluetooth adapter. Distinguish identical names by address. |
| USB BLE gateway | A USB receiver connects to the band over BLE. |
| Wi-Fi private | A matching ESP-NOW receiver and firmware are installed. This mode is outside the ordinary double-click cycle. |
| Wi-Fi UDP | Band and computer can reach each other on the LAN. Distinguish live streaming from batch upload. |

[Python](../../sdk/python/README.md) and [ROS 2](../../ros2/README.md) expose the same five transports.
