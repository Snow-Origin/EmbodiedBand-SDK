# Snow Origin EmbodiedBand SDK

[简体中文](README.md) · **English**　｜　[Download ZK source ZIP](https://github.com/Snow-Origin/EmbodiedBand-SDK/archive/refs/heads/ZK.zip) · [SDK index](sdk/README_EN.md) · [Documentation](docs/README_EN.md) · [Troubleshooting](docs/sop/troubleshooting_EN.md)

Capture **16 channels of surface EMG and nine axes of IMU data** from the XJ002 wristband. View signals and record CSV files in the Viewer, or stream data into your application or robot.

> XJ002 V1.68 · SDK 0.4.8 preview. Hardware compatibility and dual-band timing accuracy are pending validation. [Check compatibility](docs/compatibility_EN.md)

![Illustration of the XJ002 on the forearm. Follow the markings on your band for orientation.](docs/assets/wearing.png)

## Start here

| Goal | First step | What to expect |
| --- | --- | --- |
| Inspect data without a band | Open the [EMG sample](samples/emg.csv) or [IMU sample](samples/imu.csv) | One row per sample, no installation required |
| Record in the Viewer | [Record 10 seconds](docs/quick-start_EN.md) · [Record two bands](docs/sop/dual-recording_EN.md#dual-recording-in-the-viewer) | View both signals and save CSV files per device |
| Build an application | [Python](sdk/python/README_EN.md) · [C / C++](sdk/c/README_EN.md) | Replay a shared sample, then read live data |
| Connect a robot | [ROS 2 Jazzy](ros2/README_EN.md) | Subscribe to EMG and IMU topics and record with rosbag2 |

The Viewer, Python SDK and ROS 2 default to direct USB. A single band supports [five connections](docs/sop/connection_EN.md). Two bands require two direct USB connections or two standard Wi-Fi UDP connections. Disconnect before switching applications.

<details>
<summary>Preview single and dual modes in the Viewer (synthetic data)</summary>

![Viewer showing 16 channels of EMG for one band](docs/assets/en/viewer.png)

![Viewer showing two sets of EMG channels in dual mode](docs/assets/en/viewer-dual.png)

[See the nine-axis IMU view](docs/assets/en/viewer-imu.png) · [Viewer guide](tools/viewer/README_EN.md)

</details>

## Replay data without a band

Use Python 3.10 or later. The Viewer is optional. Extract the source ZIP and open a terminal in the folder containing `sdk`, `examples` and `samples`. A virtual environment is recommended. The first installation needs internet access.

```shell
python -m pip install ./sdk/python
python examples/python/01_replay.py
```

Look for `EMG 16 / IMU 10 samples OK`. The numbers refer to **sample counts** for the two streams.

Run `python examples/python/03_record.py --replay` to export `emg.csv`, `imu.csv` and `quality.json` to the folder printed in the terminal. [Read the fields and units](docs/data-files_EN.md)

## Compare movements

Run `python examples/python/07_motion.py --demo --lang en` and open `motion.svg` in the output folder. Look for a rise in EMG during a grip and in angular velocity during wrist rotation.

![Synthetic demo showing the EMG response to a grip and angular velocity during rotation](docs/assets/en/motion.svg)

These synthetic signals use separate scales. With a band, follow four prompts to compare your own movements. [See the motion example](examples/python/README_EN.md#motion-comparison)

[Seven Python examples](examples/python/README_EN.md) · [Electrodes and units](docs/protocol/electrodes_EN.md) · [Protocols](docs/protocol/README_EN.md) · [Changelog](CHANGELOG_EN.md) · [Downloads and verification](docs/release_EN.md)
