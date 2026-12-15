# Record left and right bands together

[简体中文](dual-recording.md) · **English**

[SDK](../../sdk/python/README_EN.md) · [Fit](wearing_EN.md) · [Data files](../data-files_EN.md)

![Each band has its own port, identity check, stream and files. Both use a common host clock.](../assets/en/dual-recording.svg)

## Connect two bands

Plug both V1.68 bands directly into the same computer. Put each in wired mode and close the Viewer. Use the Python SDK for two bands. The Viewer captures one band at a time.

```powershell
python -m pip install ./sdk/python
python examples/python/05_devices.py
python examples/python/06_dual.py --seconds 30
```

Discovery actively queries candidate serial ports with USB ID `303A:1001`. If other hardware shares that ID, specify known ports with `python examples/python/06_dual.py --port COM5 --port COM8 --seconds 30`. Order does not determine hand assignment.

- Discovery must find exactly one `left` and one `right` band. Duplicate, conflicting, invalid or unassigned identities prevent startup. Check the physical labels and contact support. The example never writes identities.
- Reopening verifies the address and side again. If ports change, rescan and start a new session.
- Each band has an independent reader. If one drops out, the other continues to the requested duration. Ctrl+C ends early and retains written data.

## Check timing and completeness

The default folder is `recordings/pair-*/`. Each side has its own `left/` or `right/` directory with `emg.csv` and `imu.csv` for streams received. Redact identifiers in `session.json` before sharing.

| Field | Interpretation |
| --- | --- |
| `complete` | Checks interruptions, absent streams, rejected frames, sequence and time errors. Check electrode contact and timing separately. |
| `aligned_samples` / `samples` | Coverage per stream. Raw rows are retained while alignment is unavailable. |
| `host_time_us` | Estimated host time per sample in microseconds. Exclude empty values from cross-device matching. |
| `sync_rtt_us` | Round-trip delay of the last valid exchange. This does not measure synchronization error. |
| `synchronized` / `overlap_us` | Whether all four aligned time ranges overlap and by how much. The range can contain gaps. |

Exclude invalid periods, then associate samples by `host_time_us` with a tolerance appropriate to your application. Do not align by row number or raw clock values from different bands. The mapping expires after three seconds without a fresh result. Very short recordings may end before the first exchange. Verify drift and error using a shared event on real devices.
