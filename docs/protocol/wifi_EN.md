# Wi-Fi live and batch capture

[简体中文](wifi.md) · **English**

[Protocols](README_EN.md) · [Shared controls](controls_EN.md) · [Gateways](gateway_EN.md)

![Wi-Fi UDP](../assets/en/wifi.svg)

## 1 · Discovery and lease

Bind host UDP 3399, 3333, 3334 and 3340 first. Unclaimed bands broadcast ASCII `EMG_DEVICE_V2|020000000001` about every 200 ms with a 12-digit uppercase STA MAC. Reply only to the selected sender IP and port with exactly `EMG_HOST_V1`, without newline or NUL. Legacy `EMG_DISCOVER_V1` lacks a MAC and cannot identify two hands.

The first valid reply selects the owner IP. Respond to renewal announcements starting about 4 s after the last valid reply. A 5 s lease has a 1 s grace period. Discovery reopens at 6 s without renewal. Stop replying to release. Reset reorder windows, tokens and clocks on reconnect.

## 2 · Live data

| Port and direction | Payload |
| --- | --- |
| UDP 3333 → PC | EMG normally uses 22-sample ER v3. Delayed copies are possible. Also accept BP1 or aggregated 64 B v2 frames. |
| UDP 3334 → PC | 20-sample IMU. With gauge use v11 → v9 → v7, otherwise v10 → v8 → v6. Read the actual header. |
| UDP 3340 ↔ PC | 13 B request, 29 B host response, 37 B result. Reply to the sender endpoint without USB framing. |
| PC → UDP 3335 | EMG NACK, identity and filter commands. Match source, token and length. |

Validate each datagram. Deduplicate by device, stream, sequence and sample time. Reorder EMG within 200 samples. Request at most the most recent 200 missing samples from a 256-sample cache of about 100 ms. Retransmissions return on 3333. Track IMU separately. C callbacks emit arrival order. The application owns reordering and retries.

On legacy TCP builds the band connects to host 3333 and 3334. Buffer each socket separately, reading whole frames. Legacy EMG uses 64 B and IMU v2/v3/v4/v5 use 291/295/297/301 B. Drop partial frames on disconnect. Ownership persists for about 5 s after both close. Current C and Python IMU decoders cover v6–v11 only.

## 3 · Flash batches

For batch-capable firmware, connect to band TCP 3341 after claiming. Commands are four ASCII bytes. Read `R6BS + u32 length + body` in a loop, with a bounded allocation. Zero length ends the current block read.

| Request | Handling |
| --- | --- |
| STAT | Check JSON STA MAC, mode, ready, backlog, capacity, windows and revision. |
| BAT1 / LIVE | Enter batching / resume live and seal the tail. Recheck STAT. |
| NEXT / ACK1 | Block ID u64, records CRC32 u32, then records. Each record is stream u8, length u16, encoded data. Append block ID u64 to ACK1 only after durable storage. |
| NXT4 / ACK4 | With tcp_ack_window=4 read up to four blocks. Acknowledge the final ID after committing the group. |
| STR1 / CACK | When tcp_stream_window=16 and ready, stream blocks. Append the last contiguous committed ID u64 for this connection to CACK. |

UDP 3341 variant uses `<4sI6sII>` command, request ID, STA address, lease generation and mode revision. Start STAT with the last two zero, then use returned lease and rev. Replies start with `R6BU + request ID`. NEXT returns empty or `<QII>` ID, CRC and length. GET1 appends `<QB>` ID and zero-based index. Replies carry that prefix and up to 1024 B. On lost ACK deduplicate by device and block ID. Never confirm conflicting content, failed CRC or failed persistence.

## 4 · PSRAM minute upload extension

Capable bands listen on UDP 37682. Default fields are u32 LE. Magic `0x684D5531` starts each packet and a CRC32 covers all preceding bytes. The 32 B control is magic, operation, token, request ID, STA address 6 B, six zero bytes and CRC. Operations 3/4/5 attach or query, select live or select batch. Start with token zero and use the latest response token.

The 64 B status is magic, 0, token, session, capacity, batch flag, sealed count, acknowledged count, confirmed offset, write end, readable end, sent end, error count, round start, request ID and CRC. Data is magic, round, session, offset, round end, up to 1344 B of records and CRC. After contiguous persistence send magic, 2, token, session, committed end, retry base, 32-bit retry mask and CRC. Each bit spans 1344 B. Unconfirmed RAM data is volatile.
