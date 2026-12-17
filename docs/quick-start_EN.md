# Your first USB recording

**English** · [简体中文](quick-start.md)

[Home](../README.md) · [Documentation](README.md) · [Button and LED reference](sop/buttons-leds_EN.md) · [Troubleshooting](sop/troubleshooting_EN.md)

Use an XJ002 V1.68 band, a USB-C **data** cable and a Windows computer with Python 3.12. Direct USB needs no receiver, pairing or Wi-Fi.

For two bands, see [Dual recording](sop/dual-recording_EN.md). This walkthrough uses **Single**.

## 1. Install and launch

Extract the [SDK ZIP](https://github.com/Snow-Origin/EmbodiedBand-SDK/releases). Open PowerShell in the directory containing `sdk`, `tools` and `examples`.

```powershell
py -3.12 tools/viewer/EMGIMUViewer.py --install-deps
py -3.12 tools/viewer/EMGIMUViewer.py --lang en --selftest
py -3.12 tools/viewer/EMGIMUViewer.py
```

The first two commands install and test the Viewer. Installation requires internet access. You can skip the SDK. Choose **English** in the top bar on first launch. The Viewer remembers your choice. For later sessions, double-click [EMGIMUViewer.cmd](../tools/viewer/EMGIMUViewer.cmd). Without a band, see the [Viewer screenshots](../tools/viewer/README.md#preview) or [offline examples](../README.md#replay-data-without-a-band). Only use the [firmware guide](sop/firmware_EN.md) if you need an update.

> New firmware may breathe in the same mode colors in place of rapid flashes. Confirm the mode by connecting.

## 2. Connect and power on

![Connect the band directly to the computer and hold the button for about one second](assets/en/usb-start.svg)

1. Check [fit, side and orientation](sop/wearing_EN.md).
2. Connect the band directly. A powered-off band may start charging only. Hold the button for about one second and release.
3. Look for a fast yellow flash. For blue or white, see [switching modes](sop/connection_EN.md). Close any other program using the port.

## 3. Check both streams

![Select USB wired, scan, connect, check both counters and record](assets/en/viewer-guide.svg)

The diagram shows both views together. The Viewer has separate [EMG](assets/en/viewer.png) and [IMU](assets/en/viewer-imu.png) tabs.

Under **Device**, select **USB wired**, click **Scan**, select the band, then click **Connect**. For a receiver, choose the matching [connection](sop/connection_EN.md).

Confirm that **EMG samples** and **IMU samples** both rise under **Stream status**. Rest, grip gently, then relax while watching **EMG · 16 ch**. Select **IMU · 9 axes** and turn your wrist to check acceleration, angular velocity and magnetic field.

## 4. Save a short recording

![Record for ten seconds, stop, then open the folder in Settings](assets/en/recording.svg)

Click **Record**. After about ten seconds, click **Stop recording** and wait for writing to finish. Open **Settings → Open folder** under **Recording folder**. Check for `emg_*.csv` and `emg_*.imu.csv` with the same prefix, then click **Disconnect**. [Check the files](sop/recording_EN.md).
