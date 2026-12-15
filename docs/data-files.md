# CSV 数据文件

[查看 EMG 样例](../samples/emg.csv) · [查看 IMU 样例](../samples/imu.csv) · [时间标志和单位](protocol/data-model.md)

![Viewer 用相同前缀保存肌电、九轴和设备信息，SDK 在同一目录下生成 emg.csv 和 imu.csv](assets/data-files.svg)

## V1.68 Viewer 实时录制

| 文件 | 内容 |
| --- | --- |
| `emg_*.csv` | EMG 序号、设备时间、各通道肌电值和时间同步字段，普通采集以 µV 表示 |
| `emg_*.imu.csv` | 收到 IMU 时生成，含原始九轴数据、Q15 四元数和时间字段 |
| `emg_*.device.json` | 起录时的连接方式、设备地址、手别等信息，分享前请脱敏 |

按共同的文件名前缀关联一次录制。以文件首行和采集模式核对字段单位。Viewer 的显示去均值和峰值包络不会写入普通录制文件。[查看录制步骤](sop/recording.md)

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
| imu.csv | `ax ay az gx gy gz mx my mz` | 加速度、角速度、磁场的 XYZ 整数码值 |

导入 WPS 表格时请把 `status_hex` 列指定为文本，保留前导零。只收到一种信号时仅生成一份文件。录制目录可能包含个人运动数据，提交问题时建议用合成数据复现。
