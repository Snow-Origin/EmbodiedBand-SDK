# Your first USB recording

**English** · [简体中文](quick-start.md)

[Home](../README.md) · [Documentation](README.md) · [Button and LED reference](sop/buttons-leds_EN.md) · [Troubleshooting](sop/troubleshooting_EN.md)

Use an XJ002 V1.68 band, a USB-C **data** cable and a Windows x64 computer. Direct USB needs no receiver, pairing or Wi-Fi.

For two bands, see [Dual recording](sop/dual-recording_EN.md). This walkthrough uses **Single**.

## 1. Open the Viewer

Extract the [SDK ZIP](https://github.com/Snow-Origin/EmbodiedBand-SDK/releases). Open `tools/viewer/` and double-click [EMGIMUViewer.exe](../tools/viewer/EMGIMUViewer.exe). Choose **English** in the top bar. Viewer remembers your choice and runs without a separate Python installation.

You can run a [self-test](../tools/viewer/README.md#run-in-english) before connecting. See the [firmware guide](sop/firmware_EN.md) only if you need an update.

> New firmware may breathe in the same mode colors in place of rapid flashes. Confirm the mode by connecting.

## 2. Connect and power on

![Connect the band directly to the computer and hold the button for about one second](assets/en/usb-start.svg)

1. Check [fit, side and orientation](sop/wearing_EN.md).
2. Connect the band directly. A powered-off band may start charging only. Hold the button for about one second and release.
3. Look for a fast yellow flash. For blue or white, see [switching modes](sop/connection_EN.md). Close any other program using the port.

## 3. Check both streams

![Viewer waiting for a USB connection with the EMG and IMU tabs above the plots](assets/en/viewer-single.png)

Under **Current device**, select **USB wired**, click **Scan**, select the band, then click **Connect**. For a receiver, choose the matching [connection](sop/connection_EN.md).

Rest, grip gently and relax while watching the EMG traces and RMS readings. Select **IMU · 9 axes** and turn your wrist to check acceleration, angular velocity and magnetic field. If the traces stop moving, look for **Resume** at the top right. Freezing the display leaves capture and recording running.

## 4. Save a short recording

![Record for ten seconds, stop, then open the folder in Settings](assets/en/recording.svg)

Click **Record**. After about ten seconds, click **Stop recording** and wait for writing to finish. Open the recording folder in **Settings**. Check for `emg_*.csv`, `emg_*.imu.csv` and `emg_*.quality.json` with the same prefix, then click **Disconnect**. [Check the files](sop/recording_EN.md).
