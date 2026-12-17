# Band + Ego recording

**English** · [简体中文](#简体中文)　｜　[SDK home](../README.md) · [Band fields and units](../docs/data-files_EN.md)

Record one USB XJ002 wristband and one first-person camera on the same host with Python. Choose UVC (default) or the native Orbbec SDK. For existing sessions you can select a wrist and a view independently. The Viewer remains a wristband tool. Live compatibility, sustained performance and physical sync accuracy require hardware validation.

## Try a two-second synthetic session

Extract the combined ZIP. In a Python 3.10+ virtual environment, run from the folder containing `ego` and `sdk`. Installation may need internet access.

```shell
python -m pip install ./sdk/python -r ego/requirements.txt
python -m ego demo --out recordings/demo01
python -m ego replay recordings/demo01/part0001 --side left --view up --check-video --out recordings/demo01/checked.csv
```

The demo repeats the bundled synthetic signal to produce 60 MP4 frames, 4,000 EMG and 1,600 IMU samples. Open `recordings/demo01/part0001/session_camera_up_part0001.mp4` to see the frame numbers. Expect 60 matched frames. Use fresh paths for another run.

## Option 1 · Record with UVC (default)

Check camera permission, camera index, serial port and wrist side. Close other programs using the devices, including the Viewer. Index 0 may be the built-in webcam. Replace the example port and camera index. The wrist side and view are manual labels.

```shell
python examples/python/02_stream.py
python -m ego record recordings/run01 --port COM5 --side right --camera 1 --view up --duration 10
```

A Linux port might be `/dev/ttyACM0`. The camera starts first. The band records for ten seconds, then the video is decoded to verify its frame count. Start with a short run. The camera must provide color frames with even dimensions at its default resolution. Local MP4 encoding is required. Inspect `quality.json` and retained files after an interruption. Keep personal recordings and device data private.

## Option 2 · Record with the native Orbbec Ego SDK

The Windows x64 reference build is `OrbbecSDK_v2.10.6_202611211506_2cabec04_win_x64.zip` from the vendor's 2026-12-01 beta folder. Obtain and extract it separately. Keep the configuration, dependencies and `extensions` in `bin`. Other 2.10.6 builds may lack Ego support. The adapter checks the version and symbols. Check the build in the archive name and use a matching Python architecture.

Install the dependencies, adjust the SDK path and list devices without streaming. Confirm permission and close other camera applications. Replace `CAMERA_UID` in the last line with the selected UID, then set the band port and wrist side. Keep IDs and vendor logs private.

```shell
python -m pip install ./sdk/python -r ego/requirements-orbbec.txt
python -m ego devices --orbbec-sdk "D:/OrbbecSDK"
python -m ego record recordings/native01 --port COM5 --side right --backend orbbec --orbbec-sdk "D:/OrbbecSDK" --uid "CAMERA_UID" --stream color --duration 10
```

- Point `--orbbec-sdk` or `ORBBEC_SDK_ROOT` at the directory containing `bin/OrbbecSDK.dll` or the library itself. The Linux `lib/libOrbbecSDK.so` path is unverified. Native mode rejects `--camera` and never falls back to UVC.
- Choose one supported H.264 `--stream` per run. Use `color` (default), `left` or `right` on applicable stereo models, or `top`. Left and right default to matching file labels, others to `up`. Use `--view` to override the label only. Replay with the same label.
- Allow space for the temporary `.h264` and MP4. After capture PyAV remuxes without recompression, then replay checks the frame count. Expect one Annex B picture per SDK frame, a leading keyframe and no B-frame reordering. A failed remux retains the raw stream.
- In `_pts.csv`, `timestamp_us` is host time at frameset receipt, used for alignment. Separate fields preserve device time `device_us`, SDK system time `sdk_system_us`, `frame_index`, optional `sensor_frame_number` and `payload_bytes`. Keep the clock domains separate. Counter jumps increase `frame_discontinuities` and set `complete` to false in `quality.json`.

## Read the timeline

| File | Contents |
| --- | --- |
| `part0001/*_camera_up_part0001.mp4` and sibling `_pts.csv` | Video and per-frame `timestamp_us`. Use the CSV for alignment. The nominal frame rate only controls playback. |
| `part0001/*_wristband_right_emg_part0001.csv` and `*_imu_part0001.csv` | Standard raw band columns with `host_time_us` and `sync_rtt_us`. Unavailable time mappings are blank. |
| `alignment.csv` | Frame to `emg_row` and `imu_row`, zero-based excluding headers. Delta is sample time minus frame time in µs. |
| `quality.json` | Check `complete`, `stage` and `issues`. `coverage` includes camera warm-up and shutdown. `window_coverage` counts only the band recording interval. |

### Acceptance and offline recovery

The native backend checks the first H.264 keyframe before connecting the band. It records the library SHA-256 and known build ID. A different build emits a warning. Keep the exact reference build for reproducible tests.

Live acceptance requires a passing band report, matching decoded and indexed frame counts, continuous native frame counters and at least 99% of the requested duration. During recording, at least 90% of frames must match both sensors and at least 90% of each sensor's samples must have valid mapped times. Matches never cross a marked `gap_before`. With known FPS, require at least 90% of the nominal whole frames. For unknown UVC FPS the playback estimate is excluded from the frame count test. The longest pause including both edges must stay within the larger of 250 ms and three frame periods. See `actual_fps`, `max_gap_us` and `tail_gap_us`. These defaults measure data availability. They do not measure exposure timing.

After an interruption, stop the recorder and keep the entire session. Use a fresh output directory, allowing space for raw video and MP4.

```shell
python -m ego recover recordings/native01 --out recordings/recovered01
```

Recovery reads `quality.json` and `part0001`. It remuxes the intact H.264 prefix covered by complete PTS rows, or copies an existing decodable MP4. Supply `--fps 30` only for an old raw session with that known rate and no stored FPS. Check `unused_raw_bytes`. Both sensor CSVs are needed for alignment, otherwise the result is video only. Recovery never modifies the source, fills gaps or marks a session complete. Missing keyframes, damaged packets and unfinalized UVC MP4 files may prevent recovery.

The camera is timestamped when the host read returns. Band sample times are estimated on that same clock by time exchange. Exposure, buffering and transport delay affect timing. The nearest valid sample must be within 5,000 µs by default. Set `--tolerance-us` to change this matching threshold. Physical sync accuracy remains unmeasured. Out-of-range matches, invalid spans and excessive deltas are blank.

## Index an existing Ego export

```shell
python -m ego replay ./part0001 --side left --view up --out left.csv
python -m ego replay ./part0001 --side right --view depth_rgb --out right.csv
```

Select one unpacked `partNNNN` directory and one view from `up`, `left`, `right`, or `depth_rgb`. Files must share a prefix, segment number and microsecond clock domain. The reader accepts camera PTS tables with `timestamp_us` and wrist tables with `host_us` and `time_valid`. It skips receive-time fallback rows. By default only CSVs are read. Use `--check-video` to decode the corresponding MP4 and check the count. Choose an unused output path.

```python
from ego import record, replay

report = record("recordings/demo02", demo=True)
for frame in replay("recordings/demo02/part0001", side="left"):
    print(frame["frame"], frame["emg_row"], frame["imu_row"])
```

Live output contains one video view and SDK wrist data. Vendor controls, MCAP, depth maps, audio and glove solving are outside this release. Import into a third-party viewer has not been validated.

---

## 简体中文

[English](#band--ego-recording) · **手环 + Ego 联合录制**　｜　[SDK 首页](../README.md#简体中文) · [手环字段与单位](../docs/data-files.md)

在同一台电脑上录制一只 USB 直连 XJ002 手环和一台第一视角相机。默认使用 UVC，也可指定 Orbbec 原生 SDK。已有录制可按左右手和相机视角分别读取。联合采集使用 Python，原有 Viewer 继续用于手环。硬件兼容性、持续采集性能与物理同步精度待实测。

### 先运行两秒合成示例

完整解压联合版，在含有 `ego` 和 `sdk` 的根目录中使用独立的 Python 3.10+ 环境。首次安装需要联网。

```shell
python -m pip install ./sdk/python -r ego/requirements.txt
python -m ego demo --out recordings/demo01
python -m ego replay recordings/demo01/part0001 --side left --view up --check-video --out recordings/demo01/checked.csv
```

示例循环使用随包的合成信号，生成 60 帧 MP4、4,000 个肌电点和 1,600 个 IMU 点。打开 `recordings/demo01/part0001/session_camera_up_part0001.mp4` 查看帧号。重放检查应得到 60 帧全部匹配。重复执行请换新目录和新文件名。

### 方式一 · UVC 实机录制（默认）

先确认相机编号、串口、佩戴侧和拍摄许可。关闭占用设备的其他程序，包括 Viewer。相机编号 0 可能是电脑内置相机。将示例中的端口和编号替换成实际值。左右手和视角为手动标注。

```shell
python examples/python/02_stream.py
python -m ego record recordings/run01 --port COM5 --side right --camera 1 --view up --duration 10
```

Linux 串口示例为 `/dev/ttyACM0`。相机先启动，手环采集 10 秒后结束，随后解码检查视频帧数。建议先做短录制。相机使用驱动默认分辨率，需支持偶数宽高的彩色帧和本机 MP4 编码。异常中断后保留已写文件，检查 `quality.json`。请勿将私人影像和设备数据提交到公开仓库。

### 方式二 · Orbbec Ego 原生录制

Windows x64 参考包为厂商 2026-12-01 beta 目录的 `OrbbecSDK_v2.10.6_202611211506_2cabec04_win_x64.zip`。请单独获取并完整解压，保留 `bin` 内的配置、依赖和 `extensions`。同为 2.10.6 的其他构建可能缺少 Ego 功能。程序检查版本和接口，构建号请核对压缩包名。使用与运行库架构一致的 Python。

先安装依赖，替换 SDK 路径，执行只读枚举。确认拍摄许可并关闭占用设备的程序。将最后一行的 `CAMERA_UID` 替换为列表中目标设备的 UID，按实际情况填写手环端口和佩戴侧。设备标识和厂商日志请留在本地。

```shell
python -m pip install ./sdk/python -r ego/requirements-orbbec.txt
python -m ego devices --orbbec-sdk "D:/OrbbecSDK"
python -m ego record recordings/native01 --port COM5 --side right --backend orbbec --orbbec-sdk "D:/OrbbecSDK" --uid "CAMERA_UID" --stream color --duration 10
```

- `--orbbec-sdk` 指向包含 `bin/OrbbecSDK.dll` 的目录或库文件，也可设置 `ORBBEC_SDK_ROOT`。Linux 可指定对应的 `lib/libOrbbecSDK.so`，尚未验证该平台的厂商库。原生模式不可同时传 `--camera`，失败时不会打开 UVC 相机。
- `--stream` 每次选一路设备支持的 H.264 流，默认 `color`。双目机型可分别尝试 `left` 或 `right`，另支持 `top`。文件视角默认左右流对应同名视角，其他为 `up`。`--view` 只修改文件标注。回放时传相同视角。
- 采集时先写临时 `.h264`，结束后使用 PyAV 无重编码封装为 MP4，再校验帧数。需预留双份视频空间。要求首帧为关键帧，每个 SDK 帧对应一幅 Annex B 图像，无 B 帧重排。封装失败保留码流供检查。
- `_pts.csv` 的 `timestamp_us` 是主机取到帧集时的时间，用于对齐。另外保留设备时间 `device_us`、厂商系统时间 `sdk_system_us`、SDK 序号 `frame_index`、可选传感器帧号 `sensor_frame_number` 和字节数 `payload_bytes`。原始时钟各自独立。相邻帧号跳变会增加 `quality.json` 的 `frame_discontinuities` 并将 `complete` 置为 false。

### 按时间取样

| 文件 | 用途 |
| --- | --- |
| `part0001/*_camera_up_part0001.mp4` 和同名 `_pts.csv` | 视频及逐帧时间戳 `timestamp_us`。帧率仅用于播放，对齐以 CSV 为准。 |
| `part0001/*_wristband_right_emg_part0001.csv` 和 `*_imu_part0001.csv` | 手环 SDK 的原始列、`host_time_us` 和 `sync_rtt_us`。无有效对时则留空。 |
| `alignment.csv` | 每帧对应的 `emg_row` 和 `imu_row` 为从 0 开始的数据行号，不计表头。差值为样本时间减去帧时间，单位 µs。 |
| `quality.json` | 查看 `complete`、`stage` 和 `issues`。`coverage` 包含相机预热和停机阶段，`window_coverage` 仅统计手环采集期间的联合匹配率。 |

#### 验收与离线恢复

原生模式在连接手环前检查 H.264 首帧能否独立解码，记录运行库 SHA-256 和已识别的构建号。其他构建会提示警告，复现实验建议使用上述参考构建。

实录要求手环质量通过、解码帧数与索引一致、原生帧号连续、实际时长达到请求时长的 99%。手环采集期间，至少 90% 的帧须同时匹配两路信号，每路信号有效对时样本也须达到 90%。匹配时跳过标有 `gap_before` 的缺口。已知帧率时要求收到至少 90% 的预期整帧数。UVC 未报告帧率时，播放估值不参与帧数验收。含首尾的最长停帧不得超过 250 毫秒与三个帧周期中的较大值。实测帧率、最大间隔、尾部间隔分别见 `actual_fps`、`max_gap_us`、`tail_gap_us`。这些阈值用于判断数据是否可用，物理同步精度仍需实测。

中断后请先停止采集，保留整个录制目录。指定新目录并预留原始码流和 MP4 所需的空间。

```shell
python -m ego recover recordings/native01 --out recordings/recovered01
```

恢复工具读取 `quality.json` 和 `part0001`，根据完整的 PTS 行封装 H.264 从开头到最后一个完整帧的数据，或复制已有的可解码 MP4。旧版原始码流若缺少帧率记录且已确认是 30 FPS，可加 `--fps 30`。未使用的尾部字节见 `unused_raw_bytes`。手环两路 CSV 齐全时重建对齐索引，缺失时仅恢复视频。原目录保持不变，缺失数据不会自动填补，恢复结果始终为 `complete=false`。缺失关键帧、码流损坏或 UVC 视频未正常结束时可能无法恢复。

实机使用同一主机时基。相机在读帧返回时打点，手环使用时钟交换估算采样时间。USB 缓冲、曝光和驱动延迟会影响结果。默认选取有效范围内最近的样本，最大差值为 5,000 µs，可用 `--tolerance-us` 调整。这个阈值不能用作硬件同步精度。范围外、跨无效行或超差时留空。

### 读取已有 Ego 导出目录

```shell
python -m ego replay ./part0001 --side left --view up --out left.csv
python -m ego replay ./part0001 --side right --view depth_rgb --out right.csv
```

逐段指定已解压的 `partNNNN`。支持 `up`、`left`、`right`、`depth_rgb`，每次选一路。相机和手环文件需同前缀、同段号和同一微秒时基。可读含 `timestamp_us` 的相机 PTS 表与含 `host_us`、`time_valid` 的手环表，仅使用有效映射，跳过接收时间回退行。默认只读 CSV，加 `--check-video` 解码同名 MP4 核对帧数。输出文件必须尚不存在。

```python
from ego import record, replay

report = record("recordings/demo02", demo=True)
for frame in replay("recordings/demo02/part0001", side="left"):
    print(frame["frame"], frame["emg_row"], frame["imu_row"])
```

本版实录只生成单视角视频和手环 SDK 数据。未提供厂商私有控制、MCAP、深度图、音频或手套解算，也未验证第三方 Viewer 能直接导入本版录制。
