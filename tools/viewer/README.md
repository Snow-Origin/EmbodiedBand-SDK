# EMG / IMU Viewer · V1.68

**English** · [简体中文](README_ZH.md)

[Documentation](../../docs/README.md) · [Quick start](../../docs/quick-start_EN.md) · [Connections](../../docs/sop/connection_EN.md) · [Recording](../../docs/sop/recording_EN.md)

The Qt Quick Viewer has **Single**, **Dual** and **Firmware** tabs. Direct USB is selected initially. The public build excludes the factory workstation, serial-number erasure and hand identity writes.

## Run in English

Use Windows and Python 3.12. From the repository root, run the following commands.

```powershell
py -3.12 tools/viewer/EMGIMUViewer.py --install-deps
py -3.12 tools/viewer/EMGIMUViewer.py --lang en --selftest
py -3.12 tools/viewer/EMGIMUViewer.py
```

- The first command needs internet access and creates `.emgimuviewer-venv` next to the launcher. It installs PySide6, NumPy, Bleak, pySerial and esptool 4.13.0. Rerun it when upgrading from a capture-only version.
- Self-test loads the interface, connection modes, network setup, USB settings and firmware page without accessing hardware.
- Double-click [EMGIMUViewer.cmd](EMGIMUViewer.cmd). The first launch uses Chinese. Choose **English** or **中文** next to Settings in the top bar. The interface updates immediately and remembers your choice for your Windows account. Use `--lang en` or `--lang zh` to override the saved language for one launch.
- The [standalone script](EMGIMUViewer.py) works without the SDK. Reinstall dependencies if you move it to a new folder.
- Logs, device-provided strings, some diagnostics and native dialogs may retain the original or system language.

## Capture and inspect

![Viewer control locations](../../docs/assets/en/viewer-guide.svg)

The diagram combines two tabs for reference.

1. Power on the band, select **USB wired**, click **Scan**, choose your device, then **Connect**. Other options include USB BLE gateway, Direct BLE, Wi-Fi UDP and Wi-Fi private.
2. Switch between **EMG · 16 ch** and **IMU · 9 axes**. Set a 3, 5 or 10 second window and adjust the vertical scale. Explore single-channel or all-channel spectra, SNR and 3D pose.
3. Check the recording folder in **Settings**. Click **Record** and then **Stop recording**. Normal live EMG recordings use µV. IMU values remain raw. [File details](../../docs/data-files_EN.md)
4. Disconnect before running an SDK example. Network provisioning and USB startup settings can change the next boot mode. Leave them unchanged for routine USB capture.

## Dual mode

Disconnect the single session and select **Dual**. Connect both bands directly over USB (default) or put both on the same LAN using standard Wi-Fi UDP. Click **Scan**, choose two different bands and click **Connect both**.

![Two Wi-Fi bands with 16 synthetic EMG channels each](../../docs/assets/en/viewer-dual.png)

**EMG view** selects the panels to display. The recording selector next to the timer determines which devices write files. Each panel tracks input rate, received and missing samples, and packet counts when available. Sample loss divides missing samples by the total received plus missing. Late Wi-Fi repairs can fill gaps in the CSV without redrawing earlier points. [Check identities, output files and interruptions](../../docs/sop/dual-recording_EN.md)

## Update firmware

Stop recording and disconnect both capture modes. Under **Firmware**, select a compatible V1.68 format 2 `.sofw` file. Use **Band OTA update** for direct BLE or Wi-Fi. The USB buttons start flashing the band or dongle immediately. Read the [firmware guide](../../docs/sop/firmware_EN.md) first.

![USB and OTA controls with a simulated target and example version](../../docs/assets/en/viewer-flash.png)

## Preview

Screenshots use synthetic signals. A normal session needs a connected band to display waveforms.

![Sixteen EMG channels](../../docs/assets/en/viewer.png)

![Nine IMU axes](../../docs/assets/en/viewer-imu.png)
