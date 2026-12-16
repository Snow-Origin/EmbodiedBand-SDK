# EmbodiedBand SDK · 0.4.7

**简体中文** · [English](README_EN.md)

XJ002 V1.68 默认使用 USB 数据线直连。请完整解压，保留目录结构，以便各语言示例读取同一份测试数据。

| 开发入口 | 目录 | 适用场景 |
| --- | --- | --- |
| [C / C++](c/README.md) | `sdk/c/` | C99 库、CMake、Linux 串口采集、嵌入式交叉编译 |
| [Python](python/README.md) | `sdk/python/` | 设备发现、单双手采集、CSV 和信号质量检查 |
| [ROS 2 Jazzy](../ros2/README.md) | `ros2/` | 数据话题、左右手启动、rosbag2 录放 |

无设备时先试 [Python 离线示例](../examples/python/README.md)。使用图形界面请打开 [Viewer 指南](../tools/viewer/README.md)。

![USB](../docs/assets/usb-session.svg)


[Python](python/README.md) 与 [ROS 2](../ros2/README.md) 使用相同的 transport 值，默认 usb。

![transport](../docs/assets/paths.svg)
