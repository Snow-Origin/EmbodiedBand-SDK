# CSV 数据文件

[查看 EMG 样例](../samples/emg.csv) · [查看 IMU 样例](../samples/imu.csv) · [时间标志和单位](protocol/data-model.md)

SDK 和本仓库 Viewer 每次录制在一个新目录中按实际收到的信号创建文件。CSV 为 UTF-8、逗号分隔，首行是列名。一行对应一个采样时刻。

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
