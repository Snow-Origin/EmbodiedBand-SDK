# EmbodiedBand SDK · 0.4.7

[简体中文](README.md) · **English**

Use a direct USB data cable with XJ002 V1.68. Extract the whole bundle to preserve the shared sample paths.

| Guide | Directory | Use case |
| --- | --- | --- |
| [C / C++](c/README_EN.md) | `sdk/c/` | C99 library, CMake, Linux capture and cross-compilation |
| [Python](python/README_EN.md) | `sdk/python/` | Discovery, single and dual capture, CSV and signal checks |
| [ROS 2 Jazzy](../ros2/README_EN.md) | `ros2/` | Topics, dual launch and rosbag2 recording and playback |

Try the [offline examples](../examples/python/README_EN.md) without a device. For the graphical interface see the [Viewer guide](../tools/viewer/README_EN.md).

![USB](../docs/assets/en/usb-session.svg)


[Python](python/README_EN.md) and [ROS 2](../ros2/README_EN.md) use the same transport values. The default is usb.

![transport](../docs/assets/en/paths.svg)
