# Band + Ego recording

**English** · [简体中文](README_ZH.md)　｜　[SDK home](../README.md) · [Band fields and units](../docs/data-files_EN.md)

Record one USB XJ002 wristband and one first-person USB/UVC camera on the same host with Python. For existing sessions you can select a wrist and a view independently. The Viewer remains a wristband tool. Live compatibility, sustained performance and physical sync accuracy require hardware validation.

## Try a two-second synthetic session

Extract the combined ZIP. In a Python 3.10+ virtual environment, run from the folder containing `ego` and `sdk`. Installation may need internet access.

```shell
python -m pip install ./sdk/python -r ego/requirements.txt
python -m ego demo --out recordings/demo01
python -m ego replay recordings/demo01/part0001 --side left --view up --check-video --out recordings/demo01/checked.csv
```

The demo repeats the bundled synthetic signal to produce 60 MP4 frames, 4,000 EMG and 1,600 IMU samples. Open `recordings/demo01/part0001/session_camera_up_part0001.mp4` to see the frame numbers. Expect 60 matched frames. Use fresh paths for another run.

## Record devices

Check camera permission, camera index, serial port and wrist side. Close other programs using the devices, including the Viewer. Index 0 may be the built-in webcam. Replace the example port and camera index. The wrist side and view are manual labels.

```shell
python examples/python/02_stream.py
python -m ego record recordings/run01 --port COM5 --side right --camera 1 --view up --duration 10
```

A Linux port might be `/dev/ttyACM0`. The camera starts first. The band records for ten seconds, then the video is decoded to verify its frame count. Start with a short run. The camera must provide color frames with even dimensions at its default resolution. Local MP4 encoding is required. Inspect `quality.json` and retained files after an interruption. Keep personal recordings and device data private.

## Read the timeline

| File | Contents |
| --- | --- |
| `part0001/*_camera_up_part0001.mp4` and sibling `_pts.csv` | Video and per-frame `timestamp_us`. Use the CSV for alignment. The nominal frame rate only controls playback. |
| `part0001/*_wristband_right_emg_part0001.csv` and `*_imu_part0001.csv` | Standard raw band columns with `host_time_us` and `sync_rtt_us`. Unavailable time mappings are blank. |
| `alignment.csv` | Frame to `emg_row` and `imu_row`, zero-based excluding headers. Delta is sample time minus frame time in µs. |
| `quality.json` | `complete` requires a passing band report, consistent frame count and at least one frame matched to both streams. Inspect `coverage` and band gaps separately. |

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
