# Builds, releases and validation

[简体中文](release.md) · **English**

[Home](../README_EN.md) · [Changes](../CHANGELOG_EN.md) · [Compatibility](compatibility_EN.md)

![Check versions, test offline, verify packages and document hardware results](assets/en/release.svg)

## Download and install

Choose the instructions that match your ZIP. Extract the whole archive before running commands from its root.

| Download | How to install the Python SDK |
| --- | --- |
| [ZK preview source ZIP](https://github.com/Snow-Origin/EmbodiedBand-SDK/archive/refs/heads/ZK.zip) | Run `python -m pip install ./sdk/python`. Source archives contain no prebuilt wheel. |
| `EmbodiedBand-SDK-0.4.8.zip` from [Releases](https://github.com/Snow-Origin/EmbodiedBand-SDK/releases) when published | Install the included wheel using the commands below. The installation also needs pySerial. |

The preview branch can change. Record the commit and firmware for reproducible results. [SDK index](../sdk/README_EN.md) · [Viewer quick start](quick-start_EN.md)

### Install the wheel from the packaged SDK

```powershell
python -m pip install ./sdk/python/dist/embodiedband-0.4.8-py3-none-any.whl
python examples/python/01_replay.py
```

The root `manifest.json` identifies the build and validation scope. `SHA256SUMS.txt` lists the SHA-256 of every payload file including the manifest. Compare the outer ZIP digest to a trusted source.

## Firmware, support and usage terms

[Request the firmware channel](https://github.com/Snow-Origin/EmbodiedBand-SDK/issues/new?title=XJ002+firmware+request&body=Device+%28band+or+dongle%29%3A%0AHardware+revision%3A%0ACurrent+firmware%3A%0ARequested+version+or+use+case%3A%0ADo+not+post+addresses%2C+serial+numbers%2C+logs+or+contact+details.) with the product role, hardware revision and version only. For private logs use your existing product support contact. Do not attach device IDs, addresses, personal data or binaries to a public issue. The SDK ZIP contains no firmware. Confirm the package target and checksum with support before using the [USB guide](sop/firmware_EN.md).

This preview has no project-wide license declaration. Confirm usage and redistribution terms for the SDK, Viewer, text, artwork and firmware with the rights holder. Third-party components retain their respective terms. Check the versions you distribute, including pySerial, PySide6/Qt, esptool and ROS 2 packages.

## Versioning and packaging

C/C++, Python and ROS 2 share one SDK version. Increment the patch number for each subsequent delivery, starting with 0.4.5, then 0.4.6, 0.4.7 and 0.4.8. Keep hardware and firmware versions separate. Update the [matrix](compatibility.json), CMake, C header, Python metadata, ROS package, guides and change history together.

Use Python 3.12 in a clean checkout with Git. Choose an unused output directory. The build creates a single ZIP without tagging or uploading it.

```powershell
py -3.12 -m pip install ./sdk/python
py -3.12 -m unittest discover -s sdk/python/tests
py -3.12 tools/build_release.py --tag v0.4.8 --out dist/0.4.8
py -3.12 tools/verify_release.py dist/0.4.8 --tag v0.4.8 --commit (git rev-parse HEAD)
```

Before publication, check licensing, test a clean installation and document hardware results. Keep unverified items marked `pending`.

## Hardware checklist

| Test | Record |
| --- | --- |
| One band | OS, SDK, firmware, USB detection, battery, counts, reconnect and gaps |
| Two bands | Swapped ports, one-sided disconnect, four-stream overlap, aligned coverage, error and drift against a shared event |
| Signal | Fit, rest and movement, flat channels, extremes and timestamp anomalies |
| Firmware | Authorized device type, package version and digest, write status, separate band and dongle readbacks |

Remove identifiers, personal recordings and raw session reports before public distribution.
