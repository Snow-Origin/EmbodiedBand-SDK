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

在 PowerShell 中用 `Get-FileHash -Algorithm SHA256 .\*.whl` 计算摘要，与可信来源发布的清单核对，再用 `python -m pip install .\embodiedband-0.2.0a1-py3-none-any.whl` 安装本版。固件包请按[烧录指南](sop/firmware.md)单独获取。

## 维护者构建

1. 同步更新 `sdk/python/pyproject.toml`、[兼容数据](compatibility.json)、[兼容表](compatibility.md)和[更新记录](../CHANGELOG.md)。SDK 使用 Python 包版本号，标签为 `v` 加该版本号。硬件和固件版本单独记录。
2. 在已提交的干净检出中，用 Python 3.12 运行下方命令。构建需要 Git 和可用的 Python 构建依赖。输出目录须为新目录。

```powershell
py -3.12 -m pip install ./sdk/python
py -3.12 -m unittest discover -s sdk/python/tests -v
py -3.12 tools/build_release.py --tag v0.2.0a1 --out dist/0.2.0a1
```

3. `--tag` 仅校验版本号。脚本不创建 Git 标签、不上传文件。对 `ZK`、`main` 和 `v*` 标签的推送会触发离线检查与构建。发布时使用同一已验证提交的构建产物，注明已知问题、升级步骤和硬件验收状态。
4. 在独立环境安装 wheel，运行离线样例，再逐项验收设备。未完成的项目在矩阵中保留 `pending`，发布说明明确注明预览状态。

## 实机验收记录

| 项目 | 至少记录 |
| --- | --- |
| 单腕带 | 系统、SDK、实际固件、USB 识别、版本、电量、双流计数、重连与缺口 |
| 双腕带 | 对调端口后的手别、单侧掉线、四路时间重叠、同步覆盖率、共同事件测得的偏差和漂移 |
| 信号检查 | 佩戴方向、静止与动作时的变化、平直通道、量程边界、采样时间异常 |
| 固件烧录 | 经授权的设备类型、包版本与摘要、写入结果、重启回读、腕带与接收器分开记录 |

不要把真实设备地址、个人采集数据或原始会话报告直接附到公开发布页。
