"""Offline checks for optional BLE mode requests and Wi-Fi CSV alignment."""
import asyncio
import csv
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from embodiedband import request_ble_mode, _ble

ROOT = Path(__file__).resolve().parents[3]
EXAMPLES = ROOT / "examples/python"
ADDRESS = "020000000002"


class ModeTest(unittest.TestCase):
    def test_mode(self):
        client = MagicMock()
        client.__aenter__.return_value = client
        info = json.loads((ROOT / "samples/protocol.json").read_text())["ble"]["read_04"]
        client.read_gatt_char = AsyncMock(return_value=bytes.fromhex(info))
        client.write_gatt_char = AsyncMock()
        client.pair = AsyncMock()
        with patch.object(_ble, "_devices", AsyncMock(return_value=[SimpleNamespace(address=ADDRESS)])), \
                patch.object(_ble, "_backend") as backend:
            backend.return_value.BleakClient.return_value = client
            with self.assertRaises(ValueError):
                asyncio.run(request_ble_mode(ADDRESS, "esp_now"))
            with self.assertRaises(ConnectionError):
                asyncio.run(request_ble_mode("020000000001", "usb"))
            client.services.get_characteristic.return_value = None
            with self.assertRaises(NotImplementedError):
                asyncio.run(request_ble_mode(ADDRESS, "wifi", pair=True))
            client.pair.assert_not_awaited()
            client.write_gatt_char.assert_not_awaited()
            client.services.get_characteristic.return_value = object()
            for key, value in (("usb", 3), ("ble", 2), ("wifi", 0)):
                asyncio.run(request_ble_mode(ADDRESS, key))
                client.write_gatt_char.assert_awaited_with(_ble.uuid(11), bytes([1, value]), response=True)
            client.pair.return_value = False
            with self.assertRaises(ConnectionError):
                asyncio.run(request_ble_mode(ADDRESS, "usb", pair=True))
            self.assertEqual(client.write_gatt_char.await_count, 3)

    def test_preview(self):
        output = subprocess.check_output([sys.executable, EXAMPLES / "09_ble_mode.py",
                                          "--address", ADDRESS, "--mode", "usb"])
        self.assertIn(b"No device access", output)

    def test_synthetic_alignment(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "demo"
            subprocess.check_output([sys.executable, EXAMPLES / "08_wifi_align.py",
                                     "--demo", "--out", out])
            report = json.loads((out / "summary.json").read_text())
            self.assertEqual(report["source"], "synthetic")
            self.assertEqual(report["streams"]["right_emg"]["mapped"], 19000)
            self.assertAlmostEqual(report["coverage"], 0.94945)

    def test_wifi_timeline(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "session.json").write_text('{"transport":"wifi"}')
            for side in ("left", "right"):
                (root / side).mkdir()
                for sensor in ("imu", "emg"):
                    middle = "" if side == "right" and sensor == "imu" else "105"
                    gap = int(side == "right" and sensor == "emg")
                    (root / side / (sensor + ".csv")).write_text(
                        f"host_time_us,gap_before\n100,0\n{middle},0\n110,{gap}\n")
            out = root / "result"
            cmd = [sys.executable, EXAMPLES / "08_wifi_align.py", "--session", root, "--out", out]
            subprocess.check_output(cmd)
            summary = json.loads((out / "summary.json").read_text())
            self.assertEqual(summary["matched"], 2)
            self.assertEqual(summary["streams"]["right_emg"]["gaps"], 1)
            with (out / "aligned.csv").open() as f:
                self.assertEqual(list(csv.DictReader(f))[1]["right_imu_row"], "")
            self.assertTrue((out / "timeline.svg").is_file())
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
