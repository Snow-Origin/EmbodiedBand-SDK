# Change history

**English** · [简体中文](CHANGELOG.md)

![Viewer with the EMG grid and single-band controls](docs/assets/en/viewer-single.png)

## 0.4.17 · Viewer capture and Wi-Fi protocol

- Snow Origin's SDK code and examples use the [MIT License](LICENSE) across Python, C/C++, ROS 2 and Ego. Viewer is licensed separately.
- Both SDK editions include the [Viewer Python source](tools/viewer/EMGIMUViewer.py) and Windows launcher. Follow the [setup guide](tools/viewer/README.md) to install dependencies before first use.
- Viewer updates the single and dual dashboards with an aligned EMG view, window RMS and display freeze. Live recordings add per-sample ADS status, per-band quality reports and valid overlap intervals for both wrists.
- Direct BLE separates discovery and connection timeouts, counts startup samples separately and checks final fragments on disconnect. Wi-Fi improves gap recovery at recording stop and checks saved data before resuming batch uploads.

- Track firmware 0.3.10 with PTP UTC reports, holdover and legacy host sync. Synchronized Python CSV files and raw ROS 2 messages add `sync_source`. Rebuild ROS 2 subscribers and C clients using `wrist_context`.
- Python requests missing EMG samples and IMU packets and applies historical clock mappings. C adds control builders and IMU replay parsing. Viewer adds clock status, Wi-Fi IMU timing columns and 5/20-sample grouping.
- Offline and simulated checks only. Live recovery and cross-device accuracy remain unverified.

## 0.4.16 · Viewer language switch

- Open `EMGIMUViewer.cmd` on Windows. Select **中文** or **English** in the top bar to change the interface immediately. The Viewer starts in Chinese on first use and remembers your choice.
- Switching languages keeps the selected connection and recording scope. The `--lang zh` and `--lang en` overrides apply to one launch.

## 0.4.15 · Joint capture reliability

- Check frame counts, stalls, joint matches and both sensor clock mappings during the band recording interval. Avoid matching across marked gaps.
- Check the first native H.264 frame before connecting the band and record the Orbbec library fingerprint. Preserve failed recordings and support offline recovery.
- Run UVC and simulated Orbbec capture and recovery tests on Windows, Linux and macOS. Physical synchronization remains unverified.

## 0.4.14 · Optional native Orbbec capture in the combined edition

- UVC remains the default. Select one Orbbec Ego device by UID to record one H.264 stream into MP4. Install the vendor SDK 2.10.6 separately.
- Preserve device, SDK system and host receipt timestamps per frame. Frame counter discontinuities flag an incomplete recording. Live capture and physical sync accuracy await validation.

## 0.4.13 · Wireless band updates in the Viewer

- The Firmware page now supports direct BLE and Wi-Fi OTA from the same V1.68 format 2 package used for USB flashing. Band and dongle USB updates remain available.
- Confirm the band and version, cancel before commit, and verify the build after reboot. Packages with U8 configuration check it and request USB power if a write is needed. Both editions include the bilingual Viewer. Firmware is supplied separately.

## 0.4.12 · Retransmission across large EMG gaps

- The Python SDK now requests the most recent 200 missing EMG samples over Wi-Fi or ESP-NOW when a gap exceeds 200 samples. Previous versions skipped the entire gap.
- Unrecovered data still triggers `gap_before` and appears in the quality report. IMU and BLE do not support this retransmission. Recovery rates on hardware remain unverified.

## 0.4.11 · Wristband developer guide and desktop capture

- Added the Chinese PDF, an offline dual Wi-Fi alignment report and an optional BLE mode request. Mode switching needs compatible firmware.
- Added Windows and macOS C USB examples and macOS and MinGW CI. Physical validation remains pending.

## 0.4.10 · Band and Band + Ego editions

- Two standalone archives share the wristband APIs and setup skill. The combined edition adds Python recording for one USB band and a UVC camera, frame indexing and a synthetic demo. Live timing accuracy is pending validation.
- Band clock exchange and camera reads use a shared high-resolution timer to reduce duplicate timestamps on Windows.

## 0.4.9 · Bilingual guides and SDK download

- The [home page](README.md) links directly to the complete SDK ZIP, including the Python wheel, C/C++ SDK, ROS 2 package and Viewer.
- All README pages open in English with a Simplified Chinese switch. The [documentation index](docs/README.md) links to setup, dual recording and integration examples.
- Updated the XJ002 wearing illustration. Viewer and device protocols are unchanged from 0.4.8.

## 0.4.8 · Dual Viewer

- [Dual mode](tools/viewer/README.md) supports two USB bands or two ordinary Wi-Fi UDP bands on one computer. Each panel shows 16 EMG channels, input rate, sample count and sample loss. Single mode retains all five links and defaults to direct USB.
- Choose display and recording scopes independently. Files use reported sides or device A/B when sides match or are unknown. Wi-Fi plots and CSVs handle delayed retransmissions independently.
- Updated both languages, screenshots and the [recording guide](docs/sop/dual-recording_EN.md). Firmware updates can verify U8 over USB on compatible bands. Physical tests for two-band capture, clock accuracy and flashing are pending.

## 0.4.7 · Two bands on one computer

- [Python dual recording](docs/sop/dual-recording_EN.md) and [ROS 2 dual launch](ros2/README.md) support two ordinary Wi-Fi bands on one computer. Two USB ports remain the default.
- One UDP listener routes by address. Verify hands before capture and track clocks, gaps and files per band. Use two USB bands or two Wi-Fi bands. Single-band mode retains all five transports.

## 0.4.6 · Wireless capture

- Python and ROS 2 now support BLE, Wi-Fi UDP, BLE Dongle and ESP-NOW Dongle alongside direct USB. USB remains the default.
- Added address-based discovery, wireless identity checks, F2/F3 reassembly, ER/BP1 decoding, loss recovery and per-link status. [Connection examples](sdk/python/README.md)

## 0.4.5 · Unified SDK bundle

- C/C++, Python and ROS 2 share version 0.4.5 with separate [SDK entry points](sdk/README.md). One ZIP includes the Python wheel and checksums.

- Added [C / C++ SDK](sdk/c/README.md), Linux USB capture and virtual serial testing. Python now exposes serials, full hand codes and optional Q15 recording. Default CSV columns are unchanged.

- Expanded [USB, BLE, Wi-Fi, BLE Dongle and ESP-NOW Dongle protocols](docs/protocol/README.md), shared controls and wire examples. Added wireless hand ID and full code parsing in C.

## 0.2.0a2 · ROS 2 preview

- Added the [Jazzy bridge](ros2/README.md), raw blocks, SI topics, status and a dual launch file.
- Added a [candidate electrode map](docs/protocol/electrodes.md) and Python conversions. Existing CSV order is unchanged.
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
