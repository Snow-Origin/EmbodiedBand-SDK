from pathlib import Path
import ast
from base64 import b85decode
from contextlib import nullcontext, redirect_stdout
from io import BytesIO, StringIO
from types import ModuleType
from unittest.mock import Mock, patch
from zipfile import ZipFile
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


def viewer_bundle():
    launcher = ROOT / "tools/viewer/EMGIMUViewer.py"
    tree = ast.parse(launcher.read_text(encoding="utf-8"))
    payload = next(ast.literal_eval(node.value) for node in tree.body
                   if isinstance(node, ast.Assign) and node.targets[0].id == "PAYLOAD")
    return ZipFile(BytesIO(b85decode(payload)))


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

    def test_v168_viewer_bundle(self):
        """Verify the standalone Viewer without requiring Qt or USB on SDK-only CI."""
        with viewer_bundle() as bundle:
            self.assertIsNone(bundle.testzip())
            for path in bundle.namelist():
                self.assertTrue(path.startswith(("tools/host/", "tools/device/qml_flasher/"))
                                and ".." not in path)
                source = bundle.read(path).decode("utf-8")
                if path.endswith(".py"):
                    compile(source, path, "exec")
                self.assertNotRegex(source, r"factory\.workstation|factory\.test|erase_sn_worker|hand_worker|rewrite_hand_fields")
            prefix = "tools/host/qml_viewer/"
            qml = bundle.read(prefix + "Main.qml").decode("utf-8")
            for name in ("transportSelector", "imuTab", "spectrumTab", "recordButton", "openFlasherButton",
                         "dualModeButton", "pairTransportSelector", "pairConnectButton", "pairRecordScope",
                         "pairRecordButton", "leftPlot", "rightPlot"):
                self.assertIn(name, qml)
            self.assertIn(b'self._transport = "wired"', bundle.read(prefix + "backend.py"))
            pair = ast.parse(bundle.read(prefix + "pair.py"))
            modes = next(ast.literal_eval(node.value) for node in pair.body
                         if isinstance(node, ast.Assign) and node.targets[0].id == "PAIR_TRANSPORTS")
            self.assertEqual(modes, ("wired", "udp"))
            self.assertIn(prefix + "wifi_emg.py", bundle.namelist())
            flash = "tools/device/qml_flasher/"
            page = bundle.read(flash + "FlashPage.qml").decode("utf-8")
            for name in ("flashButton", "flashGatewayButton", "selectPackage", "flashProgress"):
                self.assertIn(name, page)
            for name in ("eraseSnButton", "writeLeftIdButton", "writeRightIdButton"):
                self.assertNotIn(name, page)
            for name in ("main.py", "job.py", "flash.py"):
                self.assertIn(flash + name, bundle.namelist())

    def test_flash_preflight(self):
        """Run the bundled writer against a fake ROM and synthetic segments only."""
        path = "tools/device/qml_flasher/flash.py"
        flash = ModuleType("viewer_flash")
        with viewer_bundle() as bundle, patch.dict(sys.modules, {flash.__name__: flash}):
            exec(compile(bundle.read(path), path, "exec"), flash.__dict__)
        mac = "020000000001"
        flash.ports = Mock(return_value={"SIM": mac})
        flash.detect_flash_size = Mock(return_value="8MB")
        for role, chip in (("wristband", 1), ("gateway", 0)):
            with self.subTest(role=role), redirect_stdout(StringIO()):
                images = {offset: str(offset).encode() for offset in flash.SOFW_FILES[role]}
                package = flash.Package(role, role, "test", "1", "", images,
                                        sofw_format=2, package_sha256="expected")
                flash.load_sofw = Mock(return_value={role: package})
                rom = Mock(secure_download_mode=False, IMAGE_CHIP_ID=9)
                rom.get_secure_boot_enabled.return_value = False
                rom.get_flash_encryption_enabled.return_value = False
                rom.get_chip_id.return_value = 9
                rom.read_mac.return_value = bytes.fromhex(mac)
                rom.get_flash_cap.return_value = 1
                stub = rom.run_stub.return_value
                flash.connect = Mock(return_value=nullcontext(rom))

                def check_segments(args, device):
                    self.assertIs(device, stub)
                    for offset, data in images.items():
                        self.assertEqual(Path(args[args.index(hex(offset)) + 1]).read_bytes(), data)

                flash.write_flash = Mock(side_effect=check_segments)

                def burn(digest="expected"):
                    return flash.burn_factory(Path("test.sofw"), "SIM", mac, role, expected_sha256=digest)

                with self.assertRaisesRegex(ValueError, "固件包已变化"):
                    burn("old")
                flash.connect.assert_not_called()
                rom.get_pkg_version.return_value = rom.get_psram_cap.return_value = 1 - chip
                with self.assertRaisesRegex(ValueError, "角色"):
                    burn()
                rom.get_pkg_version.return_value = rom.get_psram_cap.return_value = chip
                stub.read_flash.return_value = bytes(4096)
                with self.assertRaisesRegex(ValueError, "分区表"):
                    burn()
                flash.write_flash.assert_not_called()
                stub.read_flash.return_value = images[0x8000].ljust(4096, b"\xff")
                self.assertIs(burn(), package)
                flash.write_flash.assert_called_once()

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

    def test_english_guides(self):
        def is_english(path):
            return path.name == "README.md" or path.stem.endswith("_EN")

        for doc in source_guides():
            # Agent entry points link to the skill rather than a translated user guide.
            if doc in (ROOT / "AGENTS.md", ROOT / "CLAUDE.md"):
                continue
            if doc.name in ("README.md", "README_ZH.md"):
                english, chinese = "README.md", "README_ZH.md"
            else:
                chinese = doc.stem.removesuffix("_EN") + ".md"
                english = doc.stem.removesuffix("_EN") + "_EN.md"
            body = doc.read_text(encoding="utf-8")
            switch = (f"**English** · [简体中文]({chinese})" if is_english(doc)
                      else f"[English]({english}) · **简体中文**")
            self.assertIn(switch, body, doc)
            for target in re.findall(r"\]\(([^):#]+\.md)(?:#[^)]*)?\)", body.replace(switch, "", 1)):
                if target in {"AGENTS.md", ".agents/skills/embodiedband-sdk/SKILL.md"}:
                    continue  # Both languages use the same agent files.
                self.assertEqual(is_english(Path(target)), is_english(doc), (doc, target))
            if not is_english(doc):
                continue
            for image in re.findall(r"!\[.*?\]\(([^)]+)\)", body):
                if not image.endswith("wearing.png"):
                    self.assertIn("assets/en/", image)

    def test_english_controls(self):
        self.assertIn(b"--lang", self.run_script("tools/viewer/EMGIMUViewer.py", "--help"))
        with TemporaryDirectory() as tmp:
            self.run_script("examples/python/07_motion.py", "--demo", "--lang", "en", "--out", tmp)
            chart = (Path(tmp) / "motion.svg").read_text(encoding="utf-8")
            self.assertIn("Grip", chart)
            self.assertNotRegex(chart, r"[\u4e00-\u9fff]")
