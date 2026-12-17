# Host setup and offline checks

Run from the SDK root unless stated otherwise. Choose the requested component; the others are not prerequisites. Installation can need internet access. Keep dependencies in a project environment rather than modifying the host Python. The samples are synthetic and exercise decoding, not the physical device.

## Python SDK

Use Python 3.10 or later; 3.12 is a good first choice. These examples use a new `.venv`. If one already exists, verify its interpreter before reusing it or choose a new environment. Use `py -3.12` on Windows or the correct Python 3.10+ executable if the launcher is not available.

Windows PowerShell:

```powershell
py -3.12 -m venv .venv
$sdkPython = '.\.venv\Scripts\python.exe'
& $sdkPython -m pip install ./sdk/python
& $sdkPython examples/python/01_replay.py
```

Linux/macOS shell:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install ./sdk/python
.venv/bin/python examples/python/01_replay.py
```

Windows and Ubuntu are covered by repository CI. If `venv` is unavailable, use the host's corresponding Python venv package or an already available isolated environment with pip; don't fall back to system-wide pip. Use the same interpreter for install and run. For a verified release bundle, the install command can instead take the exact `embodiedband-*-py3-none-any.whl` file from `sdk/python/dist/`, not a guessed version or an unrelated PyPI package. For the wheel and ZIP checks, see [release and package verification](../../../../docs/release_EN.md) ([中文](../../../../docs/release.md)).

Expect `EMG 16 / IMU 10 samples OK`. To verify file export, run `examples/python/03_record.py --replay` with the same interpreter. It prints the fresh output directory containing `emg.csv`, `imu.csv` and `quality.json`; check for 16 EMG rows and 10 IMU rows excluding headers, and `complete: true` in the JSON. Run `-m unittest discover -s sdk/python/tests -v` with the same interpreter if SDK regression checks are requested. See [Python](../../../../sdk/python/README.md) ([中文](../../../../sdk/python/README.md#简体中文)) and [examples](../../../../examples/python/README.md) ([中文](../../../../examples/python/README.md#简体中文)).

## Windows Viewer

Use Python 3.12 on a Windows desktop. The standalone Viewer creates its own environment in `tools/viewer/.emgimuviewer-venv`; it does not need the Python SDK venv.

```powershell
py -3.12 tools/viewer/EMGIMUViewer.py --install-deps
py -3.12 tools/viewer/EMGIMUViewer.py --lang en --selftest
```

The self-test must exit successfully without accessing a band. Then open `tools/viewer/EMGIMUViewer.cmd` and select **English** or **中文** in the top bar. The Viewer remembers this choice. Use `--lang en` or `--lang zh` for a one-time override. On a headless host distinguish a missing GUI runtime from an SDK failure. Use Python replay if no GUI is needed. See the [Viewer guide](../../../../tools/viewer/README.md) ([中文](../../../../tools/viewer/README.md#简体中文)).

## C/C++ SDK

Use CMake 3.16+ and an installed C99-capable compiler. On Windows select the build tools/generator appropriate to the host; the Linux live-capture example is not built on Windows. Python 3 enables the Linux simulated serial test.

```bash
cmake -S sdk/c -B build/c -DCMAKE_BUILD_TYPE=Release
cmake --build build/c --config Release
ctest --test-dir build/c -C Release --output-on-failure
```

The sample replay test must be present and pass. To run it directly: `./build/c/wrist_replay samples/session-01.hex` with a POSIX single-config generator, or `./build/c/Release/wrist_replay.exe samples/session-01.hex` with a typical Windows multi-config generator. The summary is `EMG 16 / IMU 10 samples`. Link via `add_subdirectory` or install to a user-controlled prefix and use `find_package(WristSDK CONFIG REQUIRED)` and `EmbodiedBand::wrist_sdk`. See the [C SDK guide](../../../../sdk/c/README.md) ([中文](../../../../sdk/c/README.md#简体中文)).

## ROS 2 Jazzy

Use Ubuntu 24.04 with ROS 2 Jazzy and colcon, or a Jazzy container for isolated offline checks. With ROS apt sources configured, the host dependencies are `python3-serial`, `ros-jazzy-sensor-msgs` and `ros-jazzy-rosbag2`. Install missing system packages only with authorization or inside a disposable container. Run in Bash with the ROS system Python; do not expect an unrelated Python venv to see `rclpy` or generated messages.

```bash
source /opt/ros/jazzy/setup.bash
export PYTHONPATH="$PWD/sdk/python/src${PYTHONPATH:+:$PYTHONPATH}"
colcon build --base-paths ros2
source install/setup.bash
ros2 interface show embodiedband_ros/msg/EmgBlock
```

In new shells from the SDK root, repeat the two `source` commands and `export`. Start a subscriber before the one-shot replay:

```bash
# Terminal A: pass the type so echo can subscribe before the publisher exists.
ros2 topic echo /xj002/single/emg embodiedband_ros/msg/EmgBlock --qos-reliability best_effort --once
# Terminal B
ros2 run embodiedband_ros bridge --ros-args -p replay:="$PWD/samples/session-01.hex"
```

Expect `first_seq: 100` on the EMG topic, and the bridge to exit after replay. The bundled fixture has no fresh magnetic event, so an empty `/xj002/single/magnetic_field` topic is not a replay failure. For expanded checks, run `python3 ros2/test_bridge.py -v`, `python3 ros2/test_wifi.py` and `python3 ros2/test_bag.py` in an isolated environment with their UDP ports free. See the [ROS 2 guide](../../../../ros2/README.md) ([中文](../../../../ros2/README.md#简体中文)).
