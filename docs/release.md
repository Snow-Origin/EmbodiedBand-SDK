# 版本发布与验收

**简体中文** · [English](release_EN.md)

[首页](../README.md) · [更新记录](../CHANGELOG.md) · [兼容矩阵](compatibility.md)

![核对版本、离线测试、打包校验和硬件验收](assets/release.svg)

## 获取和核对安装包

预览代码在 [ZK 分支](https://github.com/Snow-Origin/EmbodiedBand-SDK/tree/ZK)。可直接下载 [ZK 源码](https://github.com/Snow-Origin/EmbodiedBand-SDK/archive/refs/heads/ZK.zip)，解压后按[快速开始](quick-start.md)安装。分支内容会随提交变化。如需复现某次采集，记录具体提交和设备固件版本。

持续集成通过后，可在对应的 [Actions 运行记录](https://github.com/Snow-Origin/EmbodiedBand-SDK/actions/workflows/check.yml)下载构建产物。正式对外发布的版本以 [Releases](https://github.com/Snow-Origin/EmbodiedBand-SDK/releases) 为准。

| 构建产物 | 用途 |
| --- | --- |
| `EmbodiedBand-SDK-*.zip` | 该提交的源码、Viewer、示例、样例和图文指南 |
| `embodiedband-*.whl` | Python SDK 安装包，仍需 pySerial。Viewer 另装依赖 |
| `manifest.json` | 构建提交、协议参考版本、设备和测试范围 |
| `SHA256SUMS.txt` | 核对上述三个文件的 SHA-256 |

在 PowerShell 中用 `Get-FileHash -Algorithm SHA256 .\*.whl` 计算摘要，与可信来源发布的清单核对，再用 `python -m pip install .\embodiedband-0.2.0a2-py3-none-any.whl` 安装本版。固件包请按[烧录指南](sop/firmware.md)单独获取。

## 固件、支持与使用范围

[申请固件获取渠道](https://github.com/Snow-Origin/EmbodiedBand-SDK/issues/new?title=XJ002+%E5%9B%BA%E4%BB%B6%E7%94%B3%E8%AF%B7&body=%E8%AE%BE%E5%A4%87%EF%BC%88%E8%85%95%E5%B8%A6%E6%88%96%E6%8E%A5%E6%94%B6%E5%99%A8%EF%BC%89%0A%E7%A1%AC%E4%BB%B6%E7%89%88%E6%9C%AC%0A%E5%BD%93%E5%89%8D%E5%9B%BA%E4%BB%B6%0A%E7%9B%AE%E6%A0%87%E7%89%88%E6%9C%AC%E6%88%96%E7%94%A8%E9%80%94%0A%E8%AF%B7%E5%8B%BF%E5%A1%AB%E5%86%99%E8%AE%BE%E5%A4%87%E5%9C%B0%E5%9D%80%E3%80%81%E5%BA%8F%E5%88%97%E5%8F%B7%E3%80%81%E5%8E%9F%E5%A7%8B%E6%97%A5%E5%BF%97%E6%88%96%E4%B8%AA%E4%BA%BA%E8%81%94%E7%B3%BB%E6%96%B9%E5%BC%8F%E3%80%82)时只填设备类型、硬件和固件版本及用途。敏感日志请通过已有产品支持联系人私下提交。公开 Issue 请勿附上设备标识、地址、个人信息或固件。SDK 压缩包不含固件。拿到适配包并与支持方确认目标设备和摘要后，再按[烧录指南](sop/firmware.md)操作。

本预览版尚未声明统一的软件许可证。SDK、Viewer、文字、图示和固件的使用与再分发范围需由权利人确认。第三方组件沿用各自许可，分发前应核对实际版本，包含 pySerial、PySide6/Qt、esptool 和 ROS 2 依赖。

## 维护者构建

1. 同步更新 `sdk/python/pyproject.toml`、[兼容数据](compatibility.json)、[兼容表](compatibility.md)和[更新记录](../CHANGELOG.md)。SDK 使用 Python 包版本号，标签为 `v` 加该版本号。硬件和固件版本单独记录。
2. 在已提交的干净检出中，用 Python 3.12 运行下方命令。构建需要 Git 和可用的 Python 构建依赖。输出目录须为新目录。

```powershell
py -3.12 -m pip install ./sdk/python
py -3.12 -m unittest discover -s sdk/python/tests -v
py -3.12 tools/build_release.py --tag v0.2.0a2 --out dist/0.2.0a2
```

3. `--tag` 仅校验版本号。脚本不创建 Git 标签、不上传文件。对 `ZK`、`main` 和 `v*` 标签的推送会触发离线检查与构建。发布时使用同一已验证提交的构建产物，注明已知问题、升级步骤和硬件验收状态。
4. 在独立环境安装 wheel，运行离线样例，再逐项验收设备。未完成的项目在矩阵中保留 `pending`，发布说明明确注明预览状态。

## 复核候选发布包

ROS 包版本独立于 Python 预览标签。下载通过检查的 ZK 提交对应的四个附件，放到独立目录。在同一提交的检出中执行下面的校验。摘要用于发现内容差异，预期提交号需从可信渠道核对。

```powershell
$commit = git rev-parse HEAD
py -3.12 tools/verify_release.py dist/0.2.0a2 --tag v0.2.0a2 --commit $commit
```

校验器检查四个文件、Git 源码包提交、双语更新记录、wheel 元数据、兼容矩阵和 ROS 包版本。向 main 提交草稿 PR，预发布草稿指向同一 SHA。内容变化后重新构建。公开前复核授权和实机结果，对照上传摘要，重新下载安装并写明未验项。合并与公开发布分别确认。

## 实机验收记录

| 项目 | 至少记录 |
| --- | --- |
| 单腕带 | 系统、SDK、实际固件、USB 识别、版本、电量、双流计数、重连与缺口 |
| 双腕带 | 对调端口后的手别、单侧掉线、四路时间重叠、同步覆盖率、共同事件测得的偏差和漂移 |
| 信号检查 | 佩戴方向、静止与动作时的变化、平直通道、量程边界、采样时间异常 |
| 固件烧录 | 经授权的设备类型、包版本与摘要、写入结果、重启回读、腕带与接收器分开记录 |

不要把真实设备地址、个人采集数据或原始会话报告直接附到公开发布页。
