# Record left and right bands together

[简体中文](dual-recording.md) · **English**

[SDK](../../sdk/python/README_EN.md) · [Fit](wearing_EN.md) · [Data files](../data-files_EN.md)

![Each band has an independent identity, stream and files. Both use a common host clock.](../assets/en/dual-recording.svg)

Dual mode accepts **two direct USB connections** (default) or **two ordinary Wi-Fi UDP connections**. BLE, either Dongle and mixed pairs are excluded. All five transports remain available for a single band. Install the Python SDK and close the Viewer before recording.

## Ordinary Wi-Fi · Two bands on one computer

1. Provision both bands for ordinary Wi-Fi on the computer's LAN. They need distinct STA and IPv4 addresses. Enable peer communication and discovery broadcasts.
2. Scan with the first command. Use the second if exactly two intended bands are visible. Otherwise use the third with the two real `device_id` values. Choose one recording command.
3. The devices report their identities and hands at startup. Argument order does not assign a side. Missing or duplicate hands, duplicate addresses, ambiguous IPs and failed identity checks stop startup. Resolve the conflict before starting a new session.

```bash
python examples/python/05_devices.py --transport wifi --full-id
python examples/python/06_dual.py --transport wifi --seconds 30
python examples/python/06_dual.py --transport wifi --address 020000000001 --address 020000000002 --seconds 30
```

One process shares UDP 3399, 3333, 3334, 3340 and the control reply socket, routing traffic by source. Run a single capture process. Lease renewal, retransmission, clock mapping and gap counts are independent. A stalled side leaves the other running. Check `error` and `complete` in the report. Address conflicts stop reception to prevent misrouting.

[ROS 2 dual launch](../../ros2/README_EN.md) uses the same ports and requires explicit addresses for the left and right bands.

## Direct USB · Default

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
