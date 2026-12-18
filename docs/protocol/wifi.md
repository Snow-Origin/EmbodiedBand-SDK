# Wi-Fi live and batch capture

**English** · [简体中文](#简体中文)

[Protocols](README.md) · [Shared controls](controls.md) · [Gateways](gateway.md)

![Wi-Fi UDP](../assets/en/wifi.svg)

## 1 · Discovery and lease

Bind host UDP 3399, 3333, 3334 and 3340 first. Unclaimed bands broadcast ASCII `EMG_DEVICE_V2|020000000001` about every 200 ms with a 12-digit uppercase STA MAC. Reply only to the selected sender IP and port with exactly `EMG_HOST_V1`, without newline or NUL. Legacy `EMG_DISCOVER_V1` lacks a MAC and cannot identify two hands.

The first valid reply selects the owner IP. Respond to renewal announcements starting about 4 s after the last valid reply. A 5 s lease has a 1 s grace period. Discovery reopens at 6 s without renewal. Stop replying to release. Reset reorder windows, tokens and clocks on reconnect.

## 2 · Live data

| Port and direction | Payload |
| --- | --- |
| UDP 3333 → PC | EMG normally uses 22-sample ER v3. Delayed copies are possible. Also accept BP1 or aggregated 64 B v2 frames. |
| UDP 3334 → PC | IMU, normally 20 samples. With gauge use v11 → v9 → v7, otherwise v10 → v8 → v6. Read the actual count. Range replay may use `IR 01`. |
| UDP 3340 ↔ PC | PTP reports below or legacy 13 B request, 29 B host response, 37 B result. Reply to the sender endpoint without USB framing. |
| PC → UDP 3335 | EMG/IMU NACK, IMUB, identity and filter commands. Match source, token and length. |

### Clock source and validity

On 0.3.10, the band can use one PTPv2 grandmaster on the LAN, domain 0, UDP/IPv4 E2E, ports 319/320. Allow multicast to 224.0.1.129. Delay requests prefer unicast with multicast fallback. The SDK only receives the resulting UTC mapping. The default firmware continues the legacy exchange when no master is available before lock. After lock, loss of PTP invalidates time until reacquisition or a new lease.

Only accept 37-byte reports from the selected band on UDP 3340. No reply. Layout `DD 01 type seq:u16 ref_dev_us:i64 offset_us:i64 rtt_us:i64 utc_us:i64`, little-endian. Require `utc_us = ref_dev_us + offset_us` and increasing device references and sequence numbers (u16 wrap). See [synthetic packets](../../samples/protocol.json).

| Type | Source | Acceptance |
| --- | --- | --- |
| 42 | legacy | Match the outstanding exchange with the recording host. |
| 43 | ptp | UTC mapping, RTT 0–40,000 µs. Never reinterpret a high RTT as holdover. |
| 44 | ptp_holdover | Prediction only, RTT above 40,000 and at most 120,000 µs. Require continuous PTP, a measurement ≤12 ms within 5 s and offset drift ≤100 ppm plus 1 µs rounding. |

PTP expires at 3 s by arrival age or device time. EMG and IMU share a correction limited to 1 µs per 2,000 µs. Python retains up to 512 anchors over 12 s. Only a known gap can use an extra 8 s of delivery time. Use the reference already available for that sample, never a future reference. Avoid comparing legacy host time with PTP UTC. Verify both bands share a master and independently synchronize any camera host.

### Recovery and packet size

Send `EE 01 type first:u16 last:u16 55` to UDP 3335. Endpoints are inclusive, modulo 65536. Only the current owner can request live data. The 8 s cache is an upper bound. Misses have no reply. For example, the 1,024 EMG blocks at 22 samples each cover about 5.63 s at 4 kSPS.

- **01** requests up to 200 EMG samples. Split larger gaps newest first. UDP 3333 may return whole encoded blocks overlapping received samples, or raw frames on Flash builds. Deduplicate before delivery.
- **02** requests one IMU packet with equal endpoints. **04** requests 1–4 consecutive packets. UDP 3334 returns a normal packet for 02. For 04, parse `49 52 01` followed by repeated `length:u16 + original packet`. Validate every length, inner packet and consecutive sequence before delivery. A shorter contiguous prefix is valid.
- **IMUB** selects 5 or 20 samples on live 200 Hz Wi-Fi for this lease only. Send ASCII `IMUB`, `01`, `05` or `14` (hex), then the six STA bytes. Check subsequent header counts. Compressed packets encode the real count. Five-sample raw v6/v7 packets pad each array to ten slots. High-rate, batch and ESP-NOW stay at 20.

Python reorders up to 16,384 EMG points and 512 IMU packets separately, waiting up to 8 s at a gap. Ending the stream flushes pending data with gaps marked. C callbacks follow arrival order. The application controls retries and reordering.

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

Live and minute modes share PSRAM pages. Finish storing and acknowledging the sealed tail after returning to live mode.

The 64 B status is magic, 0, token, session, capacity, batch flag, sealed count, acknowledged count, confirmed offset, write end, readable end, sent end, error count, round start, request ID and CRC. Data is magic, round, session, offset, round end, up to 1344 B of records and CRC. After contiguous persistence send magic, 2, token, session, committed end, retry base, 32-bit retry mask and CRC. Each bit spans 1344 B. Unconfirmed RAM data is volatile.

---

## 简体中文

[English](#wi-fi-live-and-batch-capture) · **普通 Wi-Fi 实时与间歇上传**

[协议索引](README_ZH.md) · [共享控制](controls.md#简体中文) · [专用网关](gateway.md#简体中文)

![Wi-Fi UDP](../assets/wifi.svg)

### 1 · 发现与租约

主机先绑定 UDP 3399、3333、3334、3340。腕带待认领时约每 200 ms 广播 ASCII `EMG_DEVICE_V2|020000000001`，末尾是 12 位大写 STA MAC。只对用户选定的目标向公告源 IP 和源端口单播 `EMG_HOST_V1`，不得追加换行或 NUL。旧版 `EMG_DISCOVER_V1` 没有 MAC，不用于自动区分双手。

首个有效应答的源 IP 获得租约。最后一次有效应答起约 4 秒开始续租，主机继续响应目标公告。5 秒租约后还有 1 秒宽限，满 6 秒未续租恢复竞争发现。退出停止应答，重连清除旧重排窗口、请求号和时钟。

### 2 · 实时数据

| 端口与方向 | 有效载荷 |
| --- | --- |
| UDP 3333 → PC | EMG 通常为 ER v3，每批 22 点，可有延迟副本。兼容 BP1 和 64 B v2 聚合。 |
| UDP 3334 → PC | IMU 默认 20 点。带电量时 v11 → v9 → v7，无电量时 v10 → v8 → v6。按实际包头读取点数，范围补包可能带 `IR 01`。 |
| UDP 3340 ↔ PC | PTP 映射或兼容模式的 13 B 请求、29 B 主机响应、37 B 结果。回复来源端点，不套 USB 帧头。 |
| PC → UDP 3335 | EMG / IMU NACK、IMUB、身份查询、滤波等控制。按来源、请求号、报文长度区分。 |

#### 时钟来源与有效期

0.3.10 腕带支持局域网单主钟 PTPv2，默认 domain 0，UDP/IPv4 E2E，端口 319、320，需允许组播 224.0.1.129。测距优先单播，失败可回退组播。SDK 接收腕带上报的 UTC 映射。默认构建在首次锁定前找不到主钟时沿用兼容对时，锁定后同一租约失锁不回退，等待重新建锁。

UDP 3340 仅接收已认领腕带的 37 字节结果。小端布局为 `DD 01 type seq:u16 ref_dev_us:i64 offset_us:i64 rtt_us:i64 utc_us:i64`。校验末字段等于参考时间加偏移，PTP 参考时间和序号须向前推进，序号允许 u16 回绕。结果无须回复。见[合成报文](../../samples/protocol.json)。

| 类型（十六进制） | sync_source | 校验规则 |
| --- | --- | --- |
| 42 | legacy | 匹配本轮请求，使用采集主机时钟。 |
| 43 | ptp | UTC 映射，RTT 为 0–40000 µs。高延迟的旧版 43 不能当作守时。 |
| 44 | ptp_holdover | 短时预测，40000 < RTT ≤ 120000 µs。仅接受连续 PTP，近 5 秒内须有 RTT ≤ 12 ms 的优质测距，偏移变化限 100 ppm 加 1 µs 取整余量。 |

PTP 按主机接收时间和设备采样时间检查，任一达到 3 秒即过期。双流共用偏移，每 2000 µs 最多校正 1 µs。Python 保留近 12 秒内最多 512 条映射。仅已确认缺口的补包可额外等待 8 秒，按原采样时刻查历史，禁止用未来映射倒推。不要混用主机兼容时间与 PTP UTC。双腕须确认主钟相同，相机主机另行对齐。

#### 补传和组包

当前租约持有者向 UDP 3335 发送 `EE 01 type first:u16 last:u16 55`，含首尾，允许 16 位回绕。实时缓存上限 8 秒，未命中不回复。容量也会限制覆盖时长，例如每块 22 点、1024 块在 4 kSPS 下约覆盖 5.63 秒。

- **01** 每次最多请求 200 个 EMG 点，大缺口从近到远分段。分钟配置可从 UDP 3333 返回完整编码块，Flash 配置返回原始帧。交付前去除重叠部分。
- **02** 请求一个 IMU 包，首尾序号相同。**04** 请求连续 1–4 包。UDP 3334 对 02 返回原包，对 04 返回 `49 52 01` 后重复的 `长度:u16 + 原包`，允许只返回连续前缀。交付前检查全部长度、内包和序号连续性。
- **IMUB** 仅对当前租约的普通 Wi-Fi 实时 200 Hz 生效。发 ASCII `IMUB`、版本 `01`、点数 `05` 或 `14`（十六进制）及六字节 STA 地址，以后续包头点数确认。压缩包按实际点数编码，五点原码 v6/v7 各数组补齐十槽。高频档、间歇上传和 ESP-NOW 仍为 20 点。

Python 分别重排最多 16384 个 EMG 点和 512 个 IMU 包。遇缺口最多等待 8 秒，结束时排空缓存并标记未恢复的缺口。C 回调按到达顺序交付，重排与重试由应用负责。

兼容 TCP 构建中，腕带主动连接主机 3333 和 3334。每路独立缓冲并循环读取完整帧，旧 EMG 为 64 B，旧 IMU v2/v3/v4/v5 分别为 291/295/297/301 B。断开丢弃半帧。两路断开后保留原主机约 5 秒。当前 C 与 Python IMU 解码入口仅覆盖 v6–v11。

### 3 · Flash 批传

仅适用于支持批传的构建。取得租约后连接腕带 TCP 3341。命令为四字节 ASCII，回包为 `R6BS + u32 长度 + 正文`。按长度循环读取，限制分配尺寸，零长度表示本轮无新块。

| 请求 | 处理 |
| --- | --- |
| STAT | JSON 核对 STA MAC、模式、ready、积压、容量、窗口能力及版本。 |
| BAT1 / LIVE | 切入间歇记录 / 恢复实时并封尾。用 STAT 复查。 |
| NEXT / ACK1 | 块号 u64、记录区 CRC32 u32、记录区。每条记录为流号 u8、长度 u16、编码数据。完整持久化后 ACK1 追加块号 u64。 |
| NXT4 / ACK4 | tcp_ack_window=4 时每组最多四块，提交整组后确认末块号。 |
| STR1 / CACK | tcp_stream_window=16 且 ready 时可连续读。CACK 追加本连接已持久化连续前缀的末块号 u64。 |

UDP 3341 变体使用 `<4sI6sII>` 命令、请求号、STA 地址、租约代次、模式版本。首次 STAT 后两项为零，后续按返回的 lease 和 rev 填写。回复以 `R6BU + 请求号` 开始。NEXT 返回空或 `<QII>` 块号、CRC、总长。GET1 追加 `<QB>` 块号、从零开始的片号，响应带相同前缀，每片最多 1024 B。确认丢失时按设备和块号去重。同号异内容、校验失败或落盘失败均停止确认。

### 4 · PSRAM 分钟上传扩展

支持该模式的腕带监听 UDP 37682。字段默认 u32 LE，魔数 `0x684D5531`，末尾 CRC32 覆盖此前所有字节。控制 32 B 为魔数、操作、令牌、请求号、STA 地址 6 B、补零 6 B、CRC。操作 3 接入查询，4 实时，5 间歇。首查令牌可为零，随后使用最新回执令牌。

实时和分钟模式共享 PSRAM 页池。切回实时后仍需完成尾批落盘和确认。

64 B 状态按序为魔数、0、令牌、会话、容量、间歇标志、封存轮数、确认轮数、确认偏移、写末端、可读末端、发送末端、异常数、当前轮起点、请求号、CRC。数据为魔数、轮号、会话、偏移、轮末端、最多 1344 B 记录和 CRC。连续落盘后发送魔数、2、令牌、会话、落盘末端、补片起点、32 位补片掩码、CRC。每位跨 1344 B。断电会丢失未确认的 RAM 数据。
