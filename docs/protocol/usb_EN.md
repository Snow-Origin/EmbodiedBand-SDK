# Native wired USB protocol

[简体中文](usb.md) · **English**

[Protocol index](README_EN.md) · [Python decoder](../../sdk/python/src/embodiedband/usb.py) · [Test vectors](../../samples/README_EN.md)

Connect the band directly using a USB-C data cable. Open its serial port at 115200, 8N1. Offsets start at zero. Multi-byte fields use little-endian order unless stated otherwise. There is no alignment padding.

## 1. Start and end a session

![Host probes, claims, renews and releases a band while receiving EMG and IMU](../assets/en/usb-session.svg)

1. Send an empty `NBC1` stream 4 probe to the zero address. Full bytes are `4E 42 43 31 01 04 00 00 00 00 00 00 00 00`.
2. Wait for an `NBU1` stream 4 diagnostic payload of 64 bytes beginning `01 01`. Save the six-byte source address from the header. Address subsequent commands to this band and filter incoming data by source.
3. Send stream 7 `01 01` (CLAIM). A valid probe can open the session. A successful claim triggers connection feedback. CLAIM and RELEASE have no separate acknowledgement.
4. Keep valid downlink intervals below seven seconds. The SDK sends an addressed empty stream 4 query about every four seconds. Keep draining the reader and avoid blocking the loop.
5. Send stream 7 `01 02` (RELEASE) before closing. On reconnect, probe again and clear buffered data, sequence and timing state.

## 2. Headers

![Uplink NBU1 and downlink NBC1 byte offsets](../assets/en/usb-frames.svg)

Use the labeled offsets. Box widths are illustrative.

| Offset | Uplink NBU1, 28 B | Downlink NBC1, 14 B |
| --- | --- | --- |
| 0–3 | ASCII NBU1 | ASCII NBC1 |
| 4 | Version 1 | Version 1 |
| 5 | Stream u8 | Stream u8 |
| 6–11 | Source, original byte order | Target, all zero only for the initial probe |
| 12–13 | Shared transport sequence u16 | Payload length u16, max 1044 B |
| 14–17 | Low 32 bits of device submission time, µs | Payload starts at 14 |
| 18–25 | USB framing time u64, µs | — |
| 26–27 | Payload length u16, max 1408 B | — |
| 28 onward | Uplink payload | — |

Streams 1 and 2 carry EMG and IMU, 3 clock exchange, 4 diagnostics, 5 retransmission requests, 7 claim or release and 10 wired control. The SDK receives 1 and 2, manages sessions with 4 and 7 and optionally uses 3 and read-only queries on 10. It does not request retransmission or change device configuration.

One read may return part of a frame or several frames. Find `NBU1`, wait for 28 bytes and check version, stream and length. Accumulate `28 + payload_len` bytes before decoding. Resume one byte after a rejected candidate's start. When no marker is found retain up to three trailing bytes.

## 3. EMG payload

**R6F2** contains the four-byte ASCII marker, a 10–904 byte compact block and a little-endian u32 CRC32. Compute `zlib.crc32(block)` over the compact block alone. Each block represents 16 instants of 16 channels.

| Block offset | Field |
| --- | --- |
| 0 | Flags. Bit 0 Rice coding, bit 1 time compression, bits 2–3 status mode, bit 4 default status. Upper three bits zero |
| 1 | Count 16 |
| 2–3 | First sample sequence u16 |
| 4–7 | First time u32, µs |
| 8–9 | Spatial transform mask u16, least significant bit for CH1 |
| 10 onward | Timing, status and channel samples |

- The remaining 15 times are strictly increasing u16 offsets from the first. With compression, read a u16 base and 15 ULEB128 values. ZigZag-decode each and add the base to recover consecutive increments.
- With bit 4 set, status is omitted. Restore each of two triples to `C0 00 00` and require mode 0. Otherwise mode 0 stores six bytes per point, mode 1 shares six bytes, mode 2 stores an initial status plus a change bitmap and new statuses, and mode 3 uses a dictionary with least-significant-bit-first indices.
- Uncompressed values are 16 big-endian signed 24-bit integers per point. Rice mode starts with 16 parameter bytes. The upper three bits give prediction order 0–2 and the lower five give k. For each channel read the zero run, terminating one and k remainder bits least-significant bit first. Undo ZigZag. Restore seeds directly, then predict zero, the last value, or twice the last minus the preceding value.
- Reverse the transform in time and channel order. Predict `floor((3 × previous value for this channel + 2) / 4)`. For a set mask bit, add the left neighbor's error before adding the predictor. Wrap each addition to signed 24 bits. Initial history and the first column's left error are zero. See the [reference implementation](../../sdk/python/src/embodiedband/_emg.py).

**Raw v2 fallback** may combine 64-byte frames. Each starts `AA 02`. Offsets 2, 4 and 8 hold sequence u16, time u32 and constant 2. Offsets 9 and 36 start 27-byte groups of three status bytes and eight big-endian signed 24-bit values. The last byte is `55`.

## 4. IMU payload

The marker is `BB <version> 20`. Offsets 3, 5 and 9 hold group sequence u16, first time u32 and point count N (1–24). Header size H is 14 for even versions and 20 for odd versions.

| Version | Following H bytes of header |
| --- | --- |
| v6 / v7 | S × 20 B axis slots, S × 8 B quaternion slots, S × 9 B timing slots and `55`. On USB, S = max(10, N). |
| v8 / v9 | Content length u16, grouped values, N × 9 B timing slots, `55` and CRC32 |
| v10 / v11 | Content length u16, value length u16, grouped values, compressed timing, `55` and CRC32 |

Compressed packet size is H + content length + 7. CRC32 covers `BB` through `55` inclusive. Return only the first N samples. Each axis slot starts with nine i16 values and ends with two auxiliary bytes. Timing slots hold six-axis time u32, magnetic time u32 and flags u8. The first six-axis time must equal the header time.

Grouped encoding uses 16 columns with nine axes, two auxiliaries, four Q15 components and a zero column. For v10/v11, successive low-to-high two-bit control fields select encoding for six-axis time, magnetic time and flags. Time modes include raw, delta and second-order delta. Flags can be per point, constant or run-length coded. [IMU decoder](../../sdk/python/src/embodiedband/_imu.py)

## 5. Device queries

Send `01 01` on stream 10 to the confirmed address. The 69-byte status has flags at offset 2. Bits 1, 2 and 3 indicate EMG ready, motion initialized and VBUS present. Offset 3 holds i32 millivolts. The 32-byte firmware version starts at 37.

Status offset 7 contains the 17-byte serial field. Offset 24 holds 13 bytes of factory MAC text. Preserve leading zeros in 11-digit and legacy 10-digit XJ002 serials. Check prefix 02, week 01–53 and a nonzero counter. Do not bind missing or unverified numbers. Status bit 7 indicates a stored code. Firmware can derive a code from a legacy ID.

First send `01 0F` plus a nonzero random four-byte token. The 16-byte stream 10 reply contains the six echoed bytes, version 02, ID, little-endian u16 code and six-byte factory address. Left pairs 3 with `0x001C` and right pairs 4 with `0x0089`. Unassigned (0) and invalid (255) both carry a zero code.

After about 650 ms without a matching response, try `01 0D` with the token. The seven-byte reply ends in a legacy ID. Verify the source and all six echoed bytes. Reject conflicting addresses or codes and never guess from serial port order.

IMU offset 10 holds u16 millivolts. In a 20-byte header, offset 14 holds u16 state of charge in tenths of a percent. `FFFF` means unavailable. The SDK accepts charge values from 0 to 1000 with valid voltage. An absent percentage remains unknown.

## 6. Clock exchange

With `band.stream(sync=True)` the host responds to device requests on stream 3. Each three-byte marker is followed by sequence u16 and little-endian i64 microsecond values.

| Direction | Marker and total size | Fields |
| --- | --- | --- |
| Band → PC | `DD 01 40`, 13 B | Device send time t0 |
| PC → band | `DD 01 41`, 29 B | Echoed t0, host receive processing t1 and response t2 |
| Band → PC | `DD 01 42`, 37 B | Device receive time t3, estimated offset, round-trip delay and t3 plus offset |

Check the source, sequence, response window and time relationships. The two bands share a system time anchor advanced with a monotonic clock. Extend each 32-bit sample time around the latest valid t3 and apply the offset. Limit each offset adjustment to 10% of the interval between samples in the same stream.

Host delays and asymmetric transport affect accuracy. Keep device time but leave alignment blank if no mapping exists, the result is over three seconds old, the sample is more than four seconds from the reference or timestamps run backward.

## 7. Extended control and provisioning

Use directed stream 10. Status bits 0, 4, 5 and 6 indicate temporary wired operation, persistent startup mode support, XJ002 11-digit serial support and IMU rate control. See [shared commands](controls_EN.md) for stream 5 NACK and stream 10 rate, filter and diagnostic controls.

| Request | Reply and effects |
| --- | --- |
| `01 02` | Exit temporary wired mode, echo then reboot. Use stream 7 RELEASE to end acquisition. |
| `01 03` | Reply appends mode. 0 Wi-Fi, 1 ESP-NOW, 2 BLE, 3 USB. Sending a mode with USB power saves and reboots. Recheck identity and mode. |
| `01 04` + credentials | Requires verified identity and continuous USB power. Reboots for network verification on acceptance. |
| `01 05` | Persistent USB reply `01 05 result:u8 request:u32` |
| `01 08 T:u32` | Echo 6 B then one byte each for status, CC and VBUS. Status 0 means success, 1 failure. |

The credential body is `01 request:u32 ssid_len:u8 password_len:u8 SSID password`. SSID is 1–32 bytes without NUL. Use length zero for open networks or 8–63 printable ASCII characters for WPA2. After BLE pairing write this body to 07 without the USB prefix and read `01 STA:6 result:u8 request:u32`. Match request ID. Results 0–5 mean absent, pending, saved, connection failed, save failed or power interrupted. Keep credentials out of logs.

After a switch to Wi-Fi, the same band may expose the serial text console. Terminate this query with LF. Use eight hex digits each for token and request and twelve uppercase hex digits for factory_mac. Check the echoed token and identity and require SAVED for success.

```text
rf wifi-result <token> <factory_mac> <request>
R6RF1 <token> <status> <boot> <factory_mac> <sn> <active> <delivery> <ble_mac> <sta_mac> <trial>
```

## 8. Optional HID envelope

This R6 HID extension only applies to builds that explicitly enable it. The SDK defaults to CDC. A 64 B input report carries `seq:u16 index:u8 flags:u8 data`. Keep the same sequence and increment indices from 0. Bit 7 marks the final fragment and bits 0–6 give 0–60 valid bytes. Assemble at most 24 fragments into one NBU1 of up to 1436 B. Output carries a one-byte length, complete NBC1 and zero padding. Exclude the OS report-ID placeholder zero from the payload.
