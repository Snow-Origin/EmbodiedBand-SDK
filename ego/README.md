# Band + Ego recording

**English** · [简体中文](README_ZH.md)　｜　[SDK home](../README.md) · [Band fields and units](../docs/data-files_EN.md)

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
