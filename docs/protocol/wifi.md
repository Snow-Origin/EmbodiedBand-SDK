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

---

## 简体中文

[English](#wi-fi-live-and-batch-capture) · **普通 Wi-Fi 实时与间歇上传**

[协议索引](README.md#简体中文) · [共享控制](controls.md#简体中文) · [专用网关](gateway.md#简体中文)

![Wi-Fi UDP](../assets/wifi.svg)

### 1 · 发现与租约

主机先绑定 UDP 3399、3333、3334、3340。腕带待认领时约每 200 ms 广播 ASCII `EMG_DEVICE_V2|020000000001`，末尾是 12 位大写 STA MAC。只对用户选定的目标向公告源 IP 和源端口单播 `EMG_HOST_V1`，不得追加换行或 NUL。旧版 `EMG_DISCOVER_V1` 没有 MAC，不用于自动区分双手。

首个有效应答的源 IP 获得租约。最后一次有效应答起约 4 秒开始续租，主机继续响应目标公告。5 秒租约后还有 1 秒宽限，满 6 秒未续租恢复竞争发现。退出停止应答，重连清除旧重排窗口、请求号和时钟。

### 2 · 实时数据

| 端口与方向 | 有效载荷 |
| --- | --- |
| UDP 3333 → PC | EMG 通常为 ER v3，每批 22 点，可有延迟副本。兼容 BP1 和 64 B v2 聚合。 |
| UDP 3334 → PC | 20 点 IMU。带电量时 v11 → v9 → v7，无电量时 v10 → v8 → v6。按实际包头选择。 |
| UDP 3340 ↔ PC | 13 B 请求、29 B 主机响应、37 B 结果。回复来源端点，不套 USB 帧头。 |
| PC → UDP 3335 | EMG NACK、身份查询、滤波等控制。按来源、请求号、报文长度区分。 |

每个数据报独立校验。按设备、流、序号和采样时间去重，EMG 使用 200 点重排窗口。缺口可请求最近 200 点，缓存最多 256 点、约 100 ms，补回的数据仍走 3333。IMU 单独统计。C 示例的回调按到达顺序触发，应用自行维护重排和补发。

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

64 B 状态按序为魔数、0、令牌、会话、容量、间歇标志、封存轮数、确认轮数、确认偏移、写末端、可读末端、发送末端、异常数、当前轮起点、请求号、CRC。数据为魔数、轮号、会话、偏移、轮末端、最多 1344 B 记录和 CRC。连续落盘后发送魔数、2、令牌、会话、落盘末端、补片起点、32 位补片掩码、CRC。每位跨 1344 B。断电会丢失未确认的 RAM 数据。
