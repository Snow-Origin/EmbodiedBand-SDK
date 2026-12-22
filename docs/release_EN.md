# Builds, releases and validation

**English** · [简体中文](release.md)

[Home](../README.md) · [Changes](../CHANGELOG_EN.md) · [Compatibility](compatibility_EN.md)

![Check versions, test offline, verify packages and document hardware results](assets/en/release.svg)

## Download and install

Both editions include the [Viewer Python source](../tools/viewer/EMGIMUViewer.py). On Windows, use Python 3.12 and follow the [Viewer guide](../tools/viewer/README.md) to install dependencies and run the self-test. You can then double-click [EMGIMUViewer.cmd](../tools/viewer/EMGIMUViewer.cmd).

Choose the instructions that match your ZIP. Extract the whole archive before running commands from its root.

| Download | How to install the Python SDK |
| --- | --- |
| `EmbodiedBand-SDK-0.4.17.zip` | Band edition. Install the wheel below and pySerial. |
| `EmbodiedBand-Ego-SDK-0.4.17.zip` | Combined edition. Includes the band SDK. See `ego/README.md` inside this edition for camera dependencies. |
| [ZK source ZIP](https://github.com/Snow-Origin/EmbodiedBand-SDK/archive/refs/heads/ZK.zip) | Run `python -m pip install ./sdk/python`. Source archives contain no prebuilt wheel. |

The ZK branch can change. Record the commit and firmware for reproducible results. [SDK index](../sdk/README.md) · [Viewer quick start](quick-start_EN.md)

### Install the wheel from the packaged SDK

```powershell
python -m pip install ./sdk/python/dist/embodiedband-0.4.17-py3-none-any.whl
python examples/python/01_replay.py
```

The root `manifest.json` identifies the build and validation scope. `SHA256SUMS.txt` lists the SHA-256 of every payload file including the manifest. Compare the outer ZIP digest to a trusted source.

## Firmware, support and usage terms

[Request the firmware channel](https://github.com/Snow-Origin/EmbodiedBand-SDK/issues/new?title=XJ002+firmware+request&body=Device+%28band+or+dongle%29%3A%0AHardware+revision%3A%0ACurrent+firmware%3A%0ARequested+version+or+use+case%3A%0ADo+not+post+addresses%2C+serial+numbers%2C+logs+or+contact+details.) with the product role, hardware revision and version only. For private logs use your existing product support contact. Do not attach device IDs, addresses, personal data or binaries to a public issue. The SDK ZIP contains no firmware. Confirm the package target and checksum with support before using the [USB guide](sop/firmware_EN.md).

Snow Origin provides its SDK source code, examples and accompanying developer documentation under the [MIT License](../LICENSE). This covers Python, C/C++, ROS 2 and the Ego extension. Commercial and closed-source integration are permitted. Preserve the copyright and permission notices in all copies or substantial portions. Both ZIPs include `LICENSE` at the root. The Python wheel, C SDK and ROS 2 package also include copies.

This grant excludes the Viewer source code and launcher, firmware, trademarks, brand imagery and videos. Third-party components, including camera runtimes, retain their own licenses. See the [Viewer third-party notices](Viewer-Third-Party-Notices.txt). Contact [Snow Origin](https://snoworigin.tech/zh) for other permissions.

## Versioning and packaging

C/C++, Python and ROS 2 share one SDK version. Increment the patch number for each subsequent delivery, starting with 0.4.5. Keep hardware and firmware versions separate. Update the [matrix](compatibility.json), CMake, C header, Python metadata, ROS package, guides and change history together.

Use Python 3.12 in a clean checkout with Git. Choose an unused output directory. The build creates two ZIPs without tagging or uploading them. Verify the directory to check both editions or supply a single ZIP path.

```powershell
py -3.12 -m pip install ./sdk/python
py -3.12 -m unittest discover -s sdk/python/tests
py -3.12 tools/build_release.py --tag v0.4.17 --out dist/0.4.17
py -3.12 tools/verify_release.py dist/0.4.17 --tag v0.4.17 --commit (git rev-parse HEAD)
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

## Wristband hardware acceptance

Keep one record per OS. Identify the band, close other clients and record the factory state before the first boot. Never erase settings for a test. Record actual results, operator, date and a private evidence path.

| Check | Procedure | Result |
| --- | --- | --- |
| Environment | Record OS, compiler, Python, SDK, hardware and firmware versions | Pending |
| Initial state | Cold boot a factory-configured band. Check USB, yellow waiting and green transmission | Pending |
| USB | Record 30 seconds using example 03 with `--port`. Check both CSVs, quality.json and reconnection | Pending |
| BLE | Double-click to blue. Record by BLE address for 30 seconds. Check counts and reconnection. Limit macOS checks to supported interfaces | Pending |
| Wi-Fi | Double-click to white. Check network and lease. Record 30 seconds by STA address, check gaps and reconnect | Pending |
| Cold start | Cycle back to USB. Switch once more and power-cycle. Check restoration of the saved mode | Pending |
| Optional 0B | Test pairing, busy rejection, wired and provisioned Wi-Fi switches and rediscovery. Verify no write on older firmware | Pending |
| Dual Wi-Fi | Run examples 06 and 08. Check four-stream overlap, gaps and coverage. Compare shared events at start and end, recording the duration | Pending |

[Examples](../examples/python/README.md) · [LED and button](sop/buttons-leds_EN.md) · [Chinese PDF](EmbodiedBand-Guide-ZH.pdf)
