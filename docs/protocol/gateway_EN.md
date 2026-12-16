# USB gateways · BLE and ESP-NOW

[简体中文](gateway.md) · **English**

[Protocols](README_EN.md) · [USB headers](usb_EN.md) · [Controls and maintenance](controls_EN.md)

![BLE / ESP-NOW](../assets/en/gateway.svg)

## 1 · Identification and sessions

Use 14 B NBC1 commands and 28 B NBU1 uplinks. Query dual-mode gateways on stream 4 at the zero address with `DGM1 + nonzero u32 token + u8 mode`, mode 0. The 10 B reply echoes eight bytes then mode and status, sourced from the gateway STA. Modes 1/2 select BLE/ESP-NOW. Only send a nonzero mode to the verified gateway STA for an intentional change. Status 0/1/2 means success/busy/save failed. Recheck after restart. Older gateways may not respond.

1. Parse stream 4 diagnostics. Standard 64 B reports start with version 1 and source 1 for band or 2 for gateway. List only nonzero band sources. Do not select a transport by VID/PID, port number or a single diagnostic alone.
2. Send stream 7 `01 01` to the band every second for a 3 s lease. Release with `01 02`. Use the band BLE address for BLE and its STA address for ESP-NOW. Clear fragments, subscriptions, pending requests and clocks on exit.
3. Accept data only from claimed peers. NBU1 offset 12 carries a radio or forwarding sequence. Use the inner EMG sample and IMU packet sequences for gaps. The gateway microseconds at offset 18 do not represent host time.

| stream | Role and direction |
| --- | --- |
| 1 / 2 | Band to host EMG / IMU, decode by inner format. |
| 3 | Bidirectional clock exchange. Host supplies t1 and t2. |
| 4 | Diagnostics and capabilities. Distinguish ASCII magic from binary diagnostics first. |
| 5 / 6 / 7 | EMG NACK on ESP-NOW only / optional NBO1 / claim and release. |
| 8 / 9 | ESP-NOW channel transaction / survey. |
| 11 / 12 | EMG rate / filter and supported control extensions. |
| 13 / 14 | Read hand / full code. Send a 4 B token. Replies are 12 / 14 B. |

## 2 · BLE Dongle

After claim the gateway connects and subscribes to GATT. Standard EMG uplink uses ER v3. Twenty-sample IMU groups expand to 755/761 B v6/v7. Legacy short v3/v5 groups are padded to 295/301 B. Route `W3N1` variants as encapsulated notifications separately from ER. BLE has no EMG NACK.

| Stream 4 payload | Request and reply |
| --- | --- |
| BLP1 | 21 B, zero destination. Magic, u32 token, operation 0 read or 1 write, expected gateway MAC and band BLE address. Reply replaces operation with status and returns actual addresses. Codes 0–4 are success, arguments, identity, claimed and save failure. Stop capture before changing persistent pairing. |
| BLEI / BLI1 | Send BLEI + u32 token to the claimed band. Expect BLI1 + token + 48 B INFO. A 40 B IMF1 fragment report may arrive first. |
| BLO1 | Magic + u32 token. Reply adds status u8, version u8 and maximum block u16. Status 0 waiting, 1 OTA ready, 2 unavailable. |

## 3 · ESP-NOW

The gateway handles radio traffic. Discovery uses 8 B `NBH1 01 00 00 00`. Both directions use `NBR1 + 01 + stream:u8 + radio_seq:u16 + tx_us:u32 + length:u16 + payload`. Require 1–1408 payload bytes and exactly 14 + length total. Check inner integrity since the envelope lacks a CRC. Radio metadata supplies the address. This is separate from Wi-Fi UDP discovery.

Diagnostics offsets 2–5 and 6–9 are RSSI and noise as last/min/mean/max i8. Offset 10 gives channel and 12 gives u32 sample count. Band offsets 16/20/24/28 are u32 EMG successes/failures and IMU successes/failures. Gateway offsets 24/28 instead give current and peak queue depth. Dispatch extended reports by actual length.

Stream 8 requests use `<BBHH>` version 1, channel 1/6/11, delay 250–2000 ms, token. Replies use `<BBBBH>` version 1, status, target, attempts, token. Status 0 means committed only, 1 success, 2–5 rejected, ACK timeout, apply failure or target timeout. Stream 9 survey status uses `<6B3H>` version, phase, reason, current and suggested channels, reserved, current and suggested scores, token.

## 4 · Tracing gaps

Check source and length first. Fields below are listed in offset order as little-endian u32 unless indicated. Subtract cumulative counters within a boot. Use gateway window peaks directly. Mark unavailable counters as unknown.

| Source and offset | Fields in order |
| --- | --- |
| Gateway 24–47 | When bit 6 at offset 11 is set, read queue depth, peak, max wait µs, USB writes, max write µs and writes taking ≥10 ms. |
| Gateway 48–63 | Valid packets, invalid packets, receive queue drops and USB drops. |
| Band 32–47 | Send API errors, callback failures, timeouts and local rejections. |
| Band 64–103 | Flags, DRDY interrupts, hardware count, consumed, skipped, crossed, read failures, EMG queue drops, peak and freshness drops. Flag bits 0 and 1 indicate available and comparable hardware counts. |
| Band 104–135 | A and B status errors, IMU samples, timer ticks, merged ticks, read failures, queue drops and peak. |
| Band 136–167 | Filter and send queue drops, pending samples, copies sent and suppressed, retransmissions sent and suppressed, longest send µs. |
| Band 168–207 | Send lock and callback waits each use `<IQI>` for count, total µs and max µs, followed by single and split batch counts. |

BLE Dongle does not supply these band hardware counters. The nine u32 fields after IMF1 are request ID, epoch, completed IMU groups, F3 groups, IMU notifications, bytes, errors, discarded partial groups and pending bytes. Reset on epoch change. For control only, stream 7 `01 03` defers BLE subscriptions until `01 01`. Stream 11 one-byte status 0 means write accepted, 1 missing characteristic, 2 forwarding failure and 4 busy. Read again after writing.
