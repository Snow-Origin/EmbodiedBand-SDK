# Shared data formats and commands

[简体中文](controls.md) · **English**

[Protocols](README_EN.md) · [USB](usb_EN.md) · [BLE](ble_EN.md) · [Wi-Fi](wifi_EN.md) · [Dongle](gateway_EN.md) · [Wire examples](../../samples/protocol.json)

These are XJ002 V1.68 application payloads. Check capabilities, session and destination first. Integers are little-endian unless specified. Command bytes are hexadecimal, streams and ports decimal. T is a nonzero u32 request ID. Match session, source, opcode, length and T before consuming a reply. Configuration, diagnostics and maintenance are optional during acquisition.

## 1 · Hand and identity

Prefer the full code. Radio v2 uses `02 ID code:u16 factory:6` and v1 uses `01 ID factory:6`. ID 3 is left (001C), 4 right (0089), 0 unassigned and 255 invalid. Both latter codes are zero. The raw factory MAC may differ from the BLE address. Fall back only on timeout or a missing characteristic. Reject conflicting fields.

| Link | Full request → reply | Fallback → reply |
| --- | --- | --- |
| USB 10 | `01 0F T` → `01 0F T` + v2 (16 B) | `01 0D T` → `01 0D T ID` (7 B) |
| Wi-Fi UDP 3335 | `XJHC T STA:6` → `XJHC T` + v2 (18 B) | `XJHG T STA:6` → `XJHG T` + v1 (16 B) |
| BLE GATT | Read 0A → v2 (10 B) | Read 09 → v1 (8 B) |
| Dongle | stream 14 · T → T + v2 (14 B) | stream 13 · T → T + v1 (12 B) |

Use `wrist_hand_code_request` for USB, gateway and Wi-Fi. Read BLE characteristics through the platform. Use `wrist_parse_radio_hand` for radio replies. Check the gateway source and stream and strip NBU1 first.

## 2 · EMG / IMU

USB R6F2, compact BLE F2 and radio ER have different headers. See [USB formats](usb_EN.md) for timestamps, status, Rice prediction and inverse spatial transform. Raw channels are signed big-endian 24-bit values.

```text
ER   45 52 version flags N 10 length:u16 seq0:u16 us0:u32 crc32:u32 [mask:u16]
BP1  AC 01 mode N 02 length:u16 seq0:u16 us0:u32
```

- **ER v2/v3** · Length includes the header, N is 1–64. Clear bytes 14–17 for whole-packet CRC32. Data begins at 18 for v2. For v3 the mask is at 18 and data at 20. Flag bits 0, 1 and 2–3 indicate Rice, compressed timing and STATUS mode. Upper four bits are zero. Read timing, status and channels in order. Exclude v1 from this decoder.
- **BP1** · N is 1–44. After the 13 B header read N−1 increasing u16 µs offsets from the first sample. Mode bit 7 selects shared 6 B status or else 6N bytes. Low seven bits select raw rows (0), absolute columns (1), or a raw 48 B row and delta columns (2). Modes 1 and 2 supply 16 u8 widths before the bitstreams, at most 24 and 25 respectively. Signed values are LSB first, zero padded to a byte boundary per column.
- **IMU** · Use the BB version for v6–v11. Check fragment and compressed payload CRCs separately and emit only valid samples. [C EMG](../../sdk/c/src/codec.c) · [C IMU](../../sdk/c/src/imu_decode.c)

## 3 · Clock exchange and retransmission

Clock messages start with `DD 01 40 / 41 / 42` and span 13 / 29 / 37 B respectively. Use stream 3 on USB or gateways, UDP 3340 on Wi-Fi, and SYNC on BLE. The host supplies t1 and t2. Match sequence and time as in [USB clock exchange](usb_EN.md). Track wrap per device and discard stale alignment.

EMG NACK is `EE 01 01 first:u16 last:u16 55`, inclusive over 16-bit wrap for 1–200 samples. `EE 01 01 FE FF 01 00 55` requests 65534, 65535, 0 and 1. Use stream 5 on USB or ESP-NOW, UDP 3335 on Wi-Fi. Deduplicate by sample sequence and device time. Mark unrecovered gaps. Neither BLE path nor IMU supports this NACK.

## 4 · Sample rates

**EMG** · SET body `<BHI>` contains version 1, target SPS and current generation. Readback `<BBHHIII>` (18 B) gives version 1, status, current and target SPS, generation, measured DRDY in milli-SPS (0 unknown), and conversion restart time in µs modulo 2³². Status 0–8 means idle, submitted, applied, rollback, fault, busy, invalid, stale or unsupported. GET before SET and verify with another GET. Use 2000 SPS as reference. Available rates depend on the build.

| Link | GET / SET | Response |
| --- | --- | --- |
| USB 10 | `01 06 T` / `01 07 T` + SET | 6 B echo + 18 B |
| BLE 08 | Read / Write Request | Read 18 B after writing |
| Dongle 11 | T / T + SET | T + 18 B · read again on BLE status-only ACK |
| Wi-Fi UDP 3341 | RGET / RSET + SET | R6BU + T + 18 B |

RGET and RSET use the Wi-Fi batch header with mode revision zero. SET requires the current lease generation.

**IMU** · Check USB status bit 6 on stream 10 or Wi-Fi TCP 3341 STAT capability. Send `<BBIHH>` with version 1, command 9, T, six-axis Hz and AHRS Hz. Query with 0/0, set 200, 500 or 1000 with 200. Reply `<BBIBHHHI>` gives version, command, T, status, actual stream Hz, AHRS Hz, ODR Hz and switch time in µs modulo 2³². Status 0–3 means success, invalid, busy or failed. TCP prefixes IMUR and wraps the reply in R6BS. Use per-sample time to separate late data.

## 5 · Filters and diagnostics

Common request `version opcode T action` totals 7 B. FF queries state. Use directed USB stream 10, gateway stream 12, subscribed BLE IMU Write Request and Notify, or Wi-Fi UDP 3335 with a 6 B STA suffix. Check support per link. Replies echo the first 6 B then append the fields below unless noted.

| Version and opcode | Action | Readback |
| --- | --- | --- |
| 01 06 | 00/01 disable/enable 100 Hz, 02/03 disable/enable 150 Hz | Requested and applied u8 masks, bits 0/1 for 100/150 Hz. Distinguish USB rate GET by length. |
| 01 0C / 02 0C | 00 electrodes, 01 internal short, 02 square wave on v2 only | Mode, result and cutoff u32. Results 0–5 confirmed, switching, busy, restored, recovery failed, unsupported. |
| 01 0B | 00 stop, 01 short, 02 double | Echo 7 B plus result, phase and highest ID u32. Query first, then increment per session and skip zero. |
| 01 10 / 01 11 | Wi-Fi or ESP-NOW cap (¼ dBm) / direct BLE index, 00 auto | Mode, readback and result, one byte each |

Wi-Fi and ESP-NOW manual caps accept decimal 8, 20, 28, 34, 44, 52, 56, 60, 66, 72 and 80. Zero readback means unknown. BLE actions 08–0F select 0, 3, 6, 9, 12, 15, 18 and 20 dBm. Readback indices 00–0E start at −24 dBm in 3 dB steps, 0F gives 20 dBm and FF means unknown. Values describe configuration only.

## 6 · Optional maintenance channel

NBO1 uses OTA-capable gateway stream 6 or BLE characteristic 06. See the separate [USB flashing guide](../sop/firmware_EN.md). Check update capability independently of acquisition.

```text
NBO1 01 opcode:u8 transfer_id:u16 offset:u32 length:u16 status:u8 ack_op:u8 crc32:u32 payload
```

Opcodes 1–5 are BEGIN, DATA, END, ABORT and ACK. BEGIN/END supply image size and image CRC32. DATA chunks span 1–1024 B over ESP-NOW or 1–224 B over BLE. Match ACK source, transfer ID, opcode and next offset. Status 0–5 means OK, bad state, offset, CRC, flash or image. Offline examples send no maintenance commands.

The header is 20 B. Set request status and ack_op to zero. Only DATA carries a payload, with the starting offset and CRC32 of that block. Other opcodes use zero length. BEGIN/END place image size in offset.
