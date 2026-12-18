# Native wired USB protocol

**English** · [简体中文](#简体中文)

[Protocol index](README.md) · [Python decoder](../../sdk/python/src/embodiedband/usb.py) · [Test vectors](../../samples/README.md)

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

Use directed stream 10. Status bits 0, 4, 5 and 6 indicate temporary wired operation, persistent startup mode support, XJ002 11-digit serial support and IMU rate control. See [shared commands](controls.md) for stream 5 NACK and stream 10 rate, filter and diagnostic controls.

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

On compatible builds, charging standby accepts directed stream 10 status and mode queries only, plus supported orientation (`01 08` with a four-byte request ID) and U8 maintenance. Broadcast discovery and capture remain off. U8 `01 10` queries with a nonzero u32 request ID. `01 11` adds the 64-byte lowercase ASCII digest. Replies echo six bytes, the embedded digest and ASCII status. Use a fresh ID per request. Only attempt a single authorized write after `READY`. Never retry an uncertain write. Firmware 0.3.7 lacks these U8 operations.

## 8. Optional HID envelope

This R6 HID extension only applies to builds that explicitly enable it. The SDK defaults to CDC. A 64 B input report carries `seq:u16 index:u8 flags:u8 data`. Keep the same sequence and increment indices from 0. Bit 7 marks the final fragment and bits 0–6 give 0–60 valid bytes. Assemble at most 24 fragments into one NBU1 of up to 1436 B. Output carries a one-byte length, complete NBC1 and zero padding. Exclude the OS report-ID placeholder zero from the payload.

---

## 简体中文

[English](#native-wired-usb-protocol) · **原生 USB 有线协议**

[协议索引](README_ZH.md) · [解码示例](../../sdk/python/src/embodiedband/usb.py) · [测试向量](../../samples/README_ZH.md)

使用 Type-C 数据线将腕带直接接入电脑，按 115200、8N1 打开对应串口。以下偏移从 0 起，多字节字段默认小端，无结构体对齐填充。

### 1. 建立和结束会话

![电脑探测并认领腕带，腕带持续上报 EMG 和 IMU，电脑定向续租并在结束时释放设备](../assets/usb-session.svg)

1. 发送零地址、空负载的 `NBC1` 流 4 探测帧。完整十六进制为 `4E 42 43 31 01 04 00 00 00 00 00 00 00 00`。
2. 等待 `NBU1` 流 4 的 64 字节诊断负载，前两字节应为 `01 01`。记下帧头中的 6 字节源地址。后续下行使用该地址，只处理此设备的数据。
3. 向同一腕带发送流 7 的 `01 01`（CLAIM）。有效探测可开启会话，认领成功会触发连接提示。CLAIM 和 RELEASE 无单独回执。
4. 会话中保持有效下行间隔小于 7 秒。SDK 每约 4 秒发送一次定向流 4 空负载查询。持续读取，避免在数据循环中做长时间阻塞操作。
5. 退出时发送流 7 的 `01 02`（RELEASE）再关闭串口。重连必须重新探测并清除旧缓冲、序号和时间状态。

### 2. 帧头

![NBU1 上行帧头长 28 字节，NBC1 下行帧头长 14 字节，图下方数字为各字段的字节偏移](../assets/usb-frames.svg)

图中按字段分组。读取时以标注的字节偏移为准，各块宽度没有按字节数缩放。

| 偏移 | 上行 NBU1（28 B） | 下行 NBC1（14 B） |
| --- | --- | --- |
| 0–3 | ASCII NBU1 | ASCII NBC1 |
| 4 | 版本 1 | 版本 1 |
| 5 | 流号 u8 | 流号 u8 |
| 6–11 | 源地址，按原始字节顺序 | 目标地址，只有首次探测使用全零 |
| 12–13 | 承载序号 u16，所有流共享 | 负载长度 u16，最大 1044 B |
| 14–17 | 设备提交时间低 32 位，µs | 从偏移 14 开始为下行负载 |
| 18–25 | USB 组帧时间 u64，µs | — |
| 26–27 | 负载长度 u16，最大 1408 B | — |
| 28 起 | 上行负载 | — |

流 1 为 EMG，2 为 IMU，3 为时间同步，4 为诊断，5 为请求补帧，7 为会话认领或释放，10 为有线控制。本 SDK 接收流 1、2，用 4、7 管理连接，按需启用流 3 的时钟交换和流 10 的只读查询，不执行补帧或设备配置。

串口一次读取可能得到半帧或多帧。搜索 `NBU1`，不足 28 B 时等待。校验版本、流号和长度，累积到 `28 + payload_len` 再按流解码。非法候选从标识首字节之后重新搜索。找不到标识时保留末尾最多 3 B。

### 3. EMG 负载

**R6F2** 依次为 4 B ASCII 标识、10–904 B 紧凑块、小端 u32 CRC32。按 `zlib.crc32(block)` 校验紧凑块，不含标识和校验字段。每块 16 个时刻，每时刻 16 路。

| 紧凑块偏移 | 字段 |
| --- | --- |
| 0 | 标志。bit0 为 Rice 编码，bit1 为时间差压缩，bit2–3 为状态模式，bit4 为默认状态。高三位保留为零 |
| 1 | 点数 16 |
| 2–3 | 首采样序号 u16 |
| 4–7 | 首点时间 u32，µs |
| 8–9 | 空间变换掩码 u16，最低位对应 CH1 |
| 10 起 | 时间序列、状态、通道数据 |

- 时间为其余 15 点相对首点的严格递增 u16 偏移。启用压缩时先读 u16 基准，再读 15 个 ULEB128，经 ZigZag 还原后加基准得到相邻增量。
- bit4 置位时省略状态，两组三字节均恢复为 `C0 00 00`，此时状态模式须为 0。否则模式 0 为逐点 6 B，1 为共享 6 B，2 为首状态加变化位图和新状态，3 为字典及最低位优先索引。
- 未压缩时逐点读取 16 个大端有符号 24 位整数。Rice 模式先读 16 个参数字节，高 3 位为预测阶数 0–2，低 5 位为 k。逐通道按最低位优先读零串、终止位 1 和 k 位余数，再做 ZigZag 逆变换。前置样本直接恢复，后续预测分别为零、上一值或两倍上一值减前两点中的较早点。
- 按时间逐通道逆变换。预测值为 `floor((3 × 上一时刻同通道值 + 2) / 4)`。掩码置位时先加左邻误差，再加预测值，均按有符号 24 位回绕。每行最左侧误差及首行历史值取零。详见 [EMG 参考解码](../../sdk/python/src/embodiedband/_emg.py)。

**v2 原码回退** 可聚合多个 64 B 帧。开头 `AA 02`，偏移 2 为序号 u16，偏移 4 为时间 u32，偏移 8 为 2。偏移 9、36 各有 27 B，分别包含 3 B 状态和 8 个大端有符号 24 位通道，末字节为 `55`。

### 4. IMU 负载

包头 `BB <版本> 20`，偏移 3 为组序号 u16，偏移 5 为首点时间 u32，偏移 9 为实际点数 N（1–24）。偶数版头长 H=14，奇数版 H=20。

| 版本 | H 字节后的内容 |
| --- | --- |
| v6 / v7 | S 个 20 B 轴数据槽、S 个 8 B 四元数槽、S 个 9 B 时间槽、`55`。USB 的 S 为 max(10, N) |
| v8 / v9 | u16 内容长度、Grouped 数值块、N 个 9 B 时间槽、`55` 和 CRC32 |
| v10 / v11 | u16 内容长度、u16 数值块长度、Grouped 数值块、压缩时间块、`55` 和 CRC32 |

压缩包总长为 H + 内容长度 + 7。CRC32 覆盖从 `BB` 到 `55` 的全部字节。恢复后仅输出前 N 个样本。每个轴数据槽前 18 B 是 9 个 i16，后 2 B 是辅助字段。时间槽为六轴时间 u32、磁场时间 u32 和标志 u8。首点六轴时间应与包头一致。

Grouped 使用 16 列，依次为 9 轴、2 个辅助值、4 个 Q15 分量和固定零列。v10/v11 时间控制字按低到高每两位选择六轴时间、磁场时间和标志编码。时间可为原值、差分、二阶差分，标志可为逐点、常量、游程。完整位流与边界检查见 [IMU 参考解码](../../sdk/python/src/embodiedband/_imu.py)。

### 5. 有线设备查询

向诊断帧确认的地址发送流 10 的 `01 01`。状态回包共 69 B，偏移 2 为标志，bit1、bit2、bit3 分别表示肌电就绪、运动传感器已初始化和 VBUS 在线。偏移 3 为 i32 毫伏值。偏移 37 起的 32 B 是固件版本。电压无效时保留空值。

状态偏移 7 起是 17 字节 SN 字段，偏移 24 起是 13 字节原厂 MAC 文本。数字 SN 保留前导零。接受以 02 开头、周次 01–53、流水号非零的 11 位和历史 10 位 XJ002 编号。空值或未验证的编号不用于绑定。状态 bit7 表示已存储完整码，旧设备可能按兼容 ID 补出码值。

优先发送 `01 0F` 加四字节非零随机请求号。流 10 同源回包共 16 字节，依次为请求回显 6 B、版本 02、兼容 ID、完整码 u16 小端和原厂地址 6 B。左手为 3 和 `0x001C`，右手为 4 和 `0x0089`。0 表示未分配，255 表示无效，两者的码值均为 0。

约 650 ms 没有匹配响应才尝试 `01 0D` 加请求号，七字节回包末字节仅为兼容 ID。检查同源和六字节回显。地址或码值冲突时拒绝分侧，禁止按串口顺序猜测。

IMU 头偏移 10 的 u16 为电压，20 B 扩展头偏移 14 的 u16 为固件电量，单位 0.1%。`FFFF` 表示无效。SDK 仅使用有效电压与 0–1000 范围内的电量字段，缺少该字段时不推算百分比。

### 6. USB 时钟交换

启用 `band.stream(sync=True)` 时，电脑应答腕带发起的流 3 请求。每条消息前三字节为标识，随后为 u16 序号，时间值均为小端 i64 微秒。

| 方向 | 标识及总长 | 时间字段 |
| --- | --- | --- |
| 腕带到电脑 | `DD 01 40`，13 B | 设备发送时间 t0 |
| 电脑到腕带 | `DD 01 41`，29 B | 回显 t0、主机处理接收时间 t1、主机应答时间 t2 |
| 腕带到电脑 | `DD 01 42`，37 B | 设备接收时间 t3、估算偏移、往返时延、t3 加偏移 |

SDK 核对来源、序号、应答时限和时间关系。双腕带使用同一主机系统时间锚点，之后由单调时钟推进。以最近一次有效 t3 为参考，按 32 位回绕还原采样时间，再映射到主机时间。每路的偏移修正幅度限制为相邻采样间隔的 10%，避免新偏移令时间倒退。

主机处理延迟和链路不对称会影响精度。缺少有效回包、结果超过 3 秒、样本与参考时刻相差超过 4 秒或块内时间倒退时，保留设备时间并将对应块的对齐列留空。

### 7. 扩展控制与配网

以下为定向流 10。状态标志位 0 为临时有线，位 4 支持持久开机模式，位 5 表示 XJ002 11 位编号能力，位 6 支持 IMU 控频。流 5 补发、流 10 的速率、滤波和诊断见[共享命令](controls.md#简体中文)。

| 请求 | 回包与影响 |
| --- | --- |
| `01 02` | 退出临时有线，原样确认后重启。结束采集只需流 7 的 RELEASE。 |
| `01 03` | 追加模式字节返回。0 普通 Wi-Fi、1 ESP-NOW、2 BLE、3 USB。请求带模式时在 USB 供电下保存并重启，重新核对地址与回读。 |
| `01 04` + 配网体 | 需已验证身份及持续 USB 供电，接受后重启验证网络。 |
| `01 05` | 持久 USB 模式回复 `01 05 result:u8 request:u32` |
| `01 08 T:u32` | 回显 6 B 后依次为状态、CC、VBUS 各 1 B，状态 0 读取成功，1 失败。 |

配网体为 `01 request:u32 ssid_len:u8 password_len:u8 SSID password`。SSID 为 1–32 字节且无 NUL，开放网络密码长度为 0，WPA2 为 8–63 个可打印 ASCII 字符。BLE 配对后向 07 写相同内容，省略 USB 命令头，读取 `01 STA:6 result:u8 request:u32`。按请求号关联，结果 0–5 分别为无记录、处理中、已保存、连接失败、保存失败、供电中断。禁止将凭据写入日志。

已切至 Wi-Fi 时，可在支持文本控制台的同一腕带串口发送下列查询，以 LF 结束。token 与 request 各为 8 位十六进制，factory_mac 为 12 位大写十六进制。核对 token 和身份，只有 SAVED 表示保存成功。

```text
rf wifi-result <token> <factory_mac> <request>
R6RF1 <token> <status> <boot> <factory_mac> <sn> <active> <delivery> <ble_mac> <sta_mac> <trial>
```

配套构建在充电待机时仅接受定向流 10 的身份、模式查询及支持的插向（`01 08` 加四字节请求号）和 U8 维护，不响应广播发现或启动采集。U8 查询 `01 10` 带非零 u32 请求号，`01 11` 另附 64 字节小写 ASCII 摘要。回执回显前六字节，再附内置摘要和 ASCII 状态。每次请求换号，收到 `READY` 后仅允许一次授权写入，结果未知禁止自动重发。0.3.7 不支持上述 U8 操作。

### 8. 可选 HID 封装

此处记录 R6 HID 扩展，仅适用于明确启用它的构建，SDK 默认打开 CDC 串口。64 B 输入报告按 `seq:u16 index:u8 flags:u8 data` 分片，序号相同，片号从 0 递增。flags 最高位标识末片，低 7 位为有效长度 0–60。最多 24 片拼成一帧不超过 1436 B 的 NBU1。输出报告为 1 B 长度、完整 NBC1 和零填充。系统 API 要求的 0 报告 ID 占位不计入载荷。
