# XJ002 · ROS 2 SDK

[简体中文](README.md) · **English**

[Home](../README_EN.md) · [Electrodes and units](../docs/protocol/electrodes_EN.md) · [Timing](../docs/protocol/data-model_EN.md)

![Five topics per USB device or replay file](../docs/assets/en/ros2.svg)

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
# A
ros2 topic echo /xj002/single/emg --qos-reliability best_effort --once
# B
ros2 run embodiedband_ros bridge --ros-args -p replay:="$PWD/samples/session-01.hex"
```

After a 2 s discovery delay the replay emits 16 EMG and 10 IMU samples, then exits. Expect `first_seq=100`. The sample flags are 3, with no fresh magnetic event, so the standard magnetic topic stays silent. The first test below sets one fresh flag in a temporary fixture. The second records and plays both EMG streams.

```bash
python3 ros2/test_bridge.py -v
python3 ros2/test_bag.py
```

## 3 · Direct USB

Close the Viewer, verify serial permissions and check each physical hand and port. Choose one command and replace the example paths.

```bash
ros2 run embodiedband_ros bridge --ros-args -p port:=/dev/ttyACM0
ros2 launch embodiedband_ros dual.launch.py left_port:=/dev/ttyACM0 right_port:=/dev/ttyACM1
```

Set either `port` or `replay`. Default `side:=single` accepts unassigned bands. A live `left` or `right` node exits on an unknown or mismatched hand. Dual launch runs independent processes. One side can keep running after the other stops, so monitor both status topics. Replay side selects the topic path only.

## 4 · Subscribe and record

Prefixes are `/xj002/single/`, `/xj002/left/` and `/xj002/right/`. Four data topics use best effort with depth 64. Status uses reliable delivery.

| Topic | Type | Contents |
| --- | --- | --- |
| emg | [EmgBlock](embodiedband_ros/msg/EmgBlock.msg) | N × 16 row-major codes, status, candidate electrodes, first sample sequence |
| imu_raw | [ImuBlock](embodiedband_ros/msg/ImuBlock.msg) | N × 9 row-major codes, packet sequence, magnetic times and flags |
| imu | sensor_msgs/Imu | m/s² and rad/s per sample, orientation unavailable (covariance[0] = −1) |
| magnetic_field | sensor_msgs/MagneticField | Tesla, bits 1 and 2 required, consecutive duplicate magnetic times suppressed |
| status | [BandStatus](embodiedband_ros/msg/BandStatus.msg) | Hand, firmware, battery (−1 unknown), counts, gaps and aligned samples about once a second while streaming |

Block headers use node receipt time. `device_time_us` retains device ticks. USB sync defaults on. Empty `host_time_us` and `sync_rtt_us=-1` indicate no mapping. Standard topics use host estimates when mapped and six-axis timing is valid, adding a wrap-aware offset for magnetic time. Otherwise they use block receipt time. Use raw blocks and flags for alignment. Keep use_sim_time disabled.

```bash
ros2 bag record -o pair --topics /xj002/left/emg /xj002/right/emg /xj002/left/imu_raw /xj002/right/imu_raw
# Ctrl+C
ros2 bag info pair
ros2 bag play pair
```

Stop live publishers before playback. Status counts SDK input. Check sequences at the subscriber as well. Replay does not measure USB throughput, long-term drift or physical synchronization.
