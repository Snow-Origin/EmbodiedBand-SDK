# Synthetic test vectors

**English** · [简体中文](README_ZH.md)

[Wire examples](protocol.json) follow the [five protocol paths](../docs/protocol/README.md). Run `python samples/check_protocol.py` to rebuild and compare each byte. Cases cover USB probe and wraparound NACK, two F2 and four F3 BLE fragments, Wi-Fi ER v3, UTC and holdover mappings, IMU grouping and replay requests, gateway envelopes and hand queries. Each case is independent with synthetic addresses and IDs. They do not form a live session.

## USB

[session-01.hex](session-01.hex) contains one complete hexadecimal NBU1 frame per line. Addresses and samples are synthetic. Timing values exercise the decoder and do not describe hardware performance.

| Line | Signal | Expected output |
| --- | --- | --- |
| 1 | EMG R6F2, Rice order 0, k=3 | Sequence 100–115. Start 100000 µs, step 500. Value at row i and column j is i+j−8. |
| 2 | IMU v6, ten samples | Group sequence 200. Start 100000 µs, step 1250. Value at row i and column j is i+j+1. |

![Synthetic sampling timelines with different intervals](../docs/assets/en/sample-time.svg)

At 102500 µs, EMG has `index=5` and IMU has `index=2`. Both row and column indices start at zero and exclude metadata columns. Compare [emg.csv](emg.csv) and [imu.csv](imu.csv) or run `python examples/python/01_replay.py`.

[Decoder tests](../sdk/python/tests/test_usb.py) cover invalid CRCs, bad lengths, truncated frames, noise and arbitrary splits. These samples are for SDK replay. The Viewer connects to hardware and uses separate synthetic signals for its screenshots.
