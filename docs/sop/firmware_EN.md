# Flash a band or dongle over USB

[简体中文](firmware.md) · **English**

[Home](../../README_EN.md) · [Install the Viewer](../../tools/viewer/README_EN.md) · [Compatibility](../compatibility_EN.md) · [Request firmware](https://github.com/Snow-Origin/EmbodiedBand-SDK/issues/new?title=XJ002+firmware+request&body=Device+%28band+or+dongle%29%3A%0AHardware+revision%3A%0ACurrent+firmware%3A%0ARequested+version+or+use+case%3A%0ADo+not+post+addresses%2C+serial+numbers%2C+logs+or+contact+details.)

Routine capture requires no update. Obtain an XJ002 V1.68 format 2 `.sofw` file for your device from product support. Confirm the source and intended version. A successful file check alone does not establish the origin. Firmware is distributed separately.

## Prepare

![Disconnect the session, load the package and choose the correct target](../assets/en/flash-target.svg)

1. Install or update dependencies with `py -3.12 tools/viewer/EMGIMUViewer.py --install-deps`. Start `tools/viewer/EMGIMUViewer_EN.cmd`.
2. Stop recording and click **Disconnect** in **Single** or **Disconnect both** in **Dual**. Close other serial applications. Keep the device connected directly over USB. Prefer one target at a time.
3. Click **Firmware**. Use **Select package** or drop the `.sofw` file onto the page. Check the target versions for the band and dongle.

![A verified package loaded with no device selected](../assets/en/viewer-flash.png)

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
