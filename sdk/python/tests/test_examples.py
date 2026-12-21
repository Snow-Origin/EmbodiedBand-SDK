from pathlib import Path
from hashlib import sha256
import json
import os
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[3]


def source_guides():
    """Check source guides only, excluding local artifacts and capture reports."""
    for doc in ROOT.rglob("*.md"):
        parts = doc.relative_to(ROOT).parts
        if parts[0] in ("dist", "recordings") or any(p.startswith(".") for p in parts[:-1]):
            continue
        yield doc


class PublicFiles(unittest.TestCase):
    def run_script(self, path, *args):
        return subprocess.check_output([sys.executable, ROOT / path, *args], cwd=ROOT)

    def test_protocol_samples(self):
        self.assertIn(b"across 5 paths", self.run_script("samples/check_protocol.py"))

    def test_example(self):
        self.assertIn(b"EMG 16 / IMU 10", self.run_script("examples/python/01_replay.py"))
        for script in ("02_stream", "03_record", "04_reconnect"):
            self.assertIn(b"--port", self.run_script(f"examples/python/{script}.py", "--help"))

    def test_record(self):
        with TemporaryDirectory() as tmp:
            self.run_script("examples/python/03_record.py", "--replay", "--out", tmp)
            for name in ("emg.csv", "imu.csv"):
                self.assertEqual((Path(tmp) / name).read_text(), (ROOT / "samples" / name).read_text())

    def test_public_viewer_distribution(self):
        matrix = json.loads((ROOT / "docs/compatibility.json").read_text(encoding="utf-8"))
        viewer = ROOT / "tools/viewer"
        exe = viewer / "EMGIMUViewer.exe"
        self.assertEqual(matrix["viewer_executable"], exe.relative_to(ROOT).as_posix())
        self.assertEqual(matrix["viewer_platform"], "windows-x64")
        self.assertEqual({p.name for p in viewer.iterdir() if not p.name.startswith((".", "__"))},
                         {exe.name, "README.md", "README_ZH.md"})
        self.assertEqual(sha256(exe.read_bytes()).hexdigest(), matrix["viewer_sha256"])

    @unittest.skipUnless(sys.platform == "win32", "Windows x64 Viewer")
    def test_standalone_viewer(self):
        exe = ROOT / "tools/viewer/EMGIMUViewer.exe"
        env = {k: v for k, v in os.environ.items()
               if k not in {"PYTHONHOME", "PYTHONPATH", "QT_PLUGIN_PATH", "QML2_IMPORT_PATH"}}
        env.update(QT_QPA_PLATFORM="offscreen", QT_QUICK_BACKEND="software")
        with TemporaryDirectory() as tmp:
            for language in ("en", "zh"):
                subprocess.run([str(exe), "--lang", language, "--selftest"],
                               cwd=tmp, env=env, timeout=120, check=True)

    def test_readme_edition_markers(self):
        # A comment at the start of a line makes the rest of it raw HTML in GFM.
        for name in ("README.md", "README_ZH.md"):
            page = (ROOT / name).read_text(encoding="utf-8")
            for edition in ("band", "ego"):
                marker = f"<!-- {edition} -->"
                self.assertEqual(page.count(marker), 1, name)
                line = next(line for line in page.splitlines() if marker in line)
                self.assertRegex(line, r"^\*\*.+?\*\* .+ <!-- (band|ego) -->$")

    def test_links(self):
        for doc in source_guides():
            for link in re.findall(r"\]\(([^)]+)\)", doc.read_text(encoding="utf-8")):
                if "://" not in link:
                    target = (doc.parent / link.split("#")[0]).resolve()
                    self.assertTrue(target.is_relative_to(ROOT) and target.exists(), (doc, link))

    def test_agent_entry_points(self):
        self.assertIn("@AGENTS.md", (ROOT / "CLAUDE.md").read_text(encoding="utf8"))
        skill = ".agents/skills/embodiedband-sdk/SKILL.md"
        self.assertIn(skill, (ROOT / "AGENTS.md").read_text(encoding="utf8"))
        self.assertTrue((ROOT / skill).is_file())

    def test_guide_languages(self):
        for doc in source_guides():
            # Agent entry points link to the skill rather than a translated user guide.
            if doc in (ROOT / "AGENTS.md", ROOT / "CLAUDE.md"):
                continue
            body = doc.read_text(encoding="utf-8")
            if doc.name in ("README.md", "README_ZH.md"):
                is_english = doc.name == "README.md"
                switch = ("**English** · [简体中文](README_ZH.md)" if is_english
                          else "[English](README.md) · **简体中文**")
                self.assertEqual(body.count(switch), 1, doc)
                self.assertNotIn("\n## 简体中文\n", body, doc)
                sections = [(body.replace(switch, "", 1), is_english)]
            elif doc.parent == ROOT / "docs/protocol":
                self.assertFalse(doc.stem.endswith("_EN"), doc)
                self.assertEqual(body.count("\n## 简体中文\n"), 1, doc)
                english, chinese = body.split("\n## 简体中文\n")
                self.assertIn("[简体中文](#简体中文)", english, doc)
                self.assertIn("[English](#", chinese, doc)
                sections = [(english, True), (chinese, False)]
            else:
                stem = doc.stem.removesuffix("_EN")
                is_english = doc.stem.endswith("_EN")
                switch = (f"**English** · [简体中文]({stem}.md)" if is_english
                          else f"[English]({stem}_EN.md) · **简体中文**")
                self.assertIn(switch, body, doc)
                sections = [(body.replace(switch, "", 1), is_english)]
            for text, is_english in sections:
                for target in re.findall(r"\]\(([^):#]+\.md)(?:#[^)]*)?\)", text):
                    if Path(target).name in {"README.md", "README_ZH.md"}:
                        self.assertEqual(Path(target).name == "README.md", is_english, (doc, target))
                        continue
                    if Path(target).name in {"AGENTS.md", "SKILL.md"}:
                        continue  # Shared by both languages.
                    if (doc.parent / target).resolve().parent != ROOT / "docs/protocol":
                        self.assertEqual(Path(target).stem.endswith("_EN"), is_english, (doc, target))
                if is_english:
                    for image in re.findall(r"!\[.*?\]\(([^)]+)\)", text):
                        if not image.endswith("wearing.png"):
                            self.assertIn("assets/en/", image)

    def test_english_controls(self):
        with TemporaryDirectory() as tmp:
            self.run_script("examples/python/07_motion.py", "--demo", "--lang", "en", "--out", tmp)
            chart = (Path(tmp) / "motion.svg").read_text(encoding="utf-8")
            self.assertIn("Grip", chart)
            self.assertNotRegex(chart, r"[\u4e00-\u9fff]")
