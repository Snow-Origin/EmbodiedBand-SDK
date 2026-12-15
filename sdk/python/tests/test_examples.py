from pathlib import Path
import ast
from base64 import b85decode
from io import BytesIO
from zipfile import ZipFile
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

    def test_v168_viewer_bundle(self):
        """Verify the standalone Viewer without requiring Qt or USB on SDK-only CI."""
        launcher = ROOT / "tools/viewer/EMGIMUViewer.py"
        tree = ast.parse(launcher.read_text(encoding="utf-8"))
        payload = next(ast.literal_eval(node.value) for node in tree.body
                       if isinstance(node, ast.Assign) and node.targets[0].id == "PAYLOAD")
        with ZipFile(BytesIO(b85decode(payload))) as bundle:
            self.assertIsNone(bundle.testzip())
            for path in bundle.namelist():
                self.assertTrue(path.startswith("tools/host/") and ".." not in path)
                source = bundle.read(path).decode("utf-8")
                if path.endswith(".py"):
                    compile(source, path, "exec")
                self.assertNotRegex(source, r"qml_flasher|factory\.workstation|factory\.test|esptool")
            prefix = "tools/host/qml_viewer/"
            qml = bundle.read(prefix + "Main.qml").decode("utf-8")
            self.assertNotIn("openFlasherButton", qml)
            for name in ("transportSelector", "imuTab", "spectrumTab", "recordButton"):
                self.assertIn(name, qml)
            self.assertIn(b'self._transport = "wired"', bundle.read(prefix + "backend.py"))

    def test_links(self):
        for doc in ROOT.rglob("*.md"):
            if any(p.startswith(".") for p in doc.relative_to(ROOT).parts[:-1]):
                continue
            for link in re.findall(r"\]\(([^)]+)\)", doc.read_text(encoding="utf-8")):
                if "://" not in link:
                    target = (doc.parent / link.split("#")[0]).resolve()
                    self.assertTrue(target.is_relative_to(ROOT) and target.exists(), (doc, link))
