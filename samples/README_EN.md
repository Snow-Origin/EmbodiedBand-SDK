# Synthetic USB test vectors

[简体中文](README.md) · **English**

[session-01.hex](session-01.hex) contains one complete hexadecimal NBU1 frame per line. Addresses and samples are synthetic. Timing values exercise the decoder and do not describe hardware performance.

| Line | Signal | Expected output |
| --- | --- | --- |
| 1 | EMG R6F2, Rice order 0, k=3 | Sequence 100–115. Start 100000 µs, step 500. Value at row i and column j is i+j−8. |
| 2 | IMU v6, ten samples | Group sequence 200. Start 100000 µs, step 1250. Value at row i and column j is i+j+1. |

![Synthetic sampling timelines with different intervals](../docs/assets/en/sample-time.svg)

At 102500 µs, EMG has `index=5` and IMU has `index=2`. Both row and column indices start at zero and exclude metadata columns. Compare [emg.csv](emg.csv) and [imu.csv](imu.csv) or run `python examples/python/01_replay.py`.

[Decoder tests](../sdk/python/tests/test_usb.py) cover invalid CRCs, bad lengths, truncated frames, noise and arbitrary splits. These samples are for SDK replay. The Viewer connects to hardware and uses separate synthetic signals for its screenshots.
