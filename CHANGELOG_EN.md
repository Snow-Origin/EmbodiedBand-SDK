# Change history

[简体中文](CHANGELOG.md) · **English**

![Viewer live and firmware controls](docs/assets/en/viewer-guide.svg)

## 0.2.0a2 · ROS 2 preview

- Added the [Jazzy bridge](ros2/README_EN.md), raw blocks, SI topics, status and a dual launch file.
- Added a [candidate electrode map](docs/protocol/electrodes_EN.md) and Python conversions. Existing CSV order is unchanged.
- Added package checks and [firmware request instructions](docs/release_EN.md). Hardware checks remain pending.

## 0.2.0a1 · Wired capture preview

- Added USB discovery, firmware, battery voltage, reported charge and hand queries.
- Added concurrent left and right band capture, clock exchange and session reports. Original timestamps remain available.
- Added per-stream stalls, sequence checks, timing checks, sample rates, flat channels and rail detection.
- Added motion, paired recording and discovery demos, a [release guide](docs/release_EN.md) and [compatibility matrix](docs/compatibility_EN.md).
- Kept default single-band CSV columns. Example 03 adds `quality.json`, retains incomplete recordings and exits with a nonzero code on integrity failure.
- Added English guides, diagrams, an English Viewer launcher and English motion prompts.

## 0.1.0.dev0 · Initial preview

- Introduced direct USB instructions, feedback reference, recording and troubleshooting for XJ002 V1.68.
- Added Python streaming, synthetic replay, CSV and reconnect examples.
- Integrated the V1.68 Viewer with direct USB by default, EMG, nine-axis IMU, spectra, SNR and 3D pose.
- Restored firmware import and separate band and dongle flashing. Run `--install-deps` again when upgrading.
- Documented USB fields, BLE fragments, receivers and Wi-Fi with illustrated setup and protocol guides.

Hardware verification remains open. See [compatibility](docs/compatibility_EN.md).
