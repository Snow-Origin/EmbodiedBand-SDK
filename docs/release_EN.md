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

In PowerShell use `Get-FileHash -Algorithm SHA256 .\*.whl`. Compare against a trusted checksum list before installing with `python -m pip install .\embodiedband-0.2.0a2-py3-none-any.whl`. Obtain firmware [separately](sop/firmware_EN.md).

## Firmware, support and usage terms

[Request the firmware channel](https://github.com/Snow-Origin/EmbodiedBand-SDK/issues/new?title=XJ002+firmware+request&body=Device+%28band+or+dongle%29%3A%0AHardware+revision%3A%0ACurrent+firmware%3A%0ARequested+version+or+use+case%3A%0ADo+not+post+addresses%2C+serial+numbers%2C+logs+or+contact+details.) with the product role, hardware revision and version only. For private logs use your existing product support contact. Do not attach device IDs, addresses, personal data or binaries to a public issue. The SDK ZIP contains no firmware. Confirm the package target and checksum with support before using the [USB guide](sop/firmware_EN.md).

This preview has no project-wide license declaration. Confirm usage and redistribution terms for the SDK, Viewer, text, artwork and firmware with the rights holder. Third-party components retain their respective terms. Check the versions you distribute, including pySerial, PySide6/Qt, esptool and ROS 2 packages.

## Maintainer build

1. Update `sdk/python/pyproject.toml`, [compatibility data](compatibility.json), [compatibility notes](compatibility_EN.md) and [change history](../CHANGELOG_EN.md). Tag the SDK version with a leading v. Hardware and firmware have separate versions.
2. In a clean committed checkout with Git, Python 3.12 and build dependencies, use a new output directory.

```powershell
py -3.12 -m pip install ./sdk/python
py -3.12 -m unittest discover -s sdk/python/tests -v
py -3.12 tools/build_release.py --tag v0.2.0a2 --out dist/0.2.0a2
```

3. `--tag` checks the version only. The script neither creates tags nor uploads files. Pushes to ZK, main and v-prefixed tags trigger checks and packaging. Use assets from the same tested commit. Include known issues, upgrade steps and hardware status.
4. Install the wheel in an isolated environment, replay the examples and run hardware checks. Keep outstanding checks marked `pending` and label previews clearly.

## Review a release candidate

The ROS package version is separate from the Python preview tag. Use the full commit of the passing ZK build. Download its four assets into a fresh directory. Run the verifier from that same checkout. Checksums detect mismatches. Obtain the expected commit from a trusted source.

```powershell
$commit = git rev-parse HEAD
py -3.12 tools/verify_release.py dist/0.2.0a2 --tag v0.2.0a2 --commit $commit
```

The verifier checks all four files, the Git archive commit, both change histories, wheel metadata, the compatibility matrix and ROS version. Prepare a draft PR to main and a draft prerelease targeting that exact SHA. Rebuild after any change. Before publication, review permissions and hardware results, compare uploaded digests, retest the download and record unresolved limitations. Keep public release and merge as separate approvals.

## Hardware checklist

| Test | Record |
| --- | --- |
| One band | OS, SDK, firmware, USB detection, battery, counts, reconnect and gaps |
| Two bands | Swapped ports, one-sided disconnect, four-stream overlap, aligned coverage, error and drift against a shared event |
| Signal | Fit, rest and movement, flat channels, extremes and timestamp anomalies |
| Firmware | Authorized device type, package version and digest, write status, separate band and dongle readbacks |

Remove identifiers, personal recordings and raw session reports before public distribution.
