"""The offline motion example exports only metrics and a chart."""
import json
from math import sqrt
from pathlib import Path
import runpy
from statistics import pvariance
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree


ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "examples/python/07_motion.py"


class MotionDemo(unittest.TestCase):
    def test_offline_export(self):
        blocks = list(runpy.run_path(str(SCRIPT))["synthetic"]())
        expected = {"source": "synthetic"}
        for i, name in enumerate(("rest", "grip", "relax", "rotate")):
            emg, gyro = [], []
            for phase, block in blocks:
                if phase != i:
                    continue
                if block.kind == "emg":
                    emg.extend(block.values)
                else:
                    gyro.extend(sum(x*x for x in row[3:6]) for row in block.values)
            self.assertEqual((len(emg), len(gyro)), (5000, 500))
            self.assertTrue(all(len(row) == 16 for row in emg))
            expected[name] = {
                "emg_rms": round(sqrt(sum(map(pvariance, zip(*emg))) / 16), 3),
                "gyro_rms": round(sqrt(sum(gyro) / len(gyro)), 3),
                "samples": {"emg": len(emg), "imu": len(gyro)},
            }
        for kind, step in (("emg", 500), ("imu", 5000)):
            times = [t for _, b in blocks if b.kind == kind for t in b.device_time_us]
            self.assertEqual(times, list(range(0, 10_000_000, step)))
        for lang in ("zh", "en"):
            with self.subTest(lang=lang), TemporaryDirectory() as folder:
                out = Path(folder)
                subprocess.run([sys.executable, SCRIPT, "--demo", "--lang", lang, "--out", out],
                               cwd=ROOT, check=True, capture_output=True)
                self.assertEqual({f.name for f in out.iterdir()}, {"motion.json", "motion.svg"})
                summary = json.loads((out / "motion.json").read_text())
                self.assertEqual(summary, expected)
                chart = (out / "motion.svg").read_text(encoding="utf-8")
                labels = list(ElementTree.fromstring(chart).itertext())
                self.assertIn("Grip" if lang == "en" else "轻握", labels)
                for name in ("rest", "grip", "relax", "rotate"):
                    for metric in ("emg_rms", "gyro_rms"):
                        self.assertIn(f"{expected[name][metric]:g}", labels)

    def test_existing_chart_is_preserved(self):
        with TemporaryDirectory() as folder:
            chart = Path(folder) / "motion.svg"
            chart.write_text("existing")
            run = subprocess.run([sys.executable, SCRIPT, "--demo", "--out", folder],
                                 cwd=ROOT, capture_output=True)
            self.assertIn(b"Use a new output directory", run.stderr)
            self.assertEqual(chart.read_text(), "existing")
