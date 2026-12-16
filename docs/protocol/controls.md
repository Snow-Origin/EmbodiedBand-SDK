# 共享数据格式与控制命令

[English](controls_EN.md) · **简体中文**

[协议索引](README_ZH.md) · [USB](usb.md) · [BLE](ble.md) · [Wi-Fi](wifi.md) · [Dongle](gateway.md) · [报文样例](../../samples/protocol.json)

以下为 XJ002 V1.68 的应用层格式。先确认固件能力、会话和目标地址。多字节整数默认小端，命令字节用十六进制，流号和端口用十进制。请求号 T 是非零 u32。只接收当前连接、来源、命令、长度和请求号都匹配的回包。设置、诊断与维护均为可选操作，日常采集无需发送。

## 1 · 手别与身份

优先查询完整码。无线 v2 为 `02 ID code:u16 factory:6`，v1 为 `01 ID factory:6`。ID 3 左手对应 001C，4 右手对应 0089。0 未分配、255 无效，两者码均为 0。factory 是原厂 MAC 的原始字节，可能与 BLE 地址不同。只有旧设备超时或缺少特征时才回退，字段冲突时停止自动分侧。

| 链路 | 完整码请求 → 回包 | 兼容请求 → 回包 |
| --- | --- | --- |
| USB 10 | `01 0F T` → `01 0F T` + v2 (16 B) | `01 0D T` → `01 0D T ID` (7 B) |
| Wi-Fi UDP 3335 | `XJHC T STA:6` → `XJHC T` + v2 (18 B) | `XJHG T STA:6` → `XJHG T` + v1 (16 B) |
| BLE GATT | Read 0A → v2 (10 B) | Read 09 → v1 (8 B) |
| Dongle | stream 14 · T → T + v2 (14 B) | stream 13 · T → T + v1 (12 B) |

C 用 `wrist_hand_code_request` 生成 USB、网关或 Wi-Fi 请求，BLE 由系统直接读特征。无线回包用 `wrist_parse_radio_hand`，网关先去掉 NBU1 头并核对流号和源。

## 2 · EMG / IMU

USB R6F2、BLE F2 紧凑体、无线 ER 头不可互换。按 [USB 数据格式](usb.md) 恢复时间、状态、Rice 预测与空间变换。每个通道原码为大端有符号 24 位。

```text
ER   45 52 version flags N 10 length:u16 seq0:u16 us0:u32 crc32:u32 [mask:u16]
BP1  AC 01 mode N 02 length:u16 seq0:u16 us0:u32
```

- **ER v2/v3** · 总长含头，N 为 1–64。将偏移 14–17 清零后计算整包 CRC32。v2 从 18 起为数据，v3 偏移 18 为掩码，20 起为数据。flags 位 0 为 Rice，1 为时间差压缩，2–3 为 STATUS 模式，高四位为零。按时间、状态、通道顺序读取。v1 不适用此解码器。
- **BP1** · N 为 1–44。13 B 头后为 N−1 个相对首点递增的 u16 微秒差。mode 位 7 置位共用 6 B 状态，否则为 6N B。低七位 0 为逐点原码，1 为按列绝对值，2 为首点 48 B 原码加按列差分。后两种在各列位流前给出 16 个 u8 位宽，分别不超过 24、25。各列为有符号数，最低位优先，列尾补零到整字节。
- **IMU** · 根据 BB 包内版本解析 v6–v11。分片 CRC 和内层压缩 CRC 分别校验，按实际点数输出。 [C EMG](../../sdk/c/src/codec.c) · [C IMU](../../sdk/c/src/imu_decode.c)

## 3 · 对时与补发

对时以 `DD 01 40 / 41 / 42` 开始，分别为 13 / 29 / 37 B。USB 和网关用流 3，Wi-Fi 用 UDP 3340，BLE 用 SYNC。主机负责 t1、t2，按 [USB 时钟交换](usb.md) 关联序号与时间。各设备独立处理回绕，超时不外推。

EMG 缺口用 `EE 01 01 first:u16 last:u16 55`，含首尾，按 16 位回绕计 1–200 点。例 `EE 01 01 FE FF 01 00 55` 请求 65534、65535、0、1。USB 和 ESP-NOW 用流 5，Wi-Fi 用 UDP 3335。按采样序号和设备时间去重，超出缓存记录为缺失。BLE 两种入口和 IMU 均无此补发。

## 4 · 采样率

**EMG** · SET 公共载荷 `<BHI>` 为版本 1、目标 SPS、当前代次。18 B 回读 `<BBHHIII>` 为版本 1、状态、当前 SPS、目标 SPS、代次、实测 DRDY 毫 SPS（0 未知）、最近重启转换的设备微秒低 32 位。状态 0–8 依次为空闲、提交、应用、回退、故障、忙、参数错、代次过期、不支持。先 GET，提交后再 GET 确认。以 2000 SPS 为基准，支持的档位取决于构建。

| 链路 | GET / SET | 响应 |
| --- | --- | --- |
| USB 10 | `01 06 T` / `01 07 T` + SET | 前 6 B 回显 + 18 B |
| BLE 08 | Read / Write Request | 写后重读 18 B |
| Dongle 11 | T / T + SET | T + 18 B · BLE 仅返回状态时重读 |
| Wi-Fi UDP 3341 | RGET / RSET + SET | R6BU + T + 18 B |

RGET、RSET 使用 Wi-Fi 批传头，模式版本填零，写入须带当前租约代次。

**IMU** · USB 流 10 的状态位 6 或 Wi-Fi TCP 3341 的 STAT 能力确认后，发 `<BBIHH>` 版本 1、命令 9、T、六轴 Hz、AHRS Hz。0/0 为查询，设置为 200、500 或 1000 配 200。回包 `<BBIBHHHI>` 为版本、命令、T、状态、实际流 Hz、AHRS Hz、ODR Hz、切换时刻 µs 低 32 位。状态 0 成功、1 参数、2 忙、3 失败。TCP 请求前加 IMUR，回包套 R6BS。按逐点时间区分迟到的旧档数据。

## 5 · 滤波与诊断

公共请求为 `version opcode T action` 共 7 B，FF 查询。使用定向 USB 流 10、网关流 12、已订阅的 BLE IMU 特征有响应写及通知，或 Wi-Fi UDP 3335 末尾追加 6 B STA 地址。只对支持的链路发命令。下表回包默认回显前 6 B，再追加所列字段。

| 版本与命令 | 动作 | 回读 |
| --- | --- | --- |
| 01 06 | 00/01 关/开 100 Hz，02/03 关/开 150 Hz | 请求和生效掩码各 u8，位 0/1 对应 100/150 Hz。USB 以长度区分速率 GET。 |
| 01 0C / 02 0C | 00 电极、01 内部短接、02 方波限 v2 | 模式、结果、切换时间 u32。结果 0–5 确认、切换中、忙、已回退、恢复失败、不支持。 |
| 01 0B | 00 停止、01 短振、02 双振 | 回显 7 B 加结果、阶段、最高请求号 u32。先查询，再按会话递增且跳过零。 |
| 01 10 / 01 11 | Wi-Fi 或 ESP-NOW 上限（¼ dBm）/ BLE 直连索引，00 自动 | 模式、回读值、结果各 u8 |

Wi-Fi 与 ESP-NOW 的手动上限仅接受十进制 8、20、28、34、44、52、56、60、66、72、80，回读 0 表示未知。BLE 动作 08–0F 对应 0、3、6、9、12、15、18、20 dBm。回读索引 00–0E 从 −24 dBm 以 3 dB 递增，0F 为 20 dBm，FF 未知。该值仅表示配置。

## 6 · 可选维护通道

NBO1 用于具备 OTA 能力的接收器流 6 或 BLE 特征 06。与 [USB 烧录](../sop/firmware.md) 分开。仅凭采集连接不能推定可升级。

```text
NBO1 01 opcode:u8 transfer_id:u16 offset:u32 length:u16 status:u8 ack_op:u8 crc32:u32 payload
```

操作 1–5 为 BEGIN、DATA、END、ABORT、ACK。BEGIN/END 带镜像总长和镜像 CRC32，DATA 单块 ESP-NOW 为 1–1024 B，BLE 为 1–224 B。ACK 必须匹配来源、传输号、操作与下一偏移。状态 0–5 为成功、状态错、偏移错、CRC 错、写入失败、镜像错误。离线样例不发维护命令。

固定头 20 B，请求的 status 和 ack_op 为零。仅 DATA 有负载，offset 为块起点，CRC32 只覆盖当前块。其余命令 length 为零，BEGIN/END 的 offset 为镜像总长。
