# USB gateways · BLE and ESP-NOW

**English** · [简体中文](#简体中文)

[Protocols](README.md) · [USB headers](usb.md) · [Controls and maintenance](controls.md)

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

---

## 简体中文

[English](#usb-gateways--ble-and-esp-now) · **USB 接收器 · BLE 与 ESP-NOW**

[协议索引](README.md#简体中文) · [USB 帧头](usb.md#简体中文) · [控制和维护](controls.md#简体中文)

![BLE / ESP-NOW](../assets/gateway.svg)

### 1 · 识别与会话

电脑侧沿用 14 B NBC1 下行、28 B NBU1 上行。双模接收器用流 4、全零目标地址、`DGM1 + 非零请求号 u32 + 模式 u8` 查询，模式 0。10 B 回包回显前 8 B，再给模式和状态，源为接收器 STA 地址。模式 1 是 BLE，2 是 ESP-NOW。仅在明确切换模式时才以接收器 STA 为目标发送非零模式。状态 0 成功、1 忙、2 保存失败。切换成功需等待重启并重新核对。旧设备可能不响应。

1. 解析流 4 诊断。常规 64 B 前两字节为版本 1 和 source。1 表示腕带，2 表示网关。只用来源为腕带且地址非零的报告列出设备。切勿仅凭 VID/PID、COM 号或单条诊断判定链路。
2. 向腕带地址发流 7 `01 01`，每秒重复，租约 3 秒。退出发 `01 02`。BLE 使用腕带 BLE 地址，ESP-NOW 使用腕带 STA 地址。停止后清除分片、订阅、挂起请求和时钟。
3. 采集只接收已认领源。NBU1 偏移 12 的无线或转发序号用于链路统计。解析内层 EMG 采样序号和 IMU 包序号判断缺口。偏移 18 的网关微秒时钟不能当作主机时间。

| stream | 用途与方向 |
| --- | --- |
| 1 / 2 | 腕带上报 EMG / IMU，按内层格式解码。 |
| 3 | 双向对时，电脑仍是 t1、t2 端点。 |
| 4 | 诊断与能力，先区分 ASCII 魔数和二进制诊断。 |
| 5 / 6 / 7 | EMG 补发仅 ESP-NOW / 可选 NBO1 / 认领释放。 |
| 8 / 9 | ESP-NOW 信道事务 / 自动巡检。 |
| 11 / 12 | EMG 速率 / 滤波及支持的扩展控制。 |
| 13 / 14 | 只读手别 / 完整码。下行 4 B 请求号，回包分别为 12 / 14 B。 |

### 2 · BLE Dongle

接收器在认领后完成 GATT 连接和订阅。常规上行 EMG 为 ER v3，IMU 20 点组还原为 v6/v7 的 755/761 B，旧 v3/v5 短组补为 295/301 B。收到带 `W3N1` 的变体时按独立通知封装分流，不交给 ER 解码器。BLE 不支持 EMG NACK。

| 流 4 负载 | 请求与回包 |
| --- | --- |
| BLP1 | 21 B，全零目标。魔数、请求号 u32、操作 0 读或 1 写、预期接收器 MAC、腕带 BLE 地址。回包操作位改为状态，后两项是实际地址。0 成功，1 参数，2 身份，3 已认领，4 保存失败。配对写入会持久化，变更前结束采集。 |
| BLEI / BLI1 | BLEI + u32 请求号，定向已认领腕带。BLI1 + 原编号 + 48 B INFO。可先到达同编号的 40 B IMF1 分片统计。 |
| BLO1 | 魔数 + u32 请求号。回包追加状态、版本各 1 B 和最大块长 u16。状态 0 等待，1 OTA 已就绪，2 无此能力。 |

### 3 · ESP-NOW

无线侧由接收器处理。8 B 发现帧为 `NBH1 01 00 00 00`。双向业务帧为 `NBR1 + 01 + stream:u8 + radio_seq:u16 + tx_us:u32 + length:u16 + payload`。严格检查长度 1–1408 和总长 14 + length。外层没有 CRC，按内层校验。地址由无线元数据提供。私有无线与普通 Wi-Fi UDP 不共享发现报文。

诊断偏移 2–5 和 6–9 分别为 RSSI、噪声的最近/最低/平均/最高 i8，10 为信道，12 为样本数 u32。腕带偏移 16、20、24、28 为 EMG 成功/失败和 IMU 成功/失败 u32。网关字段含义不同，24、28 为队列当前值与峰值。扩展诊断按实际长度分流。

流 8 请求 `<BBHH>` 为 1、目标信道 1/6/11、延时 250–2000 ms、token。回复 `<BBBBH>` 为 1、状态、目标、尝试次数、token。0 仅已提交，1 成功，2–5 为拒绝、确认超时、应用失败、目标超时。流 9 网关巡检状态为 `<6B3H>` 版本、阶段、原因、当前信道、推荐信道、保留、当前评分、推荐评分、token。

### 4 · 如何定位数据缺口

先分来源，再看长度。下表按偏移递增列出字段，默认每项 u32 LE。累计量在同一启动周期内取差值，网关查询窗口峰值直接读取。无法取得的计数标为未知。

| 来源与偏移 | 顺序与含义 |
| --- | --- |
| 网关 24–47 | 偏移 11 的 bit6 有效时，依次为当前队列深度、峰值、最大等待 µs、USB 写次数、最大写入 µs、写入耗时 ≥10 ms 次数。 |
| 网关 48–63 | 有效包、无效包、接收队列满、USB 丢弃。 |
| 腕带 32–47 | 发送 API 错、回调失败、超时、本地拒绝。 |
| 腕带 64–103 | 标志、DRDY 中断、硬件计数、取走、跳过、跨转换、读取失败、EMG 队列丢弃、峰值、过期丢弃。标志位 0 为硬件计数可用，位 1 为可比较。 |
| 腕带 104–135 | A/B 状态异常各一项，IMU 成功点数、定时 tick、合并 tick、读取失败、队列丢弃、峰值。 |
| 腕带 136–167 | 滤波队列丢弃、发送队列丢弃、待发数、副本提交、抑制、补发提交、抑制、最大发送耗时 µs。 |
| 腕带 168–207 | 发送锁与回调等待各为 `<IQI>` 次数、总 µs、最大 µs，末两项为单包和拆包批次数。 |

BLE Dongle 不提供上述腕带硬件计数。IMF1 后的 9 个 u32 是请求号、epoch、完整 IMU 组、F3 组、IMU 通知、通知字节、错误、废弃残组和当前残组字节。跨 epoch 重新计数。BLE 仅控制时可用流 7 的 `01 03` 延迟订阅，随后 `01 01` 启动数据。流 11 单字节状态 0 写入成功、1 缺特征、2 转发失败、4 忙，写后重读。
