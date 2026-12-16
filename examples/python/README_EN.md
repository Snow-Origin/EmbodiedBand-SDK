# Python examples

[简体中文](README.md) · **English**

[Install the SDK](../../sdk/python/README_EN.md) and run from the repository root. Replace COM5 with the band port.

![Basic offline and USB workflows](../../docs/assets/en/examples.svg)

| Command | Result |
| --- | --- |
| `python examples/python/01_replay.py` | Check synthetic data and timestamps |
| `python examples/python/02_stream.py` | List system serial ports only |
| `python examples/python/02_stream.py --port COM5` | Print counts, rates, gaps and the latest sample once per second |
| `python examples/python/03_record.py --replay` | Export two sample CSV files and a quality report |
| `python examples/python/03_record.py --port COM5 --seconds 10` | Record ten seconds into a new folder under recordings |
| `python examples/python/04_reconnect.py --port COM5` | Retry the same port every two seconds. Stop if the known device address changes. |
| `python examples/python/03_record.py --replay --pose` | Include raw Q15 quaternions and auxiliary fields |
| `python examples/python/05_devices.py` | Serial and address are masked unless `--full-id` is supplied. Query side, version, voltage and charge. Restrict queries with `--port COM5`. |
| `python examples/python/06_dual.py --seconds 30` | [Capture both bands](../../docs/sop/dual-recording_EN.md) into separate folders with a shared report |
| `python examples/python/07_motion.py --demo --lang en` | Create a synthetic chart and JSON metrics |
| `python examples/python/07_motion.py --port COM5 --lang en` | Follow the prompts and save raw samples with a comparison chart |

Ctrl+C stops continuous examples. Example 04 restores a session on the same port. If the port number changes, verify the device and specify the new port.

## Read the motion chart

![Synthetic EMG and angular velocity RMS during rest, grip, relaxation and rotation](../../docs/assets/en/motion.svg)

Example 07 prompts you to rest, grip gently, relax and rotate slowly. Each live phase lasts three seconds by default. Change this with `--phase-seconds 5`. Open `motion.svg` in the printed folder. `motion.json` stores counts and metrics. Live runs also save the two CSV files.

EMG uses per-channel RMS after mean removal, then takes the root mean square across all 16 channels. The gyroscope metric is the RMS magnitude of the angular velocity vector. The plots have separate scales in raw counts. Compare like signals at the same settings. Phase assignment follows host arrival time without compensating for reaction or transfer delays. These are prompted movements, not automatic gesture classification.


## Wireless examples

Scan with 05 before connecting. Scripts 02, 03, 04 and 07 share the same live selectors. Example 06 supports two USB bands by default or two Wi-Fi bands. Replace sample addresses.

```bash
python examples/python/05_devices.py --transport wifi --full-id
python examples/python/06_dual.py --transport wifi --seconds 30
python examples/python/02_stream.py --transport wifi --address 020000000001
python examples/python/03_record.py --transport ble --address 020000000002 --seconds 10
python examples/python/05_devices.py --transport ble_dongle --port COM6 --full-id
python examples/python/02_stream.py --transport ble_dongle --port COM6 --address 020000000002
python examples/python/02_stream.py --transport esp_now --port COM7 --address 020000000001
```
