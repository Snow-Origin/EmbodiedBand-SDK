# EMG / IMU Viewer · V1.68

**English** · [简体中文](README_ZH.md)

[Documentation](../../docs/README.md) · [Quick start](../../docs/quick-start_EN.md) · [Connections](../../docs/sop/connection_EN.md) · [Recording](../../docs/sop/recording_EN.md)

The Qt Quick Viewer has **Single**, **Dual** and **Firmware** tabs. Direct USB is selected initially. The public build excludes the factory workstation, serial-number erasure and hand identity writes.

For live 200 Hz Wi-Fi, stop recording and open **IMU settings** to select 20 or 5 samples per packet for this connection. Clock status distinguishes PTP from PTP holdover. Wi-Fi IMU CSV includes per-sample timing. Viewer requests missing EMG ranges. For automatic IMU recovery use the Python SDK.

> The SDK's MIT license excludes the Viewer executable. See the [third-party notices](../../docs/Viewer-Third-Party-Notices.txt). Contact [Snow Origin](https://snoworigin.tech/zh) about permissions to use or redistribute Viewer.

## Run in English

Extract the SDK on Windows x64 and double-click [EMGIMUViewer.exe](EMGIMUViewer.exe). The standalone executable includes its runtime, so no Python installation is required. The first launch uses Chinese. Choose **English** in the top bar to save your preference. Use `--lang en` or `--lang zh` for one launch.

To check the interface, transport libraries and firmware page without accessing a device, run this optional self-test from the SDK root in PowerShell. Exit code `0` means it passed.

```powershell
$p = Start-Process -FilePath .\tools\viewer\EMGIMUViewer.exe -ArgumentList '--lang','en','--selftest' -PassThru -Wait
$p.ExitCode
```

Logs, device messages, some diagnostics and native dialogs may use the original or system language.

## Capture and inspect

![EMG grid in Single mode with device and stream status on the left and recording controls above](../../docs/assets/en/viewer-single.png)

1. Power on the band, select **USB wired**, click **Scan**, choose your device, then **Connect**. Other options include USB BLE gateway, Direct BLE, Wi-Fi UDP and Wi-Fi private.
2. Switch between **EMG** and **IMU · 9 axes**. Select a 3, 5 or 10 second window and adjust the vertical scale. Click an EMG plot to inspect that channel’s spectrum. You can also view all 16 spectra, measure SNR or inspect 3D pose.
3. Check the recording folder in **Settings**. Click **Record** and then **Stop recording**. Normal live EMG recordings use µV. IMU values remain raw. [File details](../../docs/data-files_EN.md)
4. Disconnect before running an SDK example. Network provisioning and USB startup settings can change the next boot mode. Leave them unchanged for routine USB capture.

### Compare EMG channels

![Aligned view stacks the EMG channels on a shared time axis](../../docs/assets/en/viewer-aligned.png)

In **Single** mode, use the upper-right controls on the EMG page to switch between **Grid view** for individual channels and **Aligned view** for a shared time axis. Choose the same fixed range when comparing amplitudes.

Enable **Show RMS for the visible time window** in **Settings** to see each channel’s root mean square. **Freeze** pauses the time-domain display while data reception and recording continue. Resume to return to the latest samples.

Direct BLE tracks startup data separately and excludes those samples from recordings. After stopping, wait for the files to finish writing, then check the matching [`*.quality.json` report](../../docs/data-files_EN.md).

## Dual mode

Disconnect the single session and select **Dual**. Connect both bands directly over USB (default) or put both on the same LAN using standard Wi-Fi UDP. Click **Scan**, choose two different bands and click **Connect both**.

**EMG view** selects the panels to display. The recording selector next to the timer determines which devices write files. Each panel tracks input rate, received and missing samples, and packet counts when available. Sample loss divides missing samples by the total received plus missing. Late Wi-Fi repairs can fill gaps in the CSV without redrawing earlier points. [Check identities, output files and interruptions](../../docs/sop/dual-recording_EN.md)

## Update firmware

Stop recording and disconnect both capture modes. Under **Firmware**, select a compatible V1.68 format 2 `.sofw` file. Use **Band OTA update** for direct BLE or Wi-Fi. The USB buttons start flashing the band or dongle immediately. Read the [firmware guide](../../docs/sop/firmware_EN.md) first.
