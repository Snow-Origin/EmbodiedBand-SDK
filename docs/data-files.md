# CSV 数据文件

[English](data-files_EN.md) · **简体中文**

[查看 EMG 样例](../samples/emg.csv) · [查看 IMU 样例](../samples/imu.csv) · [时间标志和单位](protocol/data-model.md#简体中文) · [电极对照与单位换算](protocol/electrodes.md#简体中文)

![Viewer 用相同前缀保存肌电、九轴和设备信息，SDK 在同一目录下生成 emg.csv 和 imu.csv](assets/data-files.svg)

## V1.68 Viewer 实时录制

| 文件 | 内容 |
| --- | --- |
| `emg_*.csv` | EMG 序号、设备时间、各通道肌电值和时间同步字段，普通采集以 µV 表示 |
| `emg_*.imu.csv` | 收到 IMU 时生成，含原始九轴数据、Q15 四元数和时间字段 |
| `emg_*.device.json` | 起录时的连接方式、设备地址、手别等信息，分享前请脱敏 |
| `emg_*.ads.csv` | 逐点记录两片采集芯片的原始状态字和通道有效掩码。掩码为空表示无法判定 |
| `emg_*.quality.json` | 单只手环本次录制的写入行数、缺口、补传和同步情况，含设备信息，分享前请脱敏 |
| `pair.quality.json` | 双手同时录制且两份报告均关闭后生成。`overlap` 列出两侧时间来源相同且状态有效的共同区间 |

按共同的文件名前缀关联一次录制。以文件首行和采集模式核对字段单位。Viewer 的显示去均值和峰值包络不会写入普通录制文件。[查看录制步骤](sop/recording.md)

检查 Viewer 录制时，先确认质量报告中 `state` 为 `closed`，再查看 `error` 和 `integrity`。`running` 表示报告尚未正常关闭，`incomplete` 表示已发现异常，`unknown` 表示完整性仍未确认。用 `recovered` 和 `unrecovered` 区分已补回和仍缺失的肌电样本。IMU 缺口按包统计。

[双手模式](sop/dual-recording.md)每次录制创建 `hands_<时间戳>/`，按手别或 A/B 槽位区分文件前缀。请结合设备信息文件核对实际腕带。

## Python SDK 录制

下表只适用于 SDK 的 `Recorder`。每次录制在一个新目录中按实际收到的信号创建文件。CSV 为 UTF-8、逗号分隔，首行是列名。一行对应一个采样时刻。

| 文件 | 字段 | 含义 |
| --- | --- | --- |
| 两者 | `seq` | EMG 采样序号或 IMU 组序号，16 位回绕 |
| 两者 | `index` | 当前解码块内从 0 开始的行号 |
| 两者 | `device_time_us` | 设备时间，微秒，32 位回绕 |
| 两者 | `gap_before` | 1 表示此行前的序号不连续，0 表示未检测到 |
| emg.csv | `status_hex` | 两个 3 字节状态字拼接为 12 位十六进制文本 |
| emg.csv | `ch1` 到 `ch16` | 肌电整数码值 |
| imu.csv | `mag_time_us`、`time_flags` | 磁场设备时间和时间关联标志 |
| imu.csv | `qw qx qy qz heading_unc_deg mag_gain8` | 仅 `pose=True` 时追加。四元数按原始 Q15 保存，后两列为设备上报的辅助字节 |
| imu.csv | `ax ay az gx gy gz mx my mz` | 加速度、角速度、磁场的 XYZ 整数码值 |

导入 WPS 表格时请把 `status_hex` 列指定为文本，保留前导零。只收到一种信号时仅生成一份文件。录制目录可能包含个人运动数据，提交问题时建议用合成数据复现。

启用同步录制时，CSV 额外保存 `host_time_us`、`sync_rtt_us`、`sync_source`。来源为 `legacy`（主机对时）、`ptp`（UTC）、`ptp_holdover`（守时预测）或 `invalid`（无有效映射）。整块须有有效映射才填入时间，跨多条映射时取块内最大 RTT 和对应来源。详见[双腕带录制](sop/dual-recording.md)。

## 如何检查采集质量

示例 03 写入 `quality.json`。示例 06 在 `session.json` 中按左右分别记录。先检查 `complete`，再查看每路指标。

| 字段 | 含义 |
| --- | --- |
| `state`、`age_s` | 尚未收到 missing、持续更新 updating、超过 3 秒未收到 stalled。age_s 为距最近一次收到样本的秒数 |
| `samples`、`sample_rate_hz` | 样本数、按设备时间跨度计算的平均收到样本率。时间异常或不足两点时为 null |
| `interruptions`、`gaps`、`time_errors` | 至少 3 秒无数据的事件数、序号不连续次数、时间重复或反向次数。已考虑正常计数回绕 |
| `rejected` | 当前会话被拒绝的候选帧数，无法可靠归属某一路 |
| `emg.rms` | CH1–CH16 全段去均值 RMS，使用整数码值计算 |
| `emg.flat_channels`、`emg.rail_channels` | 至少两个样本且全段数值相同的通道、曾出现有符号 24 位极值的通道，编号从 1 开始 |

只要有一路缺失、停更、序号或时间异常，或存在拒收，完整性检查就会提示异常。单路停更时保留另一路，全部所选信号超时则结束采集。即使 `complete` 为真，也需单独查看平直和触及量程边界的通道，按[佩戴指南](sop/wearing.md)复查接触。短记录和静止片段可能出现平直，不能据此直接判定硬件故障。
