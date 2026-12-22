# Band OTA updates and USB flashing

**English** · [简体中文](firmware.md)

[Home](../../README.md) · [Install the Viewer](../../tools/viewer/README.md) · [Compatibility](../compatibility_EN.md) · [Request firmware](https://github.com/Snow-Origin/EmbodiedBand-SDK/issues/new?title=XJ002+firmware+request&body=Device+%28band+or+dongle%29%3A%0AHardware+revision%3A%0ACurrent+firmware%3A%0ARequested+version+or+use+case%3A%0ADo+not+post+addresses%2C+serial+numbers%2C+logs+or+contact+details.)

Routine capture requires no update. Obtain an XJ002 V1.68 format 2 `.sofw` file for your device from product support. Confirm the source and intended version. A successful file check alone does not establish the origin. Firmware is distributed separately.

## Band OTA update

Use Windows and Python 3.12 and follow the [Viewer setup](../../tools/viewer/README.md). Check that the band supports OTA and post-boot verification on the selected link. Save data before restarting to avoid losing buffered samples.

1. Stop recording and disconnect both capture modes. Under **Firmware**, select or drop a trusted `.sofw` file. Use the OTA section below the two USB cards. OTA transfers the band app only (up to 2 MiB), leaving partitions and the bootloader unchanged. Use USB for dongles.
2. Choose **Direct BLE** or **Wi-Fi** and click **Scan bands**. BLE needs an MTU of at least 247. Use the same trusted LAN for Wi-Fi. Resolve address conflicts before scanning again. Neither receiver mode supports OTA.
3. Select the band. Check its address, model, version, build and U8 scope. Tick the confirmation box and choose **Update**. Reconfirm after changing targets or packages. Cancellation is available before commit. At 99%, maintain power and connectivity.
4. After reboot, the Viewer checks the same band, build, app fingerprint and boot self-test. Packages with U8 settings compare them first. Matching settings are left unchanged. For a write, connect USB power when prompted and keep the wireless link. Hardware sync may require another reboot and relock.
5. Wait for 100% and **Update verified**. If confirmation is missing or verification fails, preserve the log and check the running build and U8 status over USB before contacting support. Avoid repeat writes.

## USB flash preparation

![Disconnect the session, load the package and choose the correct target](../assets/en/flash-target.svg)

1. Install or update dependencies with `py -3.12 tools/viewer/EMGIMUViewer.py --install-deps`. Open `tools/viewer/EMGIMUViewer.cmd` and select **English** in the top bar.
2. Stop recording and click **Disconnect** in **Single** or **Disconnect both** in **Dual**. Close other serial applications. Keep the device connected directly over USB. Prefer one target at a time.
3. Click **Firmware**. Use **Select package** or drop the `.sofw` file onto the page. Check the target versions for the band and dongle.

![Firmware page before connecting a device, with package selection, USB flashing and band OTA controls](../assets/en/viewer-flash.png)

## Write and check

1. Wait for detection. If the list is empty, check cable and power, then click **Refresh USB (all)**. Detection may reset devices.
2. Verify the type, port, MAC address and version. **Flash Band** and **Flash Dongle** start the corresponding task immediately. Only use the intended target.
3. Watch **Progress and log**. Keep power and USB connected during writing, restart and readback. If the package includes band U8 configuration, wait for that check too.
4. After success, return to **Single**. Rescan and connect using **USB wired** for a band or the appropriate [receiver mode](connection_EN.md) for a dongle.

| Symptom | Action |
| --- | --- |
| Disabled button | Disconnect the capture session. Check package validation, device selection and any running task. |
| Package or port changed | Reselect the original file, refresh USB and verify the device again. |
| Role, capacity or partition mismatch | Stop and check hardware and package compatibility. Do not force an erase. |
| Interrupted write, failed readback or U8 check | Preserve the results. Use **Open logs** and contact support with the version and error. Remove identifiers and local paths before sharing. |

Device logs and some diagnostic messages retain their original language.
