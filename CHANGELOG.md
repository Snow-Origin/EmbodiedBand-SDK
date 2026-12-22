# 更新记录

[English](CHANGELOG_EN.md) · **简体中文**

## 0.4.17 · Viewer 采集与普通 Wi-Fi 协议

- 自有 SDK 源码和示例采用 [MIT 许可证](LICENSE)，覆盖 Python、C / C++、ROS 2 与 Ego 扩展。Viewer 单独授权。
- 两个 SDK 包均提供 [Viewer Python 源码](tools/viewer/EMGIMUViewer.py)和 Windows 启动脚本。首次使用请按[运行说明](tools/viewer/README_ZH.md)安装依赖。
- Viewer 更新单手和双手界面，增加肌电对齐视图、时间窗 RMS 和冻结显示。实时录制新增逐点 ADS 状态、每只手环的质量报告和双手有效重叠区间。
- BLE 直连分别处理发现和连接超时，单独统计启动阶段的样本，并在主动断开时核对尾帧。普通 Wi-Fi 改进了停录补传和间歇上传的续传检查。

- 对照固件 0.3.10，支持 PTP UTC 映射、短时守时和原有主机对时。Python 同步 CSV 与 ROS 2 原始消息增加 `sync_source`。ROS 2 订阅端和使用 `wrist_context` 的 C 应用需重新编译。
- Python 分段请求 EMG 和 IMU 补包，按采样时间匹配历史映射。C 增加组包及补传请求构造和 IMU 合包解析。Viewer 增加 PTP 状态、Wi-Fi IMU 同步列和 5 / 20 点切换。
- 仅完成离线和模拟验证。补传恢复率和跨设备同步精度待实测。

## 0.4.16 · Viewer 语言切换

- Windows 统一使用 `EMGIMUViewer.cmd`。在顶栏选择「中文」或「English」可即时切换，下次启动沿用上次选择。首次启动默认中文。
- 切换时保留连接方式和录制范围。命令行 `--lang zh`、`--lang en` 仅对本次启动生效。

## 0.4.15 · 联合采集可靠性

- 按手环采集时段检查帧数、停帧、联合匹配率及两路对时覆盖率，避免跨越丢包缺口匹配。
- 在连接手环前检查原生 H.264 首帧，记录 Orbbec 构建指纹。失败时保留原始数据，新增离线恢复命令。
- Windows、Linux 和 macOS 的 Python 测试加入 UVC 与模拟 Orbbec 采集、恢复回归检查。实机精度待验证。

## 0.4.14 · 联合版可选 Orbbec 原生采集

- 保留默认 UVC 入口，可用 Orbbec Ego SDK 2.10.6 按 UID 选择设备，录制一路 H.264 并封装为 MP4。厂商运行库需单独安装。
- 逐帧保留设备时间、SDK 系统时间和主机接收时间。帧号跳变会标记录制不完整。实机联采和物理同步精度待验证。

## 0.4.13 · Viewer 腕带无线升级

- 在「固件烧录」页增加 BLE 直连和普通 Wi-Fi OTA，共用顶部的 V1.68 格式 2 固件包，保留腕带与 Dongle 的 USB 烧录。
- 增加目标确认、提交前取消和重启核验。含 U8 的包会比对配置，按需提示 USB 供电。两套 SDK 均提供中英文界面，固件另行获取。

## 0.4.12 · 大段肌电缺口的补发

- Python SDK 通过普通 Wi-Fi 或 ESP-NOW 接收肌电时，遇到超过 200 点的缺口，会请求补发最近 200 点。原来会跳过整个缺口。
- 未补回的部分仍通过 `gap_before` 和质量报告标记。IMU 和 BLE 不支持此补发。实机恢复率待测。

## 0.4.11 · 手环开发手册与桌面采集

- 增加中文 PDF、双 Wi-Fi 时间对齐报告和可选 BLE 切换工具。切换需支持 0B 的配套固件。
- C 有线示例扩展到 Windows、macOS，增加 macOS 与 Windows GCC 持续集成。实机验收待完成。

## 0.4.10 · 手环版与手环 + Ego 版

- 两套独立 ZIP 共用手环接口和部署 Skill。联合版增加单只 USB 腕带与 UVC 相机的 Python 录制、逐帧索引和合成示例。实机对齐精度待测。
- 手环对时和相机接收使用同一高分辨率计时器，减少 Windows 上连续帧时间戳重复的问题。

## 0.4.9 · 双语指南与 SDK 下载

- [首页](README_ZH.md)可直接下载完整 SDK，内含 Python 安装包、C/C++ SDK、ROS 2 包和 Viewer。
- 所有 README 默认显示英文，可切换简体中文。[文档导航](docs/README_ZH.md)汇总快速开始、双手录制和应用接入示例。
- 更新 XJ002 佩戴示意图。Viewer 与设备协议沿用 0.4.8。

## 0.4.8 · 双手 Viewer

- [双手模式](tools/viewer/README_ZH.md)支持双 USB 直连和同一电脑上的双普通 Wi-Fi UDP。两侧各显示 16 通道肌电，分别统计接收速率、样本数和缺失率。单手保留五种连接，默认 USB。
- 显示和录制范围可以分开选择。按回读手别保存，手别重复或不明时按设备 A、B 保存。Wi-Fi 波形显示和 CSV 录制分别处理迟到的补传数据。
- 更新中英文入口、截图和[录制指南](docs/sop/dual-recording.md)。用户版烧录支持在兼容腕带上通过 USB 直接核验 U8。双腕带实机、同步精度与烧录待验。

## 0.4.7 · 同机双腕带

- [Python 双腕带录制](docs/sop/dual-recording.md) 和 [ROS 2 双手启动](ros2/README_ZH.md) 支持同一台电脑接两只普通 Wi-Fi 腕带。默认仍为双 USB。
- 两路共用 UDP 监听端口，按地址和回报手别核对身份，分别处理时钟、缺口和文件。双腕带只接受同类 USB 或普通 Wi-Fi 连接。单腕带保留五种入口。

## 0.4.6 · 无线采集

- Python 与 ROS 2 新增 BLE、普通 Wi-Fi UDP、BLE Dongle 和 ESP-NOW Dongle，默认仍为 USB 直连。
- 新增按地址发现和核对手别、F2/F3 重组、ER/BP1 解码、缺口补发及链路状态。[连接示例](sdk/python/README_ZH.md)

## 0.4.5 · 统一 SDK 交付

- C/C++、Python 和 ROS 2 统一使用 0.4.5，通过 [SDK 总览](sdk/README_ZH.md) 分别接入。发布包内附 Python wheel 和校验清单。

- 新增 [C / C++ SDK](sdk/c/README_ZH.md)、Linux USB 示例和虚拟串口测试。Python 新增出厂 SN、完整手别码和可选 Q15 录制。默认 CSV 保持原列。

- 补充 [USB、BLE、Wi-Fi、BLE Dongle 和 ESP-NOW Dongle 协议](docs/protocol/README_ZH.md)、共用控制与合成报文。C 新增无线手别 ID 及完整码解析。

## 0.2.0a2 · ROS 2 预览

- 增加 [Jazzy 节点](ros2/README_ZH.md)、原始数据块、标准单位话题、设备状态与双腕带启动文件。
- 增加[候选电极图](docs/protocol/electrodes.md#简体中文)和 Python 单位换算，原有 CSV 列序不变。
- 增加发布包核验与[固件申请入口](docs/release.md)。实机验收仍待完成。

## 0.2.0a1 · 有线采集预览

- 新增英文文档和图示、Viewer 英文启动入口，以及动作示例的英文提示与图表。

- 增加腕带发现、固件版本、电池电压、固件电量和手别查询。
- 增加左右腕带并行录制、USB 时钟同步和会话报告，保留原始设备时间。
- 分别检查 EMG 和 IMU 的停更、序号、时间与样本率，新增肌电平直和触及量程边界提示。
- 增加动作对照、双腕带和设备查询示例。新增[发布流程](docs/release.md)和[兼容矩阵](docs/compatibility.md)。
- 保留默认单设备 CSV 列。示例 03 新增 `quality.json`，完整性检查失败时保留数据并返回非零退出码。

## 0.1.0.dev0 · 开发预览

![本版 Viewer 功能示意，顶部可切换实时采集与固件烧录，采集时可查看两路计数并录制](docs/assets/viewer-guide.svg)

- 增加 XJ002 V1.68 有线直连指南、操作速查、录制流程和连接排查。
- 提供 Python USB 接收端、合成回放、CSV 录制和断线重连示例。
- 采用 V1.68 EMGIMUViewer 采集界面，默认 USB 有线，包含肌电、九轴 IMU、频谱、SNR 和 3D 姿态页面。
- 恢复 Viewer 固件烧录页，支持导入 V1.68 的 USB 固件包，分别烧录腕带和 Dongle。升级后请重新运行 `--install-deps`。
- 补充有线协议、数据字段以及 BLE、接收器、普通 Wi-Fi 概要。
- 为佩戴、连接、录制和排障步骤补充图示，增加协议时序、字段偏移和样例时间对齐图。

本预览未完成实机验收，详见[兼容范围](docs/compatibility.md)。
