# Snow Origin EmbodiedBand SDK

[简体中文](README.md) · **English**

**XJ002 V1.68 · Direct USB · Python SDK 0.2.0a2 preview**

[Releases](https://github.com/Snow-Origin/EmbodiedBand-SDK/releases) · [Download the ZK source ZIP](https://github.com/Snow-Origin/EmbodiedBand-SDK/archive/refs/heads/ZK.zip) · [Compatibility](docs/compatibility_EN.md) · [Builds and releases](docs/release_EN.md)

Connect the band to your computer with a USB-C data cable to inspect 16 channels of surface electromyography (EMG) and nine axes of motion data (IMU). Record both streams as CSV files or use the synthetic examples without a device.

![Direct USB connection and power-on sequence](docs/assets/en/usb-start.svg)

| Task | Guide |
| --- | --- |
| Set up a band | [Quick start](docs/quick-start_EN.md) · [Fit and signal checks](docs/sop/wearing_EN.md) · [Viewer](tools/viewer/README_EN.md) |
| Understand feedback | [Button, LEDs and vibration](docs/sop/buttons-leds_EN.md) · [Charging and shutdown](docs/sop/charging_EN.md) |
| Capture data | [Connections](docs/sop/connection_EN.md) · [Recording](docs/sop/recording_EN.md) · [CSV fields and quality reports](docs/data-files_EN.md) |
| Update a band or receiver | [USB firmware guide](docs/sop/firmware_EN.md) · [Firmware screen](docs/assets/en/viewer-flash.png) |
| Write an application | [Python SDK](sdk/python/README_EN.md) · [Seven examples](examples/python/README_EN.md) · [Sample files](samples/README_EN.md) |
| Integrate with ROS 2 | [ROS 2 SDK](ros2/README_EN.md) · [Electrode map and units](docs/protocol/electrodes_EN.md) |
| Use two bands | [Left/right identity and clock alignment](docs/sop/dual-recording_EN.md) |
| Build a receiver | [Protocol reference](docs/protocol/README_EN.md) · [Data and time](docs/protocol/data-model_EN.md) |
| Get help | [Troubleshooting](docs/sop/troubleshooting_EN.md) · [Change history](CHANGELOG_EN.md) |

## Run the English Viewer

On Windows with Python 3.12, open PowerShell in the extracted repository. Install dependencies once, including when upgrading from a capture-only build.

```powershell
py -3.12 tools/viewer/EMGIMUViewer.py --install-deps
py -3.12 tools/viewer/EMGIMUViewer.py --lang en
```

Power on the band. Leave **USB wired** selected, click **Scan**, choose your band and click **Connect**. Select **Record** to save data. Disconnect before switching to the **Firmware** tab. Routine capture does not require a firmware update.

![English Viewer with synthetic EMG signals](docs/assets/en/viewer.png)

The screenshot uses synthetic signals. The Viewer waits for a connection on startup. [See the IMU view](docs/assets/en/viewer-imu.png).

## Try the SDK offline

Use Python 3.10 or later, preferably in a virtual environment.

```powershell
python -m pip install ./sdk/python
python examples/python/01_replay.py
python examples/python/07_motion.py --demo --lang en
```

Expect `EMG 16 / IMU 10 samples OK`. The motion example generates a comparison chart. Live Python capture currently supports direct USB only. The Viewer also has BLE, Wi-Fi UDP and two receiver modes. Hardware verification is pending.

![Synthetic motion comparison](docs/assets/en/motion.svg)
