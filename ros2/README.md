# XJ002 · ROS 2 SDK

**English** · [简体中文](#简体中文)

[Home](../README.md) · [SDK index](../sdk/README.md) · [Documentation](../docs/README.md) · [Electrodes and units](../docs/protocol/electrodes.md) · [Timing](../docs/protocol/data-model.md)

![Five topics per live device or replay file](../docs/assets/en/ros2.svg)

## 1 · Build

Use Ubuntu 24.04 with ROS 2 Jazzy and colcon installed. Run Bash in the full source tree. The wheel contains only the Python SDK.

```bash
sudo apt-get install python3-serial ros-jazzy-sensor-msgs ros-jazzy-rosbag2
source /opt/ros/jazzy/setup.bash
export PYTHONPATH="$PWD/sdk/python/src:$PYTHONPATH"
colcon build --base-paths ros2
source install/setup.bash
ros2 interface show embodiedband_ros/msg/EmgBlock
```

In each new terminal, repeat both `source` commands and the `export` line from the repository root.

## 2 · Replay without hardware

Subscribe in terminal A before starting a one-shot replay in terminal B.

```bash
# A: pass the type so echo can subscribe before the publisher exists.
ros2 topic echo /xj002/single/emg embodiedband_ros/msg/EmgBlock --qos-reliability best_effort --once
# B
ros2 run embodiedband_ros bridge --ros-args -p replay:="$PWD/samples/session-01.hex"
```

After a 2 s discovery delay the replay emits 16 EMG and 10 IMU samples, then exits. Expect `first_seq=100`. The sample flags are 3, with no fresh magnetic event, so the standard magnetic topic stays silent. The first test below sets one fresh flag in a temporary fixture. The second checks one and two UDP peers and Python dual recording. The third records and plays both EMG streams. Run in isolation with UDP ports 3333–3335, 3340 and 3399 free.

```bash
python3 ros2/test_bridge.py -v
python3 ros2/test_wifi.py
python3 ros2/test_bag.py
```

## 3 · Direct USB

Close the Viewer, verify serial permissions and check each physical hand and port. Choose one command and replace the example paths.

```bash
ros2 run embodiedband_ros bridge --ros-args -p port:=/dev/ttyACM0
ros2 launch embodiedband_ros dual.launch.py left_port:=/dev/ttyACM0 right_port:=/dev/ttyACM1
```

Keep replay separate from live connection parameters. Default `side:=single` accepts unassigned bands. A live `left` or `right` node exits on an unknown or mismatched hand. Dual USB launch runs independent processes. One side can keep running after the other stops, so monitor both status topics. Replay side selects the topic path only.

### Wireless startup

The default is `transport:=usb`. Choose one command. Scan with the [Python SDK](../sdk/python/README.md) and substitute the band address and serial port. For direct BLE, install Bleak in the node's interpreter, e.g. `python -m pip install "./sdk/python[ble]"` in a ROS-enabled environment. Check the interpreter used by the executable.

```bash
ros2 run embodiedband_ros bridge --ros-args -p transport:=ble -p address:=02:00:00:00:00:02
ros2 run embodiedband_ros bridge --ros-args -p transport:=wifi -p address:=02:00:00:00:00:01
ros2 run embodiedband_ros bridge --ros-args -p transport:=ble_dongle -p port:=/dev/ttyACM0 -p address:=02:00:00:00:00:02
ros2 run embodiedband_ros bridge --ros-args -p transport:=esp_now -p port:=/dev/ttyACM1 -p address:=02:00:00:00:00:01
ros2 topic echo /xj002/single/status --once
```

### Two bands on one computer

Use the dual USB command above by default. Dual wireless mode supports ordinary Wi-Fi only. Provision both bands with distinct IP addresses and close other UDP receivers. Set `left_address` and `right_address` to the correct STA addresses. Swapped hands fail verification. One process publishes five topics per hand with `status.source` set to `wifi`. Check both status topics if one side drops out.

```bash
ros2 launch embodiedband_ros dual.launch.py transport:=wifi left_address:=02:00:00:00:00:01 right_address:=02:00:00:00:00:02
ros2 topic echo /xj002/left/status --once
ros2 topic echo /xj002/right/status --once
```

## 4 · Subscribe and record

Prefixes are `/xj002/single/`, `/xj002/left/` and `/xj002/right/`. Four data topics use best effort with depth 64. Status uses reliable delivery.

| Topic | Type | Contents |
| --- | --- | --- |
| emg | [EmgBlock](embodiedband_ros/msg/EmgBlock.msg) | N × 16 row-major codes, status, candidate electrodes, first sample sequence |
| imu_raw | [ImuBlock](embodiedband_ros/msg/ImuBlock.msg) | N × 9 row-major codes, packet sequence, magnetic times and flags |
| imu | sensor_msgs/Imu | m/s² and rad/s per sample, orientation unavailable (covariance[0] = −1) |
| magnetic_field | sensor_msgs/MagneticField | Tesla, bits 1 and 2 required, consecutive duplicate magnetic times suppressed |
| status | [BandStatus](embodiedband_ros/msg/BandStatus.msg) | Hand, firmware, battery (−1 unknown), counts, gaps and aligned samples about once a second while streaming |

Block headers use node receipt time. `device_time_us` retains device ticks. Live sync defaults on. Empty `host_time_us` and `sync_rtt_us=-1` indicate no mapping. Standard topics use host estimates when mapped and six-axis timing is valid, adding a wrap-aware offset for magnetic time. Otherwise they use block receipt time. Use raw blocks and flags for alignment. Keep use_sim_time disabled.

```bash
ros2 bag record -o pair --topics /xj002/left/emg /xj002/right/emg /xj002/left/imu_raw /xj002/right/imu_raw
# Ctrl+C
ros2 bag info pair
ros2 bag play pair
```

Stop live publishers before playback. Status counts SDK input. Check sequences at the subscriber as well. Replay does not measure USB throughput, long-term drift or physical synchronization.

---

## 简体中文

[English](#xj002--ros-2-sdk) · **XJ002 · ROS 2 SDK**

[首页](../README.md#简体中文) · [SDK 总览](../sdk/README.md#简体中文) · [全部文档](../docs/README.md#简体中文) · [电极和单位](../docs/protocol/electrodes.md#简体中文) · [时间标志](../docs/protocol/data-model.md#简体中文)

![一台设备或一个回放文件对应一个节点和五个话题](../docs/assets/ros2.svg)

### 1 · 构建

目标为 Ubuntu 24.04、ROS 2 Jazzy。先装好 ROS 2 和 colcon。在完整源码根目录用 Bash 运行。wheel 仅包含 Python SDK。

```bash
sudo apt-get install python3-serial ros-jazzy-sensor-msgs ros-jazzy-rosbag2
source /opt/ros/jazzy/setup.bash
export PYTHONPATH="$PWD/sdk/python/src:$PYTHONPATH"
colcon build --base-paths ros2
source install/setup.bash
ros2 interface show embodiedband_ros/msg/EmgBlock
```

每个新终端都要在仓库根目录重新执行两行 `source` 和一行 `export`。

### 2 · 无设备回放

先在终端 A 订阅，再到终端 B 启动一次回放。

```bash
# A：显式指定消息类型，在回放还未发布时即可订阅。
ros2 topic echo /xj002/single/emg embodiedband_ros/msg/EmgBlock --qos-reliability best_effort --once
# B
ros2 run embodiedband_ros bridge --ros-args -p replay:="$PWD/samples/session-01.hex"
```

默认等 2 秒后发出 16 个 EMG 时刻和 10 个 IMU 时刻，然后退出。首块 `first_seq=100`。样例的时间标志为 3，没有新磁场标记，因此标准磁场话题无消息。可运行下列测试，其中第一项用临时样例增加一次新磁场事件，第二项通过本机 UDP 验证单带、双带订阅和 Python 双带录制，第三项录放左右手 EMG。请在隔离环境中运行，确保 UDP 端口 3333–3335、3340 和 3399 空闲。

```bash
python3 ros2/test_bridge.py -v
python3 ros2/test_wifi.py
python3 ros2/test_bag.py
```

### 3 · USB 直连

关闭占用串口的 Viewer，核对端口、设备手别和当前用户的串口权限。以下二选一，替换示例端口。

```bash
ros2 run embodiedband_ros bridge --ros-args -p port:=/dev/ttyACM0
ros2 launch embodiedband_ros dual.launch.py left_port:=/dev/ttyACM0 right_port:=/dev/ttyACM1
```

回放参数 `replay` 不能与实机连接参数混用。默认 `side:=single` 接受未分配的腕带。指定 `left` 或 `right` 时，实机手别必须匹配，否则该节点退出。双 USB 启动使用独立进程，一侧停止后另一侧仍可能继续。请检查两个 status。回放中的 side 仅指定话题路径。

#### 无线启动

默认 `transport:=usb`。以下命令各选一条。先用 [Python SDK](../sdk/python/README.md#简体中文) 扫描腕带，替换示例串口和地址。BLE 直连需在运行 ROS 节点的 Python 环境安装 Bleak，例如使用能访问 ROS 包的虚拟环境并执行 `python -m pip install "./sdk/python[ble]"`，确认节点实际使用相同解释器。

```bash
ros2 run embodiedband_ros bridge --ros-args -p transport:=ble -p address:=02:00:00:00:00:02
ros2 run embodiedband_ros bridge --ros-args -p transport:=wifi -p address:=02:00:00:00:00:01
ros2 run embodiedband_ros bridge --ros-args -p transport:=ble_dongle -p port:=/dev/ttyACM0 -p address:=02:00:00:00:00:02
ros2 run embodiedband_ros bridge --ros-args -p transport:=esp_now -p port:=/dev/ttyACM1 -p address:=02:00:00:00:00:01
ros2 topic echo /xj002/single/status --once
```

#### 同机双腕带

默认使用上面的双 USB 命令。双无线仅支持普通 Wi-Fi。两只腕带须已配网并具有不同 IP。关闭其他占用 UDP 端口的采集程序。使用 `left_address` 和 `right_address` 指定实际 STA 地址。节点会核对手别，填反时停止。一个进程接收两只腕带，分别发布左右手的五个话题，`status.source` 为 `wifi`。单侧掉线时查看对应 status，另一侧可继续。

```bash
ros2 launch embodiedband_ros dual.launch.py transport:=wifi left_address:=02:00:00:00:00:01 right_address:=02:00:00:00:00:02
ros2 topic echo /xj002/left/status --once
ros2 topic echo /xj002/right/status --once
```

### 4 · 订阅与录包

默认前缀为 `/xj002/single/`，双手为 `/xj002/left/` 与 `/xj002/right/`。四个数据话题采用 best effort，队列深度 64。status 为 reliable。

| 话题 | 类型 | 内容 |
| --- | --- | --- |
| emg | [EmgBlock](embodiedband_ros/msg/EmgBlock.msg) | 逐行展开 N × 16 码值、状态、候选电极号、首个点序号 |
| imu_raw | [ImuBlock](embodiedband_ros/msg/ImuBlock.msg) | 逐行展开 N × 9 码值、包序号、磁场时间和时间标志 |
| imu | sensor_msgs/Imu | 每点 m/s² 和 rad/s，姿态协方差首项 −1 表示不提供姿态 |
| magnetic_field | sensor_msgs/MagneticField | 单位 T，要求 bit1、bit2 均置位并去重连续相同磁场时间 |
| status | [BandStatus](embodiedband_ros/msg/BandStatus.msg) | 采集中约每秒更新设备手别、版本、电池、双流计数、缺口和已对齐点数。电池未知为 −1 |

数据块的 header 是节点收块时间。`device_time_us` 保留设备时钟。实时连接默认启用同步，`host_time_us` 为空、`sync_rtt_us=-1` 表示没有可用映射。标准话题在映射可用且六轴时间有效时使用估算时刻，磁场另加回绕修正后的时间差。其余情况沿用收块时间。严格对齐请用原始块和时间标志，不能只用 header。使用系统时钟，禁用 use_sim_time。

```bash
ros2 bag record -o pair --topics /xj002/left/emg /xj002/right/emg /xj002/left/imu_raw /xj002/right/imu_raw
# Ctrl+C
ros2 bag info pair
ros2 bag play pair
```

先停止实时发布再回放。status 统计 SDK 收到的块，订阅端还需检查序号。离线回放未覆盖真实 USB 吞吐、长期漂移或物理同步。
