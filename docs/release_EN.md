# Builds, releases and validation

[简体中文](release.md) · **English**

[Home](../README_EN.md) · [Changes](../CHANGELOG_EN.md) · [Compatibility](compatibility_EN.md)

![Check versions, test offline, verify packages and document hardware results](assets/en/release.svg)

## Get and verify a build

Preview code is on [ZK](https://github.com/Snow-Origin/EmbodiedBand-SDK/tree/ZK). [Download the source ZIP](https://github.com/Snow-Origin/EmbodiedBand-SDK/archive/refs/heads/ZK.zip) and follow the [quick start](quick-start_EN.md). Record the exact commit and firmware when reproducibility matters.

After CI passes, download build artifacts from the corresponding [Actions run](https://github.com/Snow-Origin/EmbodiedBand-SDK/actions/workflows/check.yml). Check [Releases](https://github.com/Snow-Origin/EmbodiedBand-SDK/releases) for published versions.

| Artifact | Contents |
| --- | --- |
| `EmbodiedBand-SDK-*.zip` | Committed source, Viewer, examples, samples and guides |
| `embodiedband-*.whl` | Python SDK, requires pySerial. Install Viewer dependencies separately. |
| `manifest.json` | Commit, reference firmware, device and verification scope |
| `SHA256SUMS.txt` | SHA-256 digests for the three files |

In PowerShell use `Get-FileHash -Algorithm SHA256 .\*.whl`. Compare against a trusted checksum list before installing with `python -m pip install .\embodiedband-0.2.0a1-py3-none-any.whl`. Obtain firmware [separately](sop/firmware_EN.md).

## Maintainer build

1. Update `sdk/python/pyproject.toml`, [compatibility data](compatibility.json), [compatibility notes](compatibility_EN.md) and [change history](../CHANGELOG_EN.md). Tag the SDK version with a leading v. Hardware and firmware have separate versions.
2. In a clean committed checkout with Git, Python 3.12 and build dependencies, use a new output directory.

```powershell
py -3.12 -m pip install ./sdk/python
py -3.12 -m unittest discover -s sdk/python/tests -v
py -3.12 tools/build_release.py --tag v0.2.0a1 --out dist/0.2.0a1
```

3. `--tag` checks the version only. The script neither creates tags nor uploads files. Pushes to ZK, main and v-prefixed tags trigger checks and packaging. Use assets from the same tested commit. Include known issues, upgrade steps and hardware status.
4. Install the wheel in an isolated environment, replay the examples and run hardware checks. Keep outstanding checks marked `pending` and label previews clearly.

## Hardware checklist

| Test | Record |
| --- | --- |
| One band | OS, SDK, firmware, USB detection, battery, counts, reconnect and gaps |
| Two bands | Swapped ports, one-sided disconnect, four-stream overlap, aligned coverage, error and drift against a shared event |
| Signal | Fit, rest and movement, flat channels, extremes and timestamp anomalies |
| Firmware | Authorized device type, package version and digest, write status, separate band and dongle readbacks |

Remove identifiers, personal recordings and raw session reports before public distribution.
