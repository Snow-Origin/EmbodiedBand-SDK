# 左右腕带同时录制

[English](dual-recording_EN.md) · **简体中文**

[Python SDK](../../sdk/python/README_ZH.md) · [设备佩戴](wearing.md) · [数据文件](../data-files.md)

![两台腕带分别核对设备身份、独立采集和同步，左右按目录保存](../assets/dual-recording.svg)

双腕带仅支持**双 USB 直连**（默认）或**双普通 Wi-Fi UDP**。BLE 直连、BLE Dongle、ESP-NOW Dongle 和混合连接均不提供双腕带入口。单腕带仍可使用五种连接。Viewer、Python、ROS 2 任选一个采集程序运行，避免争用串口或 UDP 端口。

## Viewer 双手录制

1. [启动 Viewer](../../tools/viewer/README_ZH.md)，断开已有连接后选「双手模式」。两只腕带均用 USB 直连，或均用普通 Wi-Fi 接到电脑所在局域网。无线连接前请分别完成配网。
2. 选择「USB 有线」或「Wi-Fi UDP」，点击「扫描」。核对 A、B 两个设备栏中的地址，选择不同腕带后点「连接两只」。若腕带在间歇上传，先切到实时。
3. 两只腕带均收到 EMG、IMU 并确认原厂 MAC 不同后才可录制。左手 ID 3、右手 ID 4，按回读结果排列。设备 A、B 只表示选择栏，不能用它推断手别。
4. 在波形区右上角选择「录制范围」，再点击顶栏「开始录制」。可以同时录两只或只录其中一只。切换「肌电显示」或冻结画面不会改变录制范围。停止后检查文件，再点击「全部断开」。

![Viewer 双手模式。上方选择设备 A、B，下方分屏显示左右手，右上角选择录制范围](../assets/viewer-dual.png)

在「设置」的录制目录中打开本轮 `hands_<时间戳>/`。按前缀找到每只手环的肌电 CSV、`.ads.csv`、`.device.json` 和 `.quality.json`，收到 IMU 时还有 `.imu.csv`。分享前请对设备信息和报告脱敏。

两侧的[质量报告](../data-files.md#v168-viewer-实时录制)关闭后，查看 `pair.quality.json` 中的 `overlap`。每段记录共同时间来源和起止主机时间（微秒）。列表为空时，无法根据本次报告确认有效重叠区间。

| 设备回读 | 肌电文件名 |
| --- | --- |
| 一左一右 | `emg_left.csv`、`emg_right.csv` |
| 手别相同、未写入或不明确，但已确认设备不同 | `emg_device_a.csv`、`emg_device_b.csv` |

双手同录时，任一侧断开、身份变化或写盘失败会停止本轮录制，已写文件保留。排查后请另开一轮。两只腕带独立计时，同一目录不代表硬件同步，不能直接按行号对齐。

## Python SDK 录制

先安装 `python -m pip install ./sdk/python`，退出 Viewer。下面的示例要求明确的一左一右。

### 普通 Wi-Fi · 一台电脑接两只腕带

1. 两只腕带分别配网，切换到普通 Wi-Fi，和电脑接入同一局域网。两只腕带须有不同的 STA 地址和 IPv4 地址，网络需允许设备互访与发现广播。
2. 运行下面的扫描命令。若恰好只发现两只目标腕带，用第二条命令自动选择。周围还有其他腕带时用第三条命令明确选择两只，将示例地址换成实际 `device_id`。两种录制命令任选其一。
3. 启动时重新核对两只腕带的设备身份和手别。左右手由设备回包确定，参数顺序不影响输出目录。同手、未分配、地址重复、同一 IP 对应不同地址或身份查询失败时停止。请先排查设备和网络，再创建新会话。

```bash
python examples/python/05_devices.py --transport wifi --full-id
python examples/python/06_dual.py --transport wifi --seconds 30
python examples/python/06_dual.py --transport wifi --address 020000000001 --address 020000000002 --seconds 30
```

一个接收进程共用 UDP 3399、3333、3334、3340 和控制应答端口，按各自来源分流。不要在另一终端同时启动第二个采集进程。两边独立维护续租、补发、对时和缺口统计。单侧停流后另一侧继续录制，检查报告里的 `error` 与 `complete`。地址归属冲突时停止接收，防止串手。

[ROS 2 双手启动](../../ros2/README_ZH.md) 使用同一组端口，需显式填写左右腕带对应地址。

### USB 直连 · 默认

两台 V1.68 腕带分别用 USB 数据线直连同一台电脑，确认两台均进入有线模式。先退出占用串口的 Viewer，再在仓库根目录执行以下命令。

```powershell
python examples/python/05_devices.py
python examples/python/06_dual.py --seconds 30
```

自动扫描会向 USB 标识为 `303A:1001` 的候选串口发送查询。若接有其他使用同一 USB 芯片的设备，请指定两个已确认的腕带端口，例如 `python examples/python/06_dual.py --port COM5 --port COM8 --seconds 30`。此处的端口顺序不决定手别。

- 扫描结果需恰好有一台 `left` 和一台 `right`。设备身份重复、未分配、无效或手别冲突会停止启动。请核对实物标记并联系产品支持，示例不写入身份。
- 重新打开时校验设备地址并复查手别。拔插后端口变化，请重新扫描并另起一次录制。
- 两个采集线程独立读数。录制中一侧断线时，另一侧继续到指定时长。按 Ctrl+C 可提前结束。已写数据保留。

### 检查录制和同步

默认写到 `recordings/pair-*/`，`left/` 和 `right/` 各自按收到的信号生成 `emg.csv` 和 `imu.csv`。根目录的 `session.json` 含设备标识，分享前请脱敏。

| 字段 | 使用方法 |
| --- | --- |
| `complete` | 检查采集是否中断、缺流、出现拒收或序号和时间异常。不能用它判断电极接触或同步精度 |
| `aligned_samples` / `samples` | 每个流的同步覆盖情况。初次同步前和同步失效时保留原始行 |
| `host_time_us` | 每个采样点的主机时间估计，单位 µs。空值表示没有有效同步，应跳过该行的跨设备对齐 |
| `sync_source` | 同一主钟下可区分 `ptp` 测距与 `ptp_holdover` 预测。遇 `legacy` 与 PTP 混用时分段，`invalid` 跳过。混用时会话不判为已同步 |
| `sync_rtt_us` | 块内映射的最大往返时延，不能据此给出同步精度 |
| `synchronized` / `overlap_us` | 四个流已对齐样本的首末时间范围是否交叠，以及交叠跨度。区间内仍可能存在缺口 |

配对时先剔除空时间和异常段，再按 `host_time_us` 及应用允许的最大时间差关联。两台腕带各有独立时钟，不直接比较设备时间或行号。同步结果超过 3 秒未更新即失效。短录制可能来不及建立同步，请查看各路覆盖情况。硬件同步误差、长期漂移和链路延迟仍需用共同事件实测。
