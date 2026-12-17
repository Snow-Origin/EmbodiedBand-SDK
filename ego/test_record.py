"""Offline tests. No camera or serial port is accessed."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event, current_thread, main_thread
import unittest
from unittest.mock import patch, MagicMock
from dataclasses import replace

import cv2
import numpy as np

from embodiedband import Band
from ego import record, replay, align
from ego.recover import recover


class SessionTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name) / "capture"
        self.part = self.out / "part0001"

    def test_demo(self):
        with patch("ego.Band.connect", side_effect=AssertionError):
            report = record(self.out, demo=True)
        self.assertTrue(report["complete"])
        self.assertEqual(report["matched_frames"], 60)
        self.assertEqual(report["band"]["emg"]["samples"], 4000)
        self.assertEqual(report["band"]["imu"]["samples"], 1600)
        rows = list(replay(self.part, side="left"))
        self.assertEqual(rows[1]["emg_delta_us"], 167)
        self.assertEqual(rows[1]["imu_delta_us"], 417)
        with self.assertRaises(FileExistsError):
            record(self.out, demo=True)
        with self.assertRaises(FileExistsError):
            align(self.part, self.out / "alignment.csv", side="left")
        recovered = recover(self.out, self.out.parent / "salvaged")
        self.assertFalse(recovered["complete"])
        self.assertEqual(recovered["matched_frames"], 60)

    def test_external_pts_and_wrist_csv(self):
        self.part.mkdir(parents=True)
        (self.part / "test_camera_right_part0001_pts.csv").write_text(
            "timestamp_us\n99\n100\n105\n110\n200\n300\n301\n")
        for kind in ("emg", "imu"):
            (self.part / f"test_wristband_right_{kind}_part0001.csv").write_text(
                "index_time_us,host_us,time_valid\n100,100,1\n105,105,0\n110,110,1\n300,300,1\n")
        rows = list(replay(self.part, side="right", view="right", tolerance_us=5))
        self.assertEqual([x["imu_row"] for x in rows], [None, 0, None, 2, None, 3, None])
        self.assertEqual(rows[3]["emg_delta_us"], 0)
        with self.assertRaises(ValueError):
            list(replay(self.part, side="right", view="up"))

    def test_no_device_by_default(self):
        with self.assertRaises(ValueError):
            record(self.out)
        with self.assertRaises(ValueError):
            record(self.out, demo=True, camera=0)
        self.assertFalse(self.out.exists())

    def test_gap_and_failed_video_check(self):
        self.part.mkdir(parents=True)
        (self.part / "s_camera_up_part0001_pts.csv").write_text("timestamp_us\n10000\n10500\n14000\n")
        for kind in ("imu", "emg"):
            (self.part / f"s_wristband_left_{kind}_part0001.csv").write_text(
                "host_time_us,gap_before\n10000,0\n14000,1\n")
        rows = list(replay(self.part, side="left"))
        self.assertEqual([row["imu_row"] for row in rows], [0, None, 1])
        index = self.out / "index.csv"
        with self.assertRaises(OSError):
            align(self.part, index, side="left", check_video=True)
        self.assertFalse(index.exists())
        self.assertEqual(align(self.part, index, side="left")["matched_frames"], 2)

    def test_joint_window(self):
        from ego import assess
        self.part.mkdir(parents=True)
        for kind in ("imu", "emg"):
            (self.part / f"s_wristband_left_{kind}_part0001.csv").write_text(
                "host_time_us\n" + "".join(f"{i * 1000}\n" for i in range(2001)))
        health = dict(complete=True, emg=dict(samples=4000, aligned_samples=4000),
                      imu=dict(samples=1600, aligned_samples=1600))
        for case, indices, expected in [
                ("stall", range(3), "low_frame_count"),
                ("pause", [*range(25), *range(34, 60), *range(60, 70)], "camera_stall"),
                ("late", [*range(-30, 0), *range(10, 60)], "camera_stall"),
                ("ok", range(-10, 67), None)]:
            with self.subTest(case=case):
                (self.part / "s_camera_up_part0001_pts.csv").write_text(
                    "timestamp_us\n" + "".join(f"{i*1000000//30}\n" for i in indices))
                report = align(self.part, self.out / case, side="left", window=(0, 2000000))
                report.update(playback_fps=30, band=health, requested_seconds=2)
                assess(report)
                self.assertEqual(report["complete"], expected is None)
                if expected:
                    self.assertIn(expected, report["issues"])
        self.assertEqual(report["window_frames"], 60)
        self.assertEqual(report["actual_fps"], 30)
        self.assertEqual(report["window_coverage"], 1)
        for kind in ("imu", "emg"):
            (self.part / f"s_wristband_left_{kind}_part0001.csv").write_text(
                "host_time_us\n" + "".join(f"{i * 1000}\n" for i in range(100)))
        report.update(align(self.part, self.out / "partial", side="left", window=(0, 2000000)))
        self.assertEqual(report["window_matched"], 3)
        self.assertEqual(report["window_coverage"], .05)
        assess(report)
        self.assertFalse(report["complete"])
        self.assertIn("low_joint_coverage", report["issues"])
        health["imu"]["aligned_samples"] = 100
        assess(report)
        self.assertIn("low_imu_sync", report["issues"])

    def test_camera_failure(self):
        with patch("ego.cv2.VideoCapture") as cam, patch("ego.Band.connect") as connect:
            cam.return_value.read.return_value = (False, None)
            cam.return_value.get.return_value = 30
            with self.assertRaises(OSError):
                record(self.out, port="mock", camera=0, side="left")
            connect.assert_not_called()
            cam.return_value.release.assert_called_once()
        self.assertFalse(json.loads((self.out / "quality.json").read_text())["complete"])

    def test_simulated_live(self):
        camera = MagicMock()
        camera.get.return_value = 30
        finished = Event()
        timestamps = iter([1000, 34000, 67000, 100000])
        window = iter([2000, 2000, 102000])
        def timestamp():
            if current_thread() is main_thread():
                return next(window)
            stamp = next(timestamps, 133000)
            if stamp == 100000:
                finished.set()
            return stamp
        stopped = Event()
        def read():
            if finished.is_set():
                stopped.wait(2)
            return True, np.zeros((48, 64, 3), np.uint8)
        camera.read.side_effect = read
        decoder = cv2.VideoCapture
        sample = Path(__file__).resolve().parents[1] / "samples/session-01.hex"
        with Band.replay(sample) as src:
            blocks = list(src.stream())

        def stream(*, sync, seconds, stop):
            self.assertTrue(sync)
            start = band.clock.host_now_us()
            for block in blocks:
                times = tuple(start + i * 12000 for i in range(len(block.values)))
                yield replace(block, host_time_us=times)
            self.assertTrue(finished.wait(2))
            stop.set()
            stopped.set()

        with patch("ego.cv2.VideoCapture", side_effect=lambda x: camera if x == 0 else decoder(x)), \
                patch("ego.Clock") as clock, patch("ego.Band.connect") as connect:
            clock.return_value.host_now_us.side_effect = timestamp
            band = connect.return_value.__enter__.return_value
            band.stream.side_effect = stream
            band.health.return_value = dict(complete=True, emg=dict(samples=16, aligned_samples=16),
                                            imu=dict(samples=10, aligned_samples=10))
            report = record(self.out, port="mock", camera=0, side="right", seconds=.1, tolerance_us=6000)
        self.assertTrue(report["complete"])
        self.assertGreater(report["matched_frames"], 0)
        camera.release.assert_called_once()
