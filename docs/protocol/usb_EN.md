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

Query hand identity with `01 0D` and a nonzero random four-byte token. Accept a seven-byte response only from the same address with all six request bytes echoed. The last byte is 3 for left, 4 for right or 0 for unassigned. Reject other values for automatic pairing.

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
