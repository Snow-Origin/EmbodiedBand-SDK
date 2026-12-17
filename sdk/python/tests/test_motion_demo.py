"""Offline contract for the browser demo and its portable export."""
import json
from base64 import b64decode
from math import sqrt
from statistics import pvariance
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from xml.etree import ElementTree


ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "examples/python/07_motion.py"


class MotionDemo(unittest.TestCase):
    def test_offline_export(self):
        fixture = (ROOT / "examples/motion/synthetic.js").read_text(encoding="utf-8")
        demo = json.loads(fixture.split("const demo = ")[1].rstrip(";\n"))
        rows = [b64decode(row) for row in demo["emg"]]
        self.assertEqual(len(rows), 16)
        self.assertEqual((demo["emgHz"], demo["imuHz"]), (2000, 200))
        self.assertEqual({len(row) for row in rows}, {20000})
        self.assertEqual(len(demo["gyro"]), 2000)
        for i, phase in enumerate(demo["phases"]):
            variances = [pvariance(row[i*5000:(i+1)*5000]) for row in rows]
            gyro = demo["gyro"][i*500:(i+1)*500]
            self.assertEqual(round(sqrt(sum(variances)/16), 3), phase["emg_rms"])
            self.assertEqual(round(sqrt(sum(v*v for v in gyro)/len(gyro)), 3), phase["gyro_rms"])
        for lang, locale in (("zh", "zh-CN"), ("en", "en")):
            with self.subTest(lang=lang), TemporaryDirectory() as folder:
                out = Path(folder)
                subprocess.run([sys.executable, SCRIPT, "--demo", "--lang", lang, "--out", out],
                               cwd=ROOT, check=True, capture_output=True)
                page = (out / "motion.html").read_text(encoding="utf-8")
                self.assertIn(f'<html lang="{locale}">', page)
                self.assertIn('src="data:image/png;base64,', page)
                self.assertIn('src="data:video/webm;base64,', page)
                self.assertNotIn("emgforce-s01.webm", page)
                self.assertIn("function forcePlayer(", page)
                self.assertNotRegex(page, r'<script src=|<link rel="stylesheet"|https?://')
                self.assertIn(fixture, page)
                summary = json.loads((out / "motion.json").read_text())
                self.assertEqual(summary["source"], "synthetic")
                self.assertEqual(demo["phases"], [summary[p] for p in ("rest", "grip", "relax", "rotate")])
                chart = (out / "motion.svg").read_text(encoding="utf-8")
                ElementTree.fromstring(chart)
                asset = ROOT / "docs/assets" / ("en" if lang == "en" else "") / "motion.svg"
                self.assertEqual(asset.read_text(encoding="utf-8"), chart)

    def test_existing_page_is_preserved(self):
        with TemporaryDirectory() as folder:
            page = Path(folder) / "motion.html"
            page.write_text("existing")
            run = subprocess.run([sys.executable, SCRIPT, "--demo", "--out", folder],
                                 cwd=ROOT, capture_output=True)
            self.assertIn(b"Use a new output directory", run.stderr)
            self.assertEqual(page.read_text(), "existing")
