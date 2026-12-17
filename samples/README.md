# Synthetic test vectors

**English** · [简体中文](#简体中文)

[Wire examples](protocol.json) follow the [five protocol paths](../docs/protocol/README.md). Run `python samples/check_protocol.py` to rebuild and compare each byte. Cases cover USB probe and wraparound NACK, two F2 and four F3 BLE fragments, Wi-Fi ER v3, gateway envelopes and hand queries. Each case is independent with synthetic addresses and IDs. They do not form a live session.

## USB

[session-01.hex](session-01.hex) contains one complete hexadecimal NBU1 frame per line. Addresses and samples are synthetic. Timing values exercise the decoder and do not describe hardware performance.

| Line | Signal | Expected output |
| --- | --- | --- |
| 1 | EMG R6F2, Rice order 0, k=3 | Sequence 100–115. Start 100000 µs, step 500. Value at row i and column j is i+j−8. |
| 2 | IMU v6, ten samples | Group sequence 200. Start 100000 µs, step 1250. Value at row i and column j is i+j+1. |

![Synthetic sampling timelines with different intervals](../docs/assets/en/sample-time.svg)

At 102500 µs, EMG has `index=5` and IMU has `index=2`. Both row and column indices start at zero and exclude metadata columns. Compare [emg.csv](emg.csv) and [imu.csv](imu.csv) or run `python examples/python/01_replay.py`.

[Decoder tests](../sdk/python/tests/test_usb.py) cover invalid CRCs, bad lengths, truncated frames, noise and arbitrary splits. These samples are for SDK replay. The Viewer connects to hardware and uses separate synthetic signals for its screenshots.

---

## 简体中文

[English](#synthetic-test-vectors) · **合成测试向量**

[五种链路的报文](protocol.json) 与 [协议索引](../docs/protocol/README.md#简体中文) 对应。运行 `python samples/check_protocol.py` 独立重建并逐字节核对。示例包括 USB 探测和跨回绕补发、BLE 两片 F2 与四片 F3、Wi-Fi ER v3、网关封装和手别查询。每条报文单独演示，地址和请求号为合成值，不构成真实会话。

### USB

[session-01.hex](session-01.hex) 每行是一帧完整 NBU1 数据，按十六进制文本存储。地址和数据均为合成值。时间间隔仅供测试，不代表产品性能。

| 行 | 数据 | 预期 |
| --- | --- | --- |
| 1 | EMG R6F2，Rice 阶数 0，k=3 | 序号 100–115。时间从 100000 µs 起，每点加 500。第 i 行第 j 列的值为 i+j−8 |
| 2 | IMU v6，10 点 | 组序号 200。时间从 100000 µs 起，每点加 1250。第 i 行第 j 列的值为 i+j+1 |

![两帧从 100000 微秒开始，16 个 EMG 点和 10 个 IMU 点在时间轴上的间距不同](../docs/assets/sample-time.svg)

图中圈出的两个点在 `102500` µs 处对齐。用这一时间查找两份 CSV，应分别得到 EMG 的 `index=5` 和 IMU 的 `index=2`。

表中 i 和 j 均从 0 开始，仅计算信号数据列。预期结果见 [emg.csv](emg.csv) 和 [imu.csv](imu.csv)。运行 `python examples/python/01_replay.py` 校验。

异常样例由[测试代码](../sdk/python/tests/test_usb.py)构造，覆盖错误 CRC、非法长度、截断、噪声和任意拆分位置。

本目录供 Python SDK 离线回放使用。V1.68 Viewer 直接连接设备，界面截图另用合成数据演示。
