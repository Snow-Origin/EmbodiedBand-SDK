# 更新记录

## 0.1.0.dev0 · 开发预览

![本版 Viewer 功能示意，顶部可切换实时采集与固件烧录，采集时可查看两路计数并录制](docs/assets/viewer-guide.svg)

- 增加 XJ002 V1.68 有线直连指南、操作速查、录制流程和连接排查。
- 提供 Python USB 接收端、合成回放、CSV 录制和断线重连示例。
- 采用 V1.68 EMGIMUViewer 采集界面，默认 USB 有线，包含肌电、九轴 IMU、频谱、SNR 和 3D 姿态页面。
- 恢复 Viewer 固件烧录页，支持导入 V1.68 的 USB 固件包，分别烧录腕带和 Dongle。升级后请重新运行 `--install-deps`。
- 补充有线协议、数据字段以及 BLE、接收器、普通 Wi-Fi 概要。
- 为佩戴、连接、录制和排障步骤补充图示，增加协议时序、字段偏移和样例时间对齐图。

本预览未完成实机验收，详见[兼容范围](docs/compatibility.md)。
