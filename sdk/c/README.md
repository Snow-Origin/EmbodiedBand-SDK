# XJ002 V1.68 C SDK

**English** · [简体中文](README_ZH.md)　｜　Version 0.4.17

[SDK index](../README.md) · [Documentation](../../docs/README.md) · [C API](include/wrist_sdk.h) · [Sample files](../../samples/README.md)

Local adaptation of wrist-c-sdk 0.4.4. The C99 receiver exposes a C++ compatible API. Use direct USB. The example does not flash, provision a device or switch radio modes.

Recompile for the extended `wrist_context` in 0.4.17. After checking the Wi-Fi peer, feed 43/44 reports and IMU replay envelopes to `wrist_receive`. `sync_source` identifies the latest mapping. Check the callback validity flag for each sample. C retains only the latest mapping, so older samples can lack time. Use `wrist_wifi_nack` and `wrist_wifi_imu_group` for UDP 3335. The application owns retry and reordering.

## 1 · Build and replay

Run from the directory containing this file and CMakeLists.txt. Use `../../samples/session-01.hex` from the SDK bundle.

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
ctest --test-dir build -C Release --output-on-failure
./build/wrist_replay ../../samples/session-01.hex
```

Expect `EMG 16 / IMU 10 samples`. Replay prints first-channel counts and nominal values for each sample, plus the IMU quaternion. On Windows multi-configuration builds use `build/Release/wrist_replay.exe`. The Linux pseudo-terminal test uses the Python 3 standard library.

## 2 · Verify the side and capture over USB

![L on the left band and R on the right band](../../docs/assets/en/wrist-side-markers.jpg)

| Case | ID | Marker bits | Code |
| --- | --- | --- | --- |
| L | 3 | 00000 11100 | 0x1C |
| R | 4 | 00100 01001 | 0x89 |

The same USB capture command runs on Windows, macOS and Linux. Substitute your actual port and check permissions. Close the Viewer first. The Windows C example supports USB only. Use Python for Wi-Fi on Windows. macOS and Linux also include a UDP reference. Physical validation is pending on all platforms.

```shell
# Windows / MSVC
build/Release/wrist_capture.exe usb COM5 10 left
# Windows / MinGW GCC
cmake -S . -B build/gcc -G Ninja -DCMAKE_C_COMPILER=gcc -DCMAKE_BUILD_TYPE=Release
cmake --build build/gcc
ctest --test-dir build/gcc --output-on-failure
build/gcc/wrist_capture.exe usb COM5 10 left
# macOS
./build/wrist_capture usb /dev/cu.usbmodem101 10 left
```

On Linux, check serial permissions and close the Viewer. Replace the example paths. The optional last argument verifies the expected hand. Run one process per band on separate ports and write to new files.

```bash
set -C
./build/wrist_capture usb /dev/ttyACM0 10 left > left.csv
./build/wrist_capture usb /dev/ttyACM1 10 right > right.csv
```

One open port handles discovery, status and hand verification. Numeric XJ002 serials retain leading zeros. Valid 11-digit and legacy 10-digit formats are supported. After about 650 ms without a matching code reply, the client requests a legacy ID. Invalid codes, mismatched addresses, unassigned hands or missing serials abort capture. The duration starts after stream 7 claim. Renew every 4 s. A 3 s stall on either stream ends the session. Restart into a new file after disconnection.

Standard output is mixed CSV without a header. Only the last four SN digits are visible. Never use this suffix as a unique key. Diagnostics go to stderr. Times use microseconds. Use host time only when `valid=1`.

```text
emg,SN,side,seq,device_us,valid,host_us,ch1,...,ch16,status_hex
imu,SN,side,packet_seq,index,device_us,valid,host_us,ax,ay,az,gx,gy,gz,mx,my,mz,qw,qx,qy,qz,mag_device_us,time_flags
```

## 3 · Integration

Use [wrist_sdk.h](include/wrist_sdk.h). Link `wrist_sdk` via `add_subdirectory`, or install with `cmake --install build --prefix <prefix>` and set `CMAKE_PREFIX_PATH` for the consuming project.

```cmake
find_package(WristSDK CONFIG REQUIRED)
target_link_libraries(my_app PRIVATE EmbodiedBand::wrist_sdk)
```

- Use one `wrist_context` per band. Copy needed samples before callback return and avoid reentry. Feed arbitrary USB chunks to `wrist_usb_feed`, BLE notifications to `wrist_ble_feed` and complete UDP payloads to `wrist_receive`. Applications own wireless connection and subscription.
- `wrist_electrode(0)` maps CH1 to candidate S16. `wrist_emg_uv` assumes 2.4 V and gain 12. `wrist_imu_si` returns device XYZ in m/s², rad/s and T. `q15` preserves w, x, y, z integers. Time flag bit 5 marks a pose update.
- Use `-DBUILD_SHARED_LIBS=ON` for a shared library. For a core-only cross build, set `-DWRIST_BUILD_EXAMPLES=OFF -DBUILD_TESTING=OFF` and specify the target toolchain.

## Migration from 0.4.4

Use `wrist_parse_radio_hand` for V1.68 Wi-Fi, BLE and gateway replies to distinguish IDs (3/4) from full codes (0x001C/0x0089). Query with `wrist_hand_code_request`, falling back to `wrist_hand_request` for older radio devices. Read BLE characteristics directly. The legacy `wrist_hand_reply` retains the 0.4.4 pattern-code convention. See [requests and replies](../../docs/protocol/controls.md).

The original C callbacks and library name remain. Linux USB capture runs without a Python serial wrapper. The legacy `usb PORT MAC SECONDS SIDE SN` arguments are still verified. The old UDP example takes user-supplied side metadata without device confirmation. New features include ten-slot short IMU packets, stream 7 claim and release, identity checks and nominal conversions.

Validation covers offline decoding, simulated serial sessions and builds. Physical devices, wireless links, timing accuracy and electrode placement remain unverified.

This C SDK and its examples use the [MIT License](LICENSE). CMake installs the license under `share/licenses/wrist_sdk/`.
