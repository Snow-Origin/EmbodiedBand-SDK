# 版本发布与验收

[English](release_EN.md) · **简体中文**

[首页](../README_ZH.md) · [更新记录](../CHANGELOG.md) · [兼容矩阵](compatibility.md)

![核对版本、离线测试、打包校验和硬件验收](assets/release.svg)

## 下载和安装

两个完整包均包含 [Viewer Python 源码](../tools/viewer/EMGIMUViewer.py)。在 Windows 上使用 Python 3.12，先按 [Viewer 指南](../tools/viewer/README_ZH.md)安装依赖并自检，之后可双击 [EMGIMUViewer.cmd](../tools/viewer/EMGIMUViewer.cmd) 启动。

先确认下载的是哪一种 ZIP。完整解压后，在包含 `sdk` 和 `examples` 的目录执行命令。

| 下载内容 | Python SDK 安装方式 |
| --- | --- |
| `EmbodiedBand-SDK-0.4.17.zip` | 手环版。安装下方 wheel 和 pySerial。 |
| `EmbodiedBand-Ego-SDK-0.4.17.zip` | 联合版。包含完整手环版，另按包内 `ego/README_ZH.md` 的中文说明安装相机依赖。 |
| [ZK 分支源码 ZIP](https://github.com/Snow-Origin/EmbodiedBand-SDK/archive/refs/heads/ZK.zip) | 运行 `python -m pip install ./sdk/python`。分支源码不含预构建的 wheel。 |

ZK 分支会随提交变化。需要复现实验时请记录提交号和固件版本。[SDK 总览](../sdk/README_ZH.md) · [Viewer 快速开始](quick-start.md)

### 从完整包安装 wheel

```powershell
python -m pip install ./sdk/python/dist/embodiedband-0.4.17-py3-none-any.whl
python examples/python/01_replay.py
```

根目录的 `manifest.json` 记录构建提交和验收范围。`SHA256SUMS.txt` 列出包括 manifest 在内的包内文件摘要。校验整个 ZIP 时请与可信渠道提供的 SHA-256 比对。

## 固件、支持与使用范围

[申请固件获取渠道](https://github.com/Snow-Origin/EmbodiedBand-SDK/issues/new?title=XJ002+%E5%9B%BA%E4%BB%B6%E7%94%B3%E8%AF%B7&body=%E8%AE%BE%E5%A4%87%EF%BC%88%E8%85%95%E5%B8%A6%E6%88%96%E6%8E%A5%E6%94%B6%E5%99%A8%EF%BC%89%0A%E7%A1%AC%E4%BB%B6%E7%89%88%E6%9C%AC%0A%E5%BD%93%E5%89%8D%E5%9B%BA%E4%BB%B6%0A%E7%9B%AE%E6%A0%87%E7%89%88%E6%9C%AC%E6%88%96%E7%94%A8%E9%80%94%0A%E8%AF%B7%E5%8B%BF%E5%A1%AB%E5%86%99%E8%AE%BE%E5%A4%87%E5%9C%B0%E5%9D%80%E3%80%81%E5%BA%8F%E5%88%97%E5%8F%B7%E3%80%81%E5%8E%9F%E5%A7%8B%E6%97%A5%E5%BF%97%E6%88%96%E4%B8%AA%E4%BA%BA%E8%81%94%E7%B3%BB%E6%96%B9%E5%BC%8F%E3%80%82)时只填设备类型、硬件和固件版本及用途。敏感日志请通过已有产品支持联系人私下提交。公开 Issue 请勿附上设备标识、地址、个人信息或固件。SDK 压缩包不含固件。拿到适配包并与支持方确认目标设备和摘要后，再按[烧录指南](sop/firmware.md)操作。

Snow Origin 的 SDK 源码、示例和配套开发文档采用 [MIT 许可证](../LICENSE)，涵盖 Python、C / C++、ROS 2 和 Ego 扩展。可用于商业或闭源产品。复制或分发全部或实质性部分时，请一并保留版权和许可声明。两个完整包的根目录均含 `LICENSE`，Python wheel、C SDK 和 ROS 2 包也各自附带一份。

Viewer 源码和启动脚本、固件、商标、品牌图像和视频不在上述授权范围内。第三方组件（包括相机运行库）按各自许可证使用。[Viewer 第三方组件声明](Viewer-Third-Party-Notices.txt)。其他授权事项请联系[雪梦未来](https://snoworigin.tech/zh)。

## 版本与打包

C/C++、Python 和 ROS 2 使用同一个 SDK 版本号。从 0.4.5 开始，每次交付末位加一。硬件和固件单独编号。同步修改[版本矩阵](compatibility.json)、CMake、C 头文件、Python 元数据、ROS 包、指南和更新记录。

使用 Git 干净检出和 Python 3.12，在新目录中构建。脚本生成手环版和联合版两个 ZIP，不创建标签或上传。校验目录会检查两套包，也可单独传入一个 ZIP。

```powershell
py -3.12 -m pip install ./sdk/python
py -3.12 -m unittest discover -s sdk/python/tests
py -3.12 tools/build_release.py --tag v0.4.17 --out dist/0.4.17
py -3.12 tools/verify_release.py dist/0.4.17 --tag v0.4.17 --commit (git rev-parse HEAD)
```

公开前需核对授权、重新安装验证并记录硬件结果。未验项目保留 `pending`。

## 实机验收记录

| 项目 | 至少记录 |
| --- | --- |
| 单腕带 | 系统、SDK、实际固件、USB 识别、版本、电量、双流计数、重连与缺口 |
| 双腕带 | 对调端口后的手别、单侧掉线、四路时间重叠、同步覆盖率、共同事件测得的偏差和漂移 |
| 信号检查 | 佩戴方向、静止与动作时的变化、平直通道、量程边界、采样时间异常 |
| 固件烧录 | 经授权的设备类型、包版本与摘要、写入结果、重启回读、腕带与接收器分开记录 |

不要把真实设备地址、个人采集数据或原始会话报告直接附到公开发布页。

## 手环版实机验收单

每个系统单独留存一份，使用同一只已核对身份的手环。首次冷启动前记录工厂设置，使用普通用户权限测试，先断开其他采集工具。不要为测试清除设备配置。每项填写实测结果、日期、测试人和本地证据路径，未验证保留「待测」。

| 检查 | 操作与记录 | 结果 |
| --- | --- | --- |
| 环境 | 系统与版本、编译器、Python 版本、SDK 版本、腕带硬件和固件版本 | 待测 |
| 初始模式 | 使用出厂状态手环冷启动，核对 USB、黄色等待、首次连接和传输绿灯 | 待测 |
| USB | 示例 03 用 `--port` 录制 30 秒，检查两个 CSV、quality.json、断线重连 | 待测 |
| BLE | 双击到蓝色，按 BLE 地址录制 30 秒，核对计数和断线恢复。macOS 仅验证支持的接口 | 待测 |
| Wi-Fi | 双击到白色，核对入网和租约，使用 STA 地址录制 30 秒，检查缺口与重连 | 待测 |
| 冷启动 | 再次双击回有线。切到其他模式后断电重开，确认恢复保存模式 | 待测 |
| 0B 可选扩展 | 有能力的版本验证配对、忙态拒绝、切换到有线和已配网 Wi-Fi、重启后重新识别。旧版核对无写入退出 | 待测 |
| 双 Wi-Fi | 示例 06、08 检查四路共同时间区间、缺口和匹配率。用共同事件对照首尾偏差并记录时长 | 待测 |

[示例和命令](../examples/python/README_ZH.md) · [灯效与按键](sop/buttons-leds.md) · [手环使用手册](EmbodiedBand-Guide-ZH.pdf)
