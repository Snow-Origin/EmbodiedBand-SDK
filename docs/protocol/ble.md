# BLE 直连与分片

[English](ble_EN.md) · **简体中文**

[协议索引](README_ZH.md) · [共享控制](controls.md) · [接收器](gateway.md)

![BLE GATT](../assets/ble.svg)

## 1 · GATT

按服务 UUID 和所选 BLE 地址连接，名称可变。表中的两位十六进制 XX 替换 `6a1600XX-47d8-4a10-92e5-b386aa160006` 中的 XX。

| XX | 用途 | 方向与内容 |
| --- | --- | --- |
| 01 | 主服务 | Primary Service |
| 02 | EMG | Notify · F2 |
| 03 | IMU | Notify · BB / F3 · 可选有响应写控制 |
| 04 | INFO | Read · 48 B |
| 05 | SYNC | Notify · 13 / 37 B · Write / Write Without Response · 29 B |
| 06 | OTA | 可选 Write / Notify · NBO1 |
| 07 | Wi-Fi | Read · 12 B · 配对后有响应写 |
| 08 | EMG RATE | Read · 18 B · Write Request · 7 B |
| 09 | 兼容手别 | Read · 8 B |
| 0A | 完整码 | Read · 10 B |

读 INFO，分别给 EMG、IMU 及可用的 SYNC 写 CCCD `01 00`，再读 INFO 建立最终 epoch。退出写 `00 00`。连接、订阅变化或重连后丢弃旧回调和未完成分片。若缺少 SYNC，可保留设备时间。

## 2 · INFO

| 偏移 | 格式及含义 |
| --- | --- |
| 0–3 | ASCII 格式。此处以 16 点 R6F2 为准，R6F1、R6F3 和其他实验编码不可混解。 |
| 4–7 | u32 · 标称 EMG SPS，不能代替实测速率 |
| 8–15 | 4 × u16 · ATT MTU, Tx octets, Tx time (µs), interval (×1.25 ms) |
| 16–19 | 4 × u8 · PHY (1 = 1M, 2 = 2M), flags, 通道数 16、IMU 版本 |
| 20–23 | u32 · 非零会话代次 |
| 24–47 | 6 × u32 · 提交成功、拒绝、资源重试各一对，先 EMG 后 IMU |

flags bit0/1 是 EMG/IMU 已订阅，bit2/3 是相应流已就绪，bit4 表示 20 点 IMU 支持 F3，bit7 表示回放。实采拒绝回放标志。检查实际 MTU ≥247、Tx octets ≥251，1M 时 Tx time ≥2120 µs，2M 时 ≥1060 µs。每次通知仍最多 244 B。

## 3 · F2 / F3

```text
0:u8 magic   1:u8 index   2:u16 seq   4:u16 total
6:u16 offset   8:u32 crc32   12:bytes fragment
```

1. 每流单独缓存，片号从 0 开始。`offset = index × 232`，每片恰好 `min(232, total − offset)` 字节。校验序号、总长、CRC 字段一致，首片起 500 ms 内按序收齐。断片、超时、重复或乱序则清除该残块，等待新首片。
2. F2 的 total 为 10–904 B。拼好的是紧凑体，首序号在偏移 2。CRC32 覆盖整个紧凑体。它对应 [USB R6F2](usb.md) 去掉 4 B 魔数和末尾 4 B CRC 后的数据。交给 `wrist_decode_emg` 时 compact=1。
3. 20 点 IMU 编码组 ≤244 B 时直接以 `BB` 开始。245–761 B 用 F3，片号 0–3，CRC32 覆盖完整 IMU 包。组序号在包偏移 3。INFO 10 支持 v10/8/6，INFO 11 支持 v11/9/7，保留内层 CRC 校验。
4. 先分流控制回执。订阅 IMU 后写单字节 `01`，`01 CB` 表示 RSSI −53 dBm。其他回执见共享控制表。数据通知送入 [wrist_ble_feed](../../sdk/c/src/session.c)，流 1/2/3 对应 EMG、IMU、SYNC。没有应用层 NACK。

## 可选特征 0B · 临时切换

仅当设备广播 XJ002 服务且发现特征 `6a16000b-47d8-4a10-92e5-b386aa160006` 时使用。此扩展仍在固件联调阶段，不能假定参考固件已支持。先停录、关闭采集与 OTA。要求有效整机身份、已认证加密连接及 16 字节密钥。首次配对按系统提示输入灯显的六位码。红灯后分六组数蓝色脉冲，十次代表 0。不要公开配对码。

发送有响应写入 `01 mode`，十六进制模式为 `00` 已配网的普通 Wi-Fi、`02` 保持 BLE、`03` USB。C 可用 `wrist_ble_mode_request` 构造 2 字节，连接与写入由平台负责。固件拒绝私有模式、无可用网络配置的 Wi-Fi 切换和忙状态请求。已受理的切换约 400 ms 后尝试重启，低电或新订阅可能取消。重新扫描目标链路并核对身份。只影响本次通电，不能用该命令从非 BLE 链路唤醒蓝牙。旧版不提供 0B 时请用按键或 USB，禁止改写 07 代替。

[Python 示例](../../examples/python/README_ZH.md)
