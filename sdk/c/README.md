# XJ002 V1.68 C SDK

**English** · [简体中文](#简体中文)　｜　Version 0.4.16

[SDK index](../README.md) · [Documentation](../../docs/README.md) · [C API](include/wrist_sdk.h) · [Sample files](../../samples/README.md)

Local adaptation of wrist-c-sdk 0.4.4. The C99 receiver exposes a C++ compatible API. Use direct USB. The example does not flash, provision a device or switch radio modes.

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

Validation covers offline decoding, simulated serial sessions and builds. Physical devices, wireless links, timing accuracy and electrode placement remain unverified. Original usage, modification and redistribution terms remain subject to the parties’ agreement.

---

## 简体中文

[English](#xj002-v168-c-sdk) · **XJ002 V1.68 · C SDK 0.4.16**

[SDK 总览](../README.md#简体中文) · [全部文档](../../docs/README.md#简体中文) · [C 接口头文件](include/wrist_sdk.h) · [测试样本](../../samples/README.md#简体中文)

基于 wrist-c-sdk 0.4.4 的本地适配版。C99 接收库可以从 C++ 调用。默认使用腕带 USB 直连。示例不烧录、不写入身份、不切换无线模式。

### 1 · 编译与回放

在包含本文件和 CMakeLists.txt 的目录运行。使用统一交付包中的 `../../samples/session-01.hex`。

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
ctest --test-dir build -C Release --output-on-failure
./build/wrist_replay ../../samples/session-01.hex
```

预期看到 `EMG 16 / IMU 10 samples`。回放示例每点打印首通道码值和标称换算值，IMU 另打印四元数。Windows 多配置构建使用 `build/Release/wrist_replay.exe`。Linux 的虚拟串口测试使用 Python 3 标准库。

### 2 · 确认手别与 USB 采集

![外壳 L 为左手，R 为右手](../../docs/assets/en/wrist-side-markers.jpg)

| 外壳 | ID | 标记位串 | 完整码 |
| --- | --- | --- | --- |
| L | 3 | 00000 11100 | 0x1C |
| R | 4 | 00100 01001 | 0x89 |

在 Windows、macOS、Linux 上使用相同的 USB 采集命令。将端口换成实际名称。Windows 的 C 示例只支持 USB，Wi-Fi 请使用 Python。macOS 和 Linux 另提供 UDP 参考实现。命令运行前先关闭 Viewer，确认串口权限。三平台均需在目标腕带上验证。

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

Linux 下检查端口权限，关闭占用串口的 Viewer。把下面的设备路径换成实际路径。最后一个参数仅作手别核对，省略时自动识别。两只腕带分别启动进程，使用不同端口和新文件。

```bash
set -C
./build/wrist_capture usb /dev/ttyACM0 10 left > left.csv
./build/wrist_capture usb /dev/ttyACM1 10 right > right.csv
```

同一连接完成探测、状态和手别校验。SN 保留前导零，接受有效的 11 位和历史 10 位 XJ002 数字格式。完整码请求约 650 ms 无匹配响应时尝试旧 ID，错误码、地址冲突、未分配或 SN 缺失时停止。流 7 认领后开始计时，每 4 秒续租，任一路 3 秒没有样本时返回错误。断线后重新启动并换文件。

标准输出为无表头的混合 CSV。`SN` 默认只保留后四位，不能作为唯一标识。统计信息输出到标准错误。时间单位均为微秒，只有 `valid=1` 时才可使用主机时间。

```text
emg,SN,side,seq,device_us,valid,host_us,ch1,...,ch16,status_hex
imu,SN,side,packet_seq,index,device_us,valid,host_us,ax,ay,az,gx,gy,gz,mx,my,mz,qw,qx,qy,qz,mag_device_us,time_flags
```

### 3 · 接入工程

调用 [wrist_sdk.h](include/wrist_sdk.h) 中的接口。可从源代码 `add_subdirectory` 后链接 `wrist_sdk`，或通过 `cmake --install build --prefix <prefix>` 安装后，在接入工程配置 `CMAKE_PREFIX_PATH` 并使用下列命令。

```cmake
find_package(WristSDK CONFIG REQUIRED)
target_link_libraries(my_app PRIVATE EmbodiedBand::wrist_sdk)
```

- 每只腕带独立维护 `wrist_context`。在回调中复制所需样本，不要重入同一上下文。`wrist_usb_feed` 支持任意拆包。BLE 通过 `wrist_ble_feed` 输入通知，UDP 通过 `wrist_receive` 输入完整报文。无线连接和订阅由应用负责。
- `wrist_electrode(0)` 给出 CH1 的候选 S16。`wrist_emg_uv` 使用 2.4 V、12 倍增益。`wrist_imu_si` 保持设备 XYZ 顺序并换算为 m/s²、rad/s 和 T。`q15` 保留 w、x、y、z 四个整数，时间标志 bit5 表示本轮姿态有更新。
- 动态库使用 `-DBUILD_SHARED_LIBS=ON`。只交叉编译核心库可加 `-DWRIST_BUILD_EXAMPLES=OFF -DBUILD_TESTING=OFF`，另指定目标工具链。

### 从 0.4.4 迁移

V1.68 的 Wi-Fi、BLE 和网关回包使用 `wrist_parse_radio_hand` 区分兼容 ID（3/4）与完整码（0x001C/0x0089）。用 `wrist_hand_code_request` 查询完整码，旧无线设备可回退 `wrist_hand_request`。BLE 直接读特征。保留的 `wrist_hand_reply` 按 0.4.4 的图案码约定解析。见[请求与响应](../../docs/protocol/controls.md#简体中文)。

保留原 C 回调和静态库名称。Linux 有线采集可直接调用 C 示例，不再依赖 Python 串口脚本。原 `usb PORT MAC SECONDS SIDE SN` 参数仍会进行身份核对。旧 UDP 示例参数提供的手别未经设备确认。新版增加短 IMU 帧十槽布局、流 7 认领与释放、身份和标称换算接口。

验证范围为离线解码、模拟串口和构建。实际设备、无线链路、同步精度及电极位置待验证。原包使用、修改与转发范围遵循双方约定。
