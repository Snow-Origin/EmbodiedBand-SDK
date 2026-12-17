# Direct BLE and fragmentation

**English** · [简体中文](ble.md)

[Protocols](README.md) · [Shared controls](controls_EN.md) · [Gateways](gateway_EN.md)

![BLE GATT](../assets/en/ble.svg)

## 1 · GATT

Select by service UUID and BLE address. Names may change. Substitute the two hex digits XX in `6a1600XX-47d8-4a10-92e5-b386aa160006`.

| XX | Role | Operation and value |
| --- | --- | --- |
| 01 | Service | Primary Service |
| 02 | EMG | Notify · F2 |
| 03 | IMU | Notify · BB / F3 · optional Write Request for controls |
| 04 | INFO | Read · 48 B |
| 05 | SYNC | Notify · 13 / 37 B · Write / Write Without Response · 29 B |
| 06 | OTA | Optional Write / Notify · NBO1 |
| 07 | Wi-Fi | Read · 12 B · paired Write Request |
| 08 | EMG RATE | Read · 18 B · Write Request · 7 B |
| 09 | Legacy hand | Read · 8 B |
| 0A | Full code | Read · 10 B |

Read INFO, enable separate EMG, IMU and available SYNC CCCDs with `01 00` and reread INFO to establish the final epoch. Disable with `00 00`. Drop queued callbacks and fragments on reconnect or subscription changes. Retain device time if SYNC is absent.

## 2 · INFO

| Offset | Format and meaning |
| --- | --- |
| 0–3 | ASCII format. This profile uses 16-sample R6F2. Do not reuse its decoder for R6F1, R6F3 or experimental formats. |
| 4–7 | u32 · nominal EMG SPS, separate from measured rate |
| 8–15 | 4 × u16 · ATT MTU, Tx octets, Tx time (µs), interval (×1.25 ms) |
| 16–19 | 4 × u8 · PHY (1 = 1M, 2 = 2M), flags, channels 16, IMU version |
| 20–23 | u32 · nonzero epoch |
| 24–47 | 6 × u32 · submitted, rejected, resource retries, EMG then IMU in each pair |

Flag bits 0/1 mean EMG/IMU subscribed, 2/3 ready, 4 enables 20-sample F3 IMU and 7 identifies replay. Reject replay during live capture. Check MTU ≥247, Tx octets ≥251 and Tx time ≥2120 µs at 1M or ≥1060 µs at 2M. The value limit remains 244 B.

## 3 · F2 / F3

```text
0:u8 magic   1:u8 index   2:u16 seq   4:u16 total
6:u16 offset   8:u32 crc32   12:bytes fragment
```

1. Use a buffer per stream. Start at index 0. Require `offset = index × 232` and exactly `min(232, total − offset)` payload bytes. Match sequence, total and CRC throughout. Complete in order within 500 ms of the first fragment. Discard partial blocks on loss, timeout, duplicate or reordering.
2. F2 total is 10–904 B. The compact body carries the first sequence at offset 2. CRC32 covers that body, equivalent to [USB R6F2](usb_EN.md) without the four-byte magic or four-byte CRC trailer. Use compact=1 in `wrist_decode_emg`.
3. A 20-sample IMU group up to 244 B starts directly with `BB`. For 245–761 B use F3 indices 0–3 and CRC32 over the whole IMU packet. Match its sequence at offset 3. INFO 10 supports v10/8/6 and INFO 11 supports v11/9/7. Check inner CRCs too.
4. Route control replies first. After IMU subscription, write one byte `01`. Reply `01 CB` means RSSI −53 dBm. See shared controls for other replies. Feed data to [wrist_ble_feed](../../sdk/c/src/session.c) using 1/2/3 for EMG/IMU/SYNC. There is no application NACK.

## Optional 0B temporary mode

Check for `6a16000b-47d8-4a10-92e5-b386aa160006` on the XJ002 service. This extension is under firmware integration. Stop streaming and OTA. It requires a provisioned band, authenticated encryption and a 16-byte key. During pairing, count six groups of blue pulses after the red indicator. Ten pulses mean zero. Keep the passkey private.

Write two bytes `01 mode` with response. Use hex `00` for previously configured Wi-Fi, `02` to remain in BLE or `03` for USB. C applications can construct the payload with `wrist_ble_mode_request`. The platform owns pairing and GATT. Unsupported targets and busy requests are rejected. Accepted changes attempt a restart after about 400 ms. Low battery or new subscriptions can cancel the switch. Verify identity on the destination link. The selection lasts for this power session only. Start from BLE. If 0B is absent, use the button or USB. Never send mode bytes to 07.

[Python example](../../examples/python/README.md)
