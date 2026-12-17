# Snow Origin EmbodiedBand SDK

**English** · [简体中文](README_ZH.md)　｜　[SDK index](sdk/README.md) · [Documentation](docs/README.md) · [Troubleshooting](docs/sop/troubleshooting_EN.md)

The XJ002 V1.68 wristband records **16 channels of surface EMG and nine axes of motion data**. Use the Viewer to inspect signals and save CSV files, or stream data to an application or robot with Python, C/C++ or ROS 2.

**Band edition 0.4.14** · Record one or two wristbands without camera dependencies. <!-- band -->

**Band + Ego edition 0.4.14** · [Record a USB band with a first-person camera](ego/README.md) using UVC (default) or the native Orbbec SDK. <!-- ego -->

[Wristband guide · PDF in Chinese](docs/EmbodiedBand-Guide-ZH.pdf) · [Published ZIPs](https://github.com/Snow-Origin/EmbodiedBand-SDK/releases) · [Compatibility](docs/compatibility_EN.md)

<p align="center">
  <img src="docs/assets/snow-origin-on-black.svg" width="100%" alt="雪梦未来 · Snow Origin">
</p>

![Illustration of the XJ002 on the forearm. Follow the markings on your band for orientation.](docs/assets/wearing.png)

## Start here

| Goal | First step | What to expect |
| --- | --- | --- |
| Inspect data without a band | Open the [EMG sample](samples/emg.csv) or [IMU sample](samples/imu.csv) | One row per sample, no installation required |
| Record in the Viewer | [Record 10 seconds](docs/quick-start_EN.md) · [Record two bands](docs/sop/dual-recording_EN.md#dual-recording-in-the-viewer) | View both signals and save CSV files per device |
| Build an application | [Python](sdk/python/README.md) · [C / C++](sdk/c/README.md) | Replay a shared sample, then read live data |
| Connect a robot | [ROS 2 Jazzy](ros2/README.md) | Subscribe to EMG and IMU topics and record with rosbag2 |

The Viewer, Python SDK and ROS 2 default to direct USB. A single band supports [five connections](docs/sop/connection_EN.md). Two bands require two direct USB connections or two standard Wi-Fi UDP connections. Disconnect before switching applications.

<details open>
<summary>Preview single and dual modes in the Viewer (synthetic data)</summary>

![Viewer showing 16 channels of EMG for one band](docs/assets/en/viewer.png)

![Viewer showing two sets of EMG channels in dual mode](docs/assets/en/viewer-dual.png)

[See the nine-axis IMU view](docs/assets/en/viewer-imu.png) · [Viewer guide](tools/viewer/README.md)

</details>

## Deploy with an AI agent

Open this checkout at the SDK root and point your agent to the [EmbodiedBand SDK skill](.agents/skills/embodiedband-sdk/SKILL.md). If you are starting from the GitHub URL, clone the SDK branch explicitly: `git clone --branch ZK https://github.com/Snow-Origin/EmbodiedBand-SDK.git`. [AGENTS.md](AGENTS.md) is the repo entry point for agents.

> Read `.agents/skills/embodiedband-sdk/SKILL.md`. Set up the Python SDK on this machine, run the no-device replay, and report the result. Do not change device settings.

You can ask for Windows Viewer, C/C++, or ROS 2 Jazzy instead of Python.

## Replay data without a band

Use Python 3.10 or later. The Viewer is optional. Extract the SDK ZIP and open a terminal in the folder containing `sdk`, `examples` and `samples`. A virtual environment is recommended. The first installation needs internet access.

```shell
python -m pip install ./sdk/python
python examples/python/01_replay.py
```

Look for `EMG 16 / IMU 10 samples OK`. The numbers refer to **sample counts** for the two streams.

Run `python examples/python/03_record.py --replay` to export `emg.csv`, `imu.csv` and `quality.json` to the folder printed in the terminal. [Read the fields and units](docs/data-files_EN.md)

## Compare movements

Run `python examples/python/07_motion.py --demo --lang en` and open `motion.svg` in the output folder. Look for a rise in EMG during a grip and in angular velocity during wrist rotation.

![Synthetic demo showing the EMG response to a grip and angular velocity during rotation](docs/assets/en/motion.svg)

These synthetic signals use separate scales. With a band, follow four prompts to compare your own movements. [See the motion example](examples/python/README.md#motion-comparison)

[Nine Python examples](examples/python/README.md) · [Electrodes and units](docs/protocol/electrodes_EN.md) · [Protocols](docs/protocol/README.md) · [Changelog](CHANGELOG_EN.md) · [Downloads and verification](docs/release_EN.md)
