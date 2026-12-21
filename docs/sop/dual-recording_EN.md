# Record left and right bands together

**English** · [简体中文](dual-recording.md)

[SDK](../../sdk/python/README.md) · [Fit](wearing_EN.md) · [Data files](../data-files_EN.md)

![Each band has an independent identity, stream and files. Both use a common host clock.](../assets/en/dual-recording.svg)

Dual mode accepts **two direct USB connections** (default) or **two ordinary Wi-Fi UDP connections**. BLE, either Dongle and mixed pairs are excluded. All five transports remain available for a single band. Run only one capture application at a time. Viewer, Python and ROS 2 share serial or UDP ports.

## Dual recording in the Viewer

1. [Launch the Viewer](../../tools/viewer/README.md), disconnect any session and select **Dual**. Connect both bands directly by USB or provision each for standard Wi-Fi on the same LAN as the computer.
2. Choose **USB wired** or **Wi-Fi UDP**, then **Scan**. Check the addresses in A and B, select two different bands and click **Connect both**. Switch any band using batch upload to live mode.
3. Recording requires EMG and IMU from both devices and distinct verified factory MAC addresses. Left (ID 3) and right (ID 4) follow device reports. A and B identify the selection slots only.
4. Choose one or both bands in the **Record** dropdown above the plots. Click **Record** in the top bar. Changing **EMG view** or freezing the display leaves the recording scope unchanged. Stop, check the files and click **Disconnect both**.

![Dual mode with A and B device selectors above the two wrist panels and the recording selector on the right](../assets/en/viewer-dual.png)

Open `hands_<timestamp>/` under the recording folder in **Settings**. Each selected band has an EMG CSV, `.ads.csv`, `.device.json` and `.quality.json` with a shared prefix. Receiving IMU data also creates `.imu.csv`. Redact identifiers in device files and reports before sharing.

After both [quality reports](../data-files_EN.md#viewer-live-recordings) close, inspect `overlap` in `pair.quality.json`. Each interval lists a shared clock source and its start and end host times in microseconds. An empty list means the reports could not establish a valid overlap.

| Reported sides | EMG filenames |
| --- | --- |
| One left and one right | `emg_left.csv` and `emg_right.csv` |
| Same, unset or unknown sides with distinct verified devices | `emg_device_a.csv` and `emg_device_b.csv` |

When recording both bands, a disconnect, identity change or disk failure on either side stops the session and retains written files. Resolve the issue and start a new session. Both clocks run independently. A shared folder does not imply hardware synchronization. Avoid matching by row number.

## Python SDK recording

Run `python -m pip install ./sdk/python` and close the Viewer. The examples below require one confirmed left and one confirmed right band.

### Ordinary Wi-Fi · Two bands on one computer

1. Provision both bands for ordinary Wi-Fi on the computer's LAN. They need distinct STA and IPv4 addresses. Enable peer communication and discovery broadcasts.
2. Scan with the first command. Use the second if exactly two intended bands are visible. Otherwise use the third with the two real `device_id` values. Choose one recording command.
3. The devices report their identities and hands at startup. Argument order does not assign a side. Missing or duplicate hands, duplicate addresses, ambiguous IPs and failed identity checks stop startup. Resolve the conflict before starting a new session.

```bash
python examples/python/05_devices.py --transport wifi --full-id
python examples/python/06_dual.py --transport wifi --seconds 30
python examples/python/06_dual.py --transport wifi --address 020000000001 --address 020000000002 --seconds 30
```

One process shares UDP 3399, 3333, 3334, 3340 and the control reply socket, routing traffic by source. Run a single capture process. Lease renewal, retransmission, clock mapping and gap counts are independent. A stalled side leaves the other running. Check `error` and `complete` in the report. Address conflicts stop reception to prevent misrouting.

[ROS 2 dual launch](../../ros2/README.md) uses the same ports and requires explicit addresses for the left and right bands.

### Direct USB · Default

Plug both V1.68 bands directly into the same computer. Put each in wired mode and close the Viewer.

```powershell
python examples/python/05_devices.py
python examples/python/06_dual.py --seconds 30
```

Discovery actively queries candidate serial ports with USB ID `303A:1001`. If other hardware shares that ID, specify known ports with `python examples/python/06_dual.py --port COM5 --port COM8 --seconds 30`. Order does not determine hand assignment.

- Discovery must find exactly one `left` and one `right` band. Duplicate, conflicting, invalid or unassigned identities prevent startup. Check the physical labels and contact support. The example never writes identities.
- Reopening verifies the address and side again. If ports change, rescan and start a new session.
- Each band has an independent reader. If one drops out, the other continues to the requested duration. Ctrl+C ends early and retains written data.

### Check timing and completeness

The default folder is `recordings/pair-*/`. Each side has its own `left/` or `right/` directory with `emg.csv` and `imu.csv` for streams received. Redact identifiers in `session.json` before sharing.

| Field | Interpretation |
| --- | --- |
| `complete` | Checks interruptions, absent streams, rejected frames, sequence and time errors. Check electrode contact and timing separately. |
| `aligned_samples` / `samples` | Coverage per stream. Raw rows are retained while alignment is unavailable. |
| `host_time_us` | Estimated host time per sample in microseconds. Exclude empty values from cross-device matching. |
| `sync_source` | For a shared master distinguish `ptp` from `ptp_holdover` predictions. Skip `invalid`. Split mixed `legacy` and PTP sessions before alignment. Their report leaves synchronized false. |
| `sync_rtt_us` | Maximum mapping RTT in the block. This does not measure synchronization error. |
| `synchronized` / `overlap_us` | Whether all four aligned time ranges overlap and by how much. The range can contain gaps. |

Exclude invalid periods, then associate samples by `host_time_us` with a tolerance appropriate to your application. Do not align by row number or raw clock values from different bands. The mapping expires after three seconds without a fresh result. Very short recordings may end before the first exchange. Verify drift and error using a shared event on real devices.
