# Record and export

[简体中文](recording.md) · **English**

[File fields](../data-files_EN.md) · [Viewer](../../tools/viewer/README_EN.md)

![Start, wait ten seconds, stop and open the recording folder](../assets/en/recording.svg)

For two bands, follow the [Dual recording guide](dual-recording_EN.md). The steps below use **Single**.

1. In **Settings**, check **Recording folder**. The default is `EMGIMU/recordings` under Documents. Changes apply to the next recording.
2. Under **Stream status**, verify that EMG and IMU counts both rise. Check gaps and decode errors.
3. Click **Record**. Wait for the timer before moving. For a first test, record about ten seconds. Click **Stop recording** and wait for writes to finish.
4. Open the recording folder from **Settings**. Check that `emg_*.csv` and `emg_*.imu.csv` share a prefix, contain data and cover roughly the recording period. The two row counts can differ. Click **Disconnect**.

The matching `.device.json` contains device and hand identifiers. Redact it before sharing. Keep interrupted or single-stream captures marked incomplete. Start a new recording after reconnecting.

The [SDK recording example](../../examples/python/README_EN.md) uses different filenames and units.
