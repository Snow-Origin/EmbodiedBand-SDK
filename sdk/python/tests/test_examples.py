from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[3]


class PublicFiles(unittest.TestCase):
    def run_script(self, path, *args):
        return subprocess.check_output([sys.executable, ROOT / path, *args], cwd=ROOT)

    def test_example(self):
        self.assertIn(b"EMG 16 / IMU 10", self.run_script("examples/python/01_replay.py"))
        for script in ("02_stream", "03_record", "04_reconnect"):
            self.assertIn(b"--port", self.run_script(f"examples/python/{script}.py", "--help"))

    def test_record(self):
        with TemporaryDirectory() as tmp:
            self.run_script("examples/python/03_record.py", "--replay", "--out", tmp)
            for name in ("emg.csv", "imu.csv"):
                self.assertEqual((Path(tmp) / name).read_text(), (ROOT / "samples" / name).read_text())

    def test_viewer(self):
        self.assertIn(b"1024 / 410", self.run_script("tools/viewer/viewer.py", "--check"))

    def test_links(self):
        for doc in ROOT.rglob("*.md"):
            if any(p.startswith(".") for p in doc.relative_to(ROOT).parts[:-1]):
                continue
            for link in re.findall(r"\]\(([^)]+)\)", doc.read_text(encoding="utf-8")):
                if "://" not in link:
                    target = (doc.parent / link.split("#")[0]).resolve()
                    self.assertTrue(target.is_relative_to(ROOT) and target.exists(), (doc, link))
