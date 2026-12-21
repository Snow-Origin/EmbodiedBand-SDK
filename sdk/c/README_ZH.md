# XJ002 V1.68 · C SDK 0.4.17

[English](README.md) · **简体中文**

[SDK 总览](../README_ZH.md) · [全部文档](../../docs/README_ZH.md) · [C 接口头文件](include/wrist_sdk.h) · [测试样本](../../samples/README_ZH.md)

基于 wrist-c-sdk 0.4.4 的本地适配版。C99 接收库可以从 C++ 调用。默认使用腕带 USB 直连。示例不烧录、不写入身份、不切换无线模式。

0.4.17 扩展了 `wrist_context`，请重新编译。核对普通 Wi-Fi 来源后用 `wrist_receive` 处理 43 / 44 映射及 IMU 合包。`sync_source` 是最近的映射类型，逐点以回调的有效标志为准。C 只使用最新映射，旧补包可能无时间。应用可通过 `wrist_wifi_nack` 和 `wrist_wifi_imu_group` 构造 UDP 3335 请求，自行管理重试和重排。

## 1 · 编译与回放

在包含本文件和 CMakeLists.txt 的目录运行。使用统一交付包中的 `../../samples/session-01.hex`。

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
ctest --test-dir build -C Release --output-on-failure
./build/wrist_replay ../../samples/session-01.hex
```

预期看到 `EMG 16 / IMU 10 samples`。回放示例每点打印首通道码值和标称换算值，IMU 另打印四元数。Windows 多配置构建使用 `build/Release/wrist_replay.exe`。Linux 的虚拟串口测试使用 Python 3 标准库。

## 2 · 确认手别与 USB 采集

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

## 3 · 接入工程

调用 [wrist_sdk.h](include/wrist_sdk.h) 中的接口。可从源代码 `add_subdirectory` 后链接 `wrist_sdk`，或通过 `cmake --install build --prefix <prefix>` 安装后，在接入工程配置 `CMAKE_PREFIX_PATH` 并使用下列命令。

```cmake
find_package(WristSDK CONFIG REQUIRED)
target_link_libraries(my_app PRIVATE EmbodiedBand::wrist_sdk)
```

- 每只腕带独立维护 `wrist_context`。在回调中复制所需样本，不要重入同一上下文。`wrist_usb_feed` 支持任意拆包。BLE 通过 `wrist_ble_feed` 输入通知，UDP 通过 `wrist_receive` 输入完整报文。无线连接和订阅由应用负责。
- `wrist_electrode(0)` 给出 CH1 的候选 S16。`wrist_emg_uv` 使用 2.4 V、12 倍增益。`wrist_imu_si` 保持设备 XYZ 顺序并换算为 m/s²、rad/s 和 T。`q15` 保留 w、x、y、z 四个整数，时间标志 bit5 表示本轮姿态有更新。
- 动态库使用 `-DBUILD_SHARED_LIBS=ON`。只交叉编译核心库可加 `-DWRIST_BUILD_EXAMPLES=OFF -DBUILD_TESTING=OFF`，另指定目标工具链。

## 从 0.4.4 迁移

V1.68 的 Wi-Fi、BLE 和网关回包使用 `wrist_parse_radio_hand` 区分兼容 ID（3/4）与完整码（0x001C/0x0089）。用 `wrist_hand_code_request` 查询完整码，旧无线设备可回退 `wrist_hand_request`。BLE 直接读特征。保留的 `wrist_hand_reply` 按 0.4.4 的图案码约定解析。见[请求与响应](../../docs/protocol/controls.md#简体中文)。

保留原 C 回调和静态库名称。Linux 有线采集可直接调用 C 示例，不再依赖 Python 串口脚本。原 `usb PORT MAC SECONDS SIDE SN` 参数仍会进行身份核对。旧 UDP 示例参数提供的手别未经设备确认。新版增加短 IMU 帧十槽布局、流 7 认领与释放、身份和标称换算接口。

验证范围为离线解码、模拟串口和构建。实际设备、无线链路、同步精度及电极位置待验证。

本版 C SDK 和示例采用 [MIT 许可证](LICENSE)。CMake 安装时会将许可证复制到 `share/licenses/wrist_sdk/`。
