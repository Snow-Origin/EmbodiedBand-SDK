import csv
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import embodiedband as sdk
from test_usb import DEVICE, SAMPLE, frame, raw

ROOT = SAMPLE.parents[1]
RIGHT = bytes.fromhex("020000000002")


def motion(t=1000, seq=7, soc=782):
    header = struct.pack("<BBBHIBHBBHhh", 187, 7, 32, seq, t, 1, 3980, 0, 1, soc, 0, 0)
    return header + bytes(280) + struct.pack("<IIB", t, t, 3) + bytes(81) + b"\x55"


class Port:
    in_waiting = 4096

    def __init__(self, mac=DEVICE, side=3):
        self.mac, self.side = mac, side
        self.writes = []
        self.data = b""
        self.closed = False
        self.n = 0

    def write(self, packet):
        self.writes.append(packet)
        stream, payload = packet[5], packet[14:]
        if stream == 4:
            self.data += frame(4, b"\1\1"+bytes(62), self.mac)
        elif stream == 10 and payload == b"\1\1":
            status = struct.pack("<BBBi17s13s32s", 1, 1, 14, 3980, b"", b"", b"0.3.7")
            self.data += frame(10, status, self.mac)
        elif stream == 10 and payload[:2] == b"\1\x0f":
            code = {3: 0x1c, 4: 0x89}.get(self.side, 0)
            self.data += frame(10, payload + bytes([2, self.side, code, 0]) + self.mac, self.mac)
            self.data += frame(2, motion(), self.mac)
        elif stream == 10 and payload[:2] == b"\1\x0d":
            self.data += frame(10, payload + bytes([self.side]), self.mac)
            self.data += frame(2, motion(), self.mac)
        elif stream == 3:
            seq, t0, t1, t2 = struct.unpack_from("<Hqqq", payload, 3)
            t3 = t0 + 100 + t2 - t1
            self.data += frame(3, b"\xdd\1B"+struct.pack("<Hqqqq", seq, t3, t1-t0, 100,
                                                        t3+t1-t0), self.mac)
        return len(packet)

    def read(self, size):
        if self.data:
            data, self.data = self.data, b""
            return data
        import time
        time.sleep(0.002)
        self.n += 1
        t = 10000 + 2000*self.n
        req = frame(3, b"\xdd\1@" + struct.pack("<Hq", 1, 10000), self.mac) if self.n == 1 else b""
        return req + frame(1, raw(self.n, t), self.mac) + frame(2, motion(t, self.n), self.mac)

    def close(self):
        self.closed = True


class Capture(unittest.TestCase):
    def test_scan(self):
        p = Port()
        ports = [SimpleNamespace(device="COM4", vid=0x303A, pid=0x1001),
                 SimpleNamespace(device="COM6", vid=1, pid=2)]
        with patch("serial.Serial", return_value=p) as serial, patch("serial.tools.list_ports.comports", return_value=ports):
            info, = sdk.discover()
        self.assertEqual((info.port, info.device_id, info.hand), ("COM4", DEVICE.hex(), "left"))
        self.assertEqual((info.firmware, info.battery_mv, info.battery_percent), ("0.3.7", 3980, 78.2))
        self.assertTrue(info.vbus and info.emg_ready and info.imu_ready)
        self.assertTrue(p.closed)
        serial.assert_called_once()
        self.assertNotIn(7, [x[5] for x in p.writes])

    def test_sync(self):
        from embodiedband.clock import Clock
        c = Clock()
        self.assertFalse(c.map_times((0,)))
        answer = c.handle(b"\xdd\1@" + struct.pack("<Hq", 8, 2**32-80))
        self.assertEqual(answer[:3], b"\xdd\1A")
        t1, t2 = struct.unpack_from("<qq", answer, 13)
        ref = 2**32 + 20 + t2-t1
        offset = t1 - (2**32-80)
        def result(seq):
            return b"\xdd\1B"+struct.pack("<Hqqqq", seq, ref, offset, 100, ref+offset)
        c.handle(result(9))
        self.assertFalse(c.map_times((2,)))
        c.handle(result(8))
        self.assertEqual(c.map_times((2**32-1, 2)), (t1+79, t1+82))
        with patch("embodiedband.clock.perf_counter_ns", return_value=10**20):
            self.assertFalse(c.map_times((3,)))

    def test_quality(self):
        q = sdk.Quality()
        block = sdk.Block("emg", 0, (1, 2), ((0,)*16, (0,)*15 + (8388607,)), True)
        q.add(block)
        r = q.report()
        self.assertFalse(r["complete"])
        self.assertEqual(r["imu"]["state"], "missing")
        self.assertEqual(r["emg"]["gaps"], 1)
        self.assertEqual(r["emg"]["rail_channels"], [16])
        self.assertEqual(r["emg"]["flat_channels"], list(range(1, 16)))
        self.assertEqual(r["emg"]["rms"][15], 8388607 / 2)

    def test_time_wrap_and_short_outage(self):
        q = sdk.Quality(("imu",), start=1)
        q.add(sdk.Block("imu", 0, (2**32-400, 100), ((0,)*9,)*2), 1)
        self.assertEqual(q.report(1)["imu"]["sample_rate_hz"], 2000)
        q.check(4.5)
        q.add(sdk.Block("imu", 1, (101,), ((0,)*9,)), 5)
        recovered = q.report(5)
        self.assertFalse(recovered["complete"])
        self.assertEqual(recovered["imu"]["state"], "updating")
        self.assertEqual(recovered["imu"]["interruptions"], 1)
        q.add(sdk.Block("imu", 2, (99,), ((0,)*9,)), 6)
        self.assertIsNone(q.report(6)["imu"]["sample_rate_hz"])

    def test_stale_clock_cannot_align_future_data(self):
        from embodiedband.clock import Clock
        c = Clock()
        with patch("embodiedband.clock.perf_counter_ns", return_value=50000):
            c.mapping = (42, 123456789, 50)
            self.assertFalse(c.map_times((10_000_000,)))
            self.assertFalse(c.map_times((45, 44)))

    def test_changed_hand_stops_before_recording(self):
        a, b = Port(DEVICE, 4), Port(RIGHT, 3)
        with tempfile.TemporaryDirectory() as tmp, patch("serial.Serial", side_effect=[a,b]):
            with self.assertRaises(ConnectionError):
                sdk.record_pair(sdk.DeviceInfo("A",DEVICE.hex(),"left"),
                                sdk.DeviceInfo("B",RIGHT.hex(),"right"), Path(tmp)/"out")
            self.assertTrue(a.closed)
            self.assertFalse(list(Path(tmp).rglob("*.csv")))

    def test_stalled_sensor(self):
        now = [0.0]
        def read(size):
            now[0] += 0.25
            if now[0] == 0.25:
                return frame(4,b"\1\1"+bytes(62)) + frame(2, motion())
            return frame(1,raw(int(now[0]*4), int(now[0]*1000)))
        with patch("serial.Serial") as serial, patch("embodiedband.monotonic",side_effect=lambda:now[0]):
            serial.return_value.in_waiting = 4096
            serial.return_value.read.side_effect = read
            with sdk.Band.connect(port="TEST") as band:
                with self.assertWarnsRegex(RuntimeWarning, "imu"):
                    list(band.stream(seconds=5))
                self.assertEqual(band.health()["imu"]["state"], "stalled")
                self.assertFalse(band.health()["complete"])

    def test_pair(self):
        def connect(port, *args, **kw):
            return Port(RIGHT, 4) if port == "B" else Port()
        with patch("serial.Serial",side_effect=connect), tempfile.TemporaryDirectory() as folder:
            right, left = sdk.discover(["B", "A"])
            root = Path(folder)/"session"
            report = sdk.record_pair(left, right, root, seconds=0.18)
            self.assertTrue(report["synchronized"])
            for side in ("left","right"):
                self.assertEqual(report[side]["device_id"], (DEVICE if side=="left" else RIGHT).hex())
                for f in ("emg", "imu"):
                    with (root/side/(f+".csv")).open() as csvfile:
                        rows = list(csv.DictReader(csvfile))
                    self.assertTrue(any(r["host_time_us"] and r["sync_rtt_us"]=="100" for r in rows))
            with self.assertRaises(ValueError):
                sdk.record_pair(right,left,Path(folder)/"swapped",seconds=.1)
            with patch("serial.Serial",return_value=Port(RIGHT,4)), self.assertRaises(ConnectionError):
                sdk.record_pair(left,right,Path(folder)/"changed",seconds=.1)

    def test_missing_percent_and_invalid_side_token(self):
        from embodiedband.device import Query
        from embodiedband.usb import Decoder
        q = Query("USB", DEVICE)
        q.accept(b"\1\x0d\0\0\0\0\3")
        self.assertFalse(q.got_hand)
        q.power(next(Decoder().feed(frame(2, motion(soc=65535)))))
        self.assertEqual(q.info.battery_mv, 3980)
        self.assertIsNone(q.info.battery_percent)

    def test_no_sync_or_partial_disconnect(self):
        class NoSync(Port):
            def write(self, packet):
                if packet[5] != 3:
                    return super().write(packet)
                return len(packet)

            def read(self, size):
                if self.n == 4 and self.side == 3:
                    raise OSError("USB disconnected")
                return super().read(size)

        with patch("serial.Serial", side_effect=[NoSync(), NoSync(RIGHT, 4)]), tempfile.TemporaryDirectory() as folder:
            root = Path(folder)/"session"
            result = sdk.record_pair(sdk.DeviceInfo("A", DEVICE.hex(), "left"),
                                     sdk.DeviceInfo("B", RIGHT.hex(), "right"), root, seconds=.15)
            self.assertFalse(result["synchronized"])
            self.assertFalse(result["complete"])
            self.assertIn("disconnected", result["left"]["error"])
            self.assertGreater(result["right"]["emg"]["samples"], result["left"]["emg"]["samples"])
            with (root/"right/emg.csv").open() as f:
                self.assertTrue(all(not row["host_time_us"] for row in csv.DictReader(f)))
            self.assertEqual(result, json.loads((root/"session.json").read_text()))

    def test_record_summary(self):
        with tempfile.TemporaryDirectory() as folder:
            subprocess.run([sys.executable, ROOT/"examples/python/03_record.py", "--replay",
                            "--out",folder],check=True,stdout=subprocess.PIPE)
            report=json.loads((Path(folder)/"quality.json").read_text())
            self.assertTrue(report["complete"])
            self.assertEqual(report["imu"]["samples"], 10)
            self.assertEqual(report["emg"]["samples"], 16)
            self.assertAlmostEqual(report["emg"]["sample_rate_hz"], 2000)
            self.assertAlmostEqual(report["imu"]["sample_rate_hz"], 800)
            self.assertEqual(report["emg"]["flat_channels"], [])

    def test_release_metadata(self):
        import re
        version = re.search(r'^version = "(.+)"$', (ROOT/"sdk/python/pyproject.toml").read_text(), re.M)[1]
        matrix = json.loads((ROOT/"docs/compatibility.json").read_text(encoding="utf-8"))
        self.assertEqual(matrix["sdk"], version)
        self.assertIn(version, (ROOT/"CHANGELOG.md").read_text(encoding="utf-8"))
        for key in ("sdk", "firmware", "hardware"):
            self.assertIn(matrix[key], (ROOT/"docs/compatibility.md").read_text(encoding="utf-8"))
        self.assertTrue((ROOT/"tools/build_release.py").is_file())

    def test_demos(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in ("05_devices","06_dual","07_motion"):
                subprocess.run([sys.executable, ROOT/f"examples/python/{name}.py","--help"],
                               stdout=subprocess.PIPE,check=True)
            subprocess.run([sys.executable, ROOT/"examples/python/07_motion.py", "--demo",
                            "--out",folder],check=True,stdout=subprocess.PIPE)
            results=json.loads((Path(folder)/"motion.json").read_text())
            self.assertGreater(results["grip"]["emg_rms"], results["rest"]["emg_rms"])
            self.assertGreater(results["rotate"]["gyro_rms"], results["relax"]["gyro_rms"])
            self.assertTrue((Path(folder)/"motion.svg").exists())
