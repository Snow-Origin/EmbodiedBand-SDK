# Troubleshooting

**English** · [简体中文](troubleshooting.md)

[Home](../../README.md) · [LED reference](buttons-leds_EN.md)

![Check power, serial port, USB connection, fit and recording in order](../assets/en/troubleshooting.svg)

| Symptom | Check | Recovery sign |
| --- | --- | --- |
| Green flashes only after plugging in | Hold the button for about one second and release to leave charging standby. | Waiting for connection |
| No COM port | Use a data cable and connect directly. Replug and refresh. | The port appears on insertion. |
| Port busy | Close other Viewers, terminals and scripts. | One application opens the port. |
| Connection timeout | Check for fast yellow flashes. Choose the band port, not a receiver. Reselect after mode changes. | Both counts rise. |
| Traces stop while the timer runs | Click **Resume** if the display is frozen. | The latest data appears while recording continues. |
| Steady green but no files | Click **Record**, then check the folder under **Settings**. | A dual-stream recording produces EMG and IMU files and a [quality report](../data-files_EN.md#viewer-live-recordings). |
| Only EMG looks wrong | Check contact, direction, channel status and strap movement. | Grip and release change the signal. |
| Interrupted data or sequence gaps | Save the files. Check cable, port and processing speed. Reconnect. | Both streams update in a new recording. |
| Cannot shut down | Stop recording, disconnect, unplug and hold for about three seconds. | Release when the LED goes out. |

## Report a problem

![Record the environment and reproduction steps, then remove private data](../assets/en/feedback.svg)

Include model, firmware, SDK version, OS, link type, steps, LEDs, offline replay result and redacted screenshots. Keep device identifiers, Wi-Fi credentials and personal recordings out of public issues.
