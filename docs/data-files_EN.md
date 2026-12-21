# CSV files and quality reports

**English** · [简体中文](data-files.md)

[EMG sample](../samples/emg.csv) · [IMU sample](../samples/imu.csv) · [Time and units](protocol/data-model.md) · [Electrode map and units](protocol/electrodes.md)

![Viewer files use a shared prefix. SDK files use a shared directory.](assets/en/data-files.svg)

## Viewer live recordings

| File | Contents |
| --- | --- |
| `emg_*.csv` | Sequence, device time, EMG channels and sync fields. Normal capture uses µV. |
| `emg_*.imu.csv` | Created when IMU data arrives. Raw axes, Q15 quaternions and time fields. |
| `emg_*.device.json` | Initial link, address and hand. Redact identifiers before sharing. |
| `emg_*.ads.csv` | Raw status words from both chips and a channel validity mask per sample. An empty mask means validity is unknown. |
| `emg_*.quality.json` | Per-band row counts, gaps, recovery and synchronization. Redact device identifiers before sharing. |
| `pair.quality.json` | Created after both reports close when recording both wrists. `overlap` lists valid intervals shared by both wrists with the same clock source. |

Match files by prefix. Confirm units from headers and capture mode. Display mean removal and peak envelopes do not change normal recordings. [Recording guide](sop/recording_EN.md)

In a Viewer quality report, check that `state` is `closed`, then inspect `error` and `integrity`. A report still marked `running` has yet to close successfully. An integrity value of `incomplete` indicates a detected problem. With `unknown`, completeness remains unverified. Compare `recovered` and `unrecovered` for EMG sample counts. IMU gaps count missing packets.

In [Dual mode](sop/dual-recording_EN.md), each session gets a `hands_<timestamp>/` folder with one prefix per recorded device. Check the device identity files before assigning sides.

## Python SDK recordings

`Recorder` creates one UTF-8, comma-separated file for each received stream. The first row names the fields. Each subsequent row represents one sample instant.

| File | Fields | Meaning |
| --- | --- | --- |
| Both | `seq` | EMG sample or IMU group sequence, 16-bit wrap |
| Both | `index` | Zero-based row within the decoded block |
| Both | `device_time_us` | Device microseconds with 32-bit wrap |
| Both | `gap_before` | 1 when the sequence is discontinuous before this row, otherwise 0 |
| emg.csv | `status_hex` | Two three-byte status words as 12 hex characters |
| emg.csv | `ch1`–`ch16` | Integer EMG codes |
| imu.csv | `mag_time_us`, `time_flags` | Magnetic time and timing validity |
| imu.csv | `qw qx qy qz heading_unc_deg mag_gain8` | Only with `pose=True`. Four raw Q15 components followed by two device auxiliary bytes |
| imu.csv | `ax ay az gx gy gz mx my mz` | XYZ acceleration, angular velocity and magnetic codes |

Import `status_hex` as text to keep leading zeros. A single stream produces only one file. For [synchronized recording](sop/dual-recording_EN.md), the appended columns are `host_time_us`, `sync_rtt_us` and `sync_source`. Sources are `legacy` (host), `ptp` (UTC), `ptp_holdover` (prediction) and `invalid`. Mapping requires a valid whole block. When a block spans mappings it reports the largest RTT and its source. Use synthetic data for public issue reports.

## Inspect quality

Example 03 writes `quality.json`. Example 06 reports each side in `session.json`. Check `complete` first.

| Field | Interpretation |
| --- | --- |
| `state`, `age_s` | `missing` before the first sample, `updating` while active, `stalled` after three seconds of silence. Age is in seconds. |
| `samples`, `sample_rate_hz` | Sample count and average received rate over device time. Null for invalid timing or fewer than two points. |
| `interruptions`, `gaps`, `time_errors` | Periods of at least three seconds without data, sequence discontinuities and repeated or backward timestamps. Normal wrap is accounted for. |
| `rejected` | Rejected frame candidates across the session |
| `emg.rms` | RMS after removing each channel mean, CH1–CH16 in raw codes |
| `emg.flat_channels`, `emg.rail_channels` | One-based channels with identical values across at least two samples or at least one signed 24-bit extreme, respectively |

Missing streams, stalls, sequence or timing anomalies and rejected frames fail completeness checks. The other stream can continue during a single-stream stall. If all selected streams time out, capture ends. Review flat and rail channels even if `complete` is true. [Check the fit](sop/wearing_EN.md) before drawing conclusions from a short or quiet recording.
