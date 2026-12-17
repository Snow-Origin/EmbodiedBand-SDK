# Configure a live connection

Complete the offline check for the selected component first. Confirm the band and host are available for capture. Run commands from the SDK root. In Python examples below, `python` means the interpreter that holds the SDK. Use a USB data cable for direct USB; ensure the band is powered on and in wired mode (fast yellow flash). Close other capture programs before opening the same serial port or UDP sockets.

## Direct USB: start here

- **Python:** Start with `python examples/python/02_stream.py` with no arguments to list ports without probing devices. Compare before and after plugging in the powered band. Then run the following examples, replacing `COM5` with the verified port (e.g. `/dev/ttyACM0` on Linux). `05_devices.py` actively queries the selected device; avoid probing unrelated serial ports.

  ```bash
  python examples/python/05_devices.py --port COM5
  python examples/python/03_record.py --port COM5 --seconds 10
  ```

  Check that both CSV streams have data and inspect `quality.json` for completeness, gaps and timing. If a port is missing or busy, check the cable, power, mode, OS permissions, and other clients before changing settings. Do not run as admin or weaken device permissions just to get past an access error.
- **Viewer:** Open **Single → USB wired → Scan → Connect**. Verify that both EMG and IMU counters rise, then record for 10 seconds. Use **Settings → Open folder** to check the matching EMG and IMU CSV files. See [first USB recording](../../../../docs/quick-start_EN.md) ([中文](../../../../docs/quick-start.md)).
- **C:** Use the Linux `wrist_capture usb` example. Verify the actual port and expected hand, and write to a fresh output file; the C core can also parse data supplied by an application's own transport. See [C capture and integration](../../../../sdk/c/README.md) ([中文](../../../../sdk/c/README.md#简体中文)).
- **ROS 2:** Source both setup scripts and export `PYTHONPATH` as in [the setup reference](setup.md), then run `ros2 run embodiedband_ros bridge --ros-args -p port:=/dev/ttyACM0`, substituting the real port. Check `/xj002/single/status` and the EMG/IMU topics. Use `best_effort` for data topics; status is reliable. Do not pass replay and live parameters together.

## Choose a different transport only when requested

| Python/ROS 2 transport | Device selector | Host or device requirement |
| --- | --- | --- |
| `usb` | Band serial port | USB data cable and exclusive port access |
| `ble` | Discovered band BLE address | Direct Bluetooth; install `./sdk/python[ble]` with pip using the SDK/node interpreter. Linux requires BlueZ. |
| `wifi` | Discovered band Wi-Fi STA address | Provisioned band on the same LAN as the receiver; standard live UDP, not batch upload. |
| `ble_dongle` | Receiver serial port and paired band BLE address | Compatible paired BLE receiver. |
| `esp_now` | Receiver serial port and band STA address | Compatible ESP-NOW receiver and firmware. Viewer calls it Wi-Fi private. |

Use the actual discovered `device_id`, not an example MAC or an assumed label. For a non-USB choice, follow the flags in the [Python transport examples](../../../../examples/python/README.md#wireless-examples) or [ROS 2 guide](../../../../ros2/README.md#wireless-startup). When Wi-Fi fails, check that the LAN permits peer traffic and that the receiver can use UDP 3399, 3333, 3334, 3340, and control replies from port 3335. Only one application should bind the receiver sockets. Do not disable the firewall; propose narrowly scoped changes only if needed and authorized. If the band needs provisioning, pair or mode changes, follow the [connection SOP](../../../../docs/sop/connection_EN.md) ([中文](../../../../docs/sop/connection.md)) with the user's approval; keep credentials local.

## Two bands

Only USB + USB or ordinary Wi-Fi UDP + Wi-Fi UDP is supported in dual mode. No mixed transport, direct BLE pair, or Dongle pair. Use distinct ports or STA addresses; for Wi-Fi each band also needs a distinct IP. Python and ROS 2 need one verified left and one verified right. Selection order is not a side assignment. Viewer A/B are selection slots, not left/right identities.

- **Python USB:** `python examples/python/06_dual.py --port COM5 --port COM8 --seconds 30` using the two verified ports.
- **Python Wi-Fi:** `python examples/python/06_dual.py --transport wifi --address 020000000001 --address 020000000002 --seconds 30` after replacing both example addresses with the intended STA addresses.
- **Viewer:** Open **Dual**, pick **USB wired** or **Wi-Fi UDP**, scan, select two distinct devices, and verify both streams before recording.
- **ROS 2:** Use `dual.launch.py` with `left_port`/`right_port` for USB or `transport:=wifi` with `left_address`/`right_address` for standard Wi-Fi. Verify both sides' status and data topics. Follow the [ROS 2 guide](../../../../ros2/README.md) for exact commands.

Inspect both sides' counts and files, and Python's `session.json` for `complete`, `synchronized` and `overlap_us`. Where available, use valid `host_time_us` for cross-device alignment, not row number or raw device ticks. Aligned overlap is not proof of hardware synchronization or accuracy. See [dual recording](../../../../docs/sop/dual-recording_EN.md) ([中文](../../../../docs/sop/dual-recording.md)).

## Stop and report a blocker when needed

Never flash as a substitute for troubleshooting: the SDK does not ship firmware. If a firmware update is explicitly requested, use the [firmware SOP](../../../../docs/sop/firmware_EN.md) ([中文](../../../../docs/sop/firmware.md)) and obtain the authorized package and target confirmation from support. If you're missing a physical band, serial access, receiver, supported firmware, or the correct mode, stop the live check and report the exact prerequisite. See [troubleshooting](../../../../docs/sop/troubleshooting_EN.md) ([中文](../../../../docs/sop/troubleshooting.md)).
