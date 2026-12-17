---
name: embodiedband-sdk
description: "Deploy and verify the XJ002 EmbodiedBand SDK. Use for Python, Windows Viewer, C/C++, ROS 2 Jazzy, offline replay, and single/dual USB or wireless capture (手环部署、配置、回放、双腕采集)."
---

# EmbodiedBand SDK deployment

Set up only the component the user needs. Default to Python if no component is specified; use the selected component's offline check if no physical band is available. This SDK consumes 16-channel surface EMG and nine-axis IMU samples from XJ002 V1.68; it is not a server or a firmware source tree.

## Locate the SDK and select a path

1. Use the folder containing `docs/compatibility.json`, `sdk/`, `samples/`, `examples/`, and `ros2/`. If starting from the GitHub URL without a checkout, use `git clone --branch ZK https://github.com/Snow-Origin/EmbodiedBand-SDK.git` and enter `EmbodiedBand-SDK`. If a full release ZIP is already supplied, extract it and use its root instead. The Python wheel alone does not contain the examples, Viewer, C SDK, or ROS package.
2. Read `docs/compatibility.json` **from that tree**. Record the SDK version and Git revision (`git rev-parse HEAD`) or release commit (`manifest.json`). Check host OS and tool versions. Do not confuse SDK version, hardware revision, and firmware version. Use the package and build files if a guide disagrees with the checked-out version; report the mismatch.
3. Open [Host setup and offline checks](references/setup.md) and run only the selected section:

   | User goal | Route | Offline pass criterion |
   | --- | --- | --- |
   | SDK integration or no hardware | Python 3.10+ | `EMG 16 / IMU 10 samples OK` |
   | Waveforms or desktop CSV capture | Viewer on Windows with Python 3.12 | `--selftest` exits successfully |
   | Native integration | C99/C++ with a C compiler and CMake 3.16+ | CTest passes, C replay prints `EMG 16 / IMU 10 samples` |
   | ROS integration | ROS 2 Jazzy on Ubuntu 24.04 | The built bridge delivers a bundled replay to `/xj002/single/emg` |

4. Use [Live capture](references/live-capture.md) only when the task calls for a real band and this host can reach it. Prefer direct USB. Do not guess the port, address, role, or firmware. Existing approved host/device settings are enough for ordinary USB; flashing, provisioning, pairing changes, boot-mode changes, and identity writes are not default setup steps. Seek explicit authorization before changes to shared host settings or persistent device settings.
5. Report the version, component, exact check and result, and output paths. Distinguish offline self-check, simulated tests, and physical capture. If hardware, tool access, or dependencies are missing, name the blocker and mark the corresponding verification as not run. Do not publish identifiers, Wi-Fi credentials, personal recordings, or unredacted device reports.

## Use the source when you need more detail

Paths below are relative to the SDK root. Open only the docs needed for the task; each README links to its Simplified Chinese section. The SOPs have separate language links.

| Question | Source |
| --- | --- |
| Install dependencies or check optional BLE support | `sdk/python/pyproject.toml` and `sdk/python/README.md` |
| Use the public SDK or examples | `sdk/python/src/embodiedband/__init__.py`, `examples/python/README.md` |
| Build/link C or inspect decoders | `sdk/c/CMakeLists.txt`, `sdk/c/include/wrist_sdk.h`, `sdk/c/README.md` |
| Check ROS launch arguments or topics | `ros2/README.md`, `ros2/embodiedband_ros/launch/dual.launch.py` |
| Verify the Viewer, file outputs, or device symptoms | `tools/viewer/README.md`, `docs/data-files_EN.md`, `docs/sop/troubleshooting_EN.md` |
| Verify version, allowed transports, and test scope | `docs/compatibility.json`, `docs/release_EN.md`, `.github/workflows/check.yml` |
