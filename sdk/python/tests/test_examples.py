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
                if path == "tools/host/qml_viewer/wristband.png":
                    self.assertTrue(bundle.read(path).startswith(b"\x89PNG\r\n\x1a\n"))
                    continue
                source = bundle.read(path).decode("utf-8")
                if path.endswith(".py"):
                    compile(source, path, "exec")
                self.assertNotRegex(source, r"factory\.workstation|factory\.test|erase_sn_worker|hand_worker|rewrite_hand_fields")
            prefix = "tools/host/qml_viewer/"
            qml = bundle.read(prefix + "Main.qml").decode("utf-8")
            for name in ("transportSelector", "imuTab", "spectrumTab", "recordButton", "openFlasherButton",
                         "gridButton", "alignButton", "freezeButton", "rmsToggle",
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
            for name in ("otaPanel", "otaBle", "otaWifi", "otaTargets", "otaScan", "otaConfirm",
                         "otaStart", "otaCancel"):
                self.assertIn(f'objectName: "{name}"', page)
            self.assertIn("otaController: viewer", qml)
            self.assertIn(b"packageLoaded.connect(controller.set_ota_package)", bundle.read(prefix + "main.py"))
            for name in ("eraseSnButton", "writeLeftIdButton", "writeRightIdButton"):
                self.assertNotIn(name, page)
            for name in ("main.py", "job.py", "flash.py"):
                self.assertIn(flash + name, bundle.namelist())

    def test_public_viewer_excludes_identity_maintenance(self):
        """Allow read-only identity checks, but keep factory controls out of the distribution."""
        forbidden = re.compile(
            r"erase_?sn|sn_?erase|擦除(?:腕带)?\s*SN|写入[左右]+手\s*ID|"
            r"write(?:Left|Right)Id|rewrite_hand_fields|hand_worker|esp-idf-nvs-partition-gen",
            re.IGNORECASE)
        launcher = (ROOT / "tools/viewer/EMGIMUViewer.py").read_text(encoding="utf-8")
        self.assertNotRegex(launcher, forbidden)
        with viewer_bundle() as bundle:
            for path in bundle.namelist():
                self.assertNotRegex(path, forbidden)
                if not path.endswith(".png"):
                    self.assertNotRegex(bundle.read(path).decode("utf-8"), forbidden)

    def test_viewer_pair_quality_requires_matching_valid_intervals(self):
        import json
        quality = ModuleType("viewer_quality")
        path = "tools/host/qml_viewer/quality.py"
        with viewer_bundle() as bundle:
            exec(compile(bundle.read(path), path, "exec"), quality.__dict__)
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            index = quality.PairIndex(folder)
            for side, windows in (("left", [["ptp", 10, 20], ["ptp", 30, 40]]),
                                  ("right", [["ptp", 15, 25], ["host", 30, 40]])):
                csv = folder / f"emg_{side}.csv"
                report = dict(state="closed", truncated=False, error="", record_drop=0,
                              clock_windows=windows)
                csv.with_suffix(".quality.json").write_text(json.dumps(report), encoding="utf-8")
                self.assertFalse((folder / "pair.quality.json").exists())
                index.closed(csv)
            pair = json.loads((folder / "pair.quality.json").read_text(encoding="utf-8"))
            self.assertEqual(pair["overlap"], [["ptp", 15, 20]])

    def test_viewer_language_and_recording_preferences(self):
        import json
        viewer = ROOT / "tools/viewer"
        self.assertEqual([p.name for p in viewer.glob("EMGIMUViewer*.cmd")], ["EMGIMUViewer.cmd"])
        self.assertNotIn("--lang", (viewer / "EMGIMUViewer.cmd").read_text())
        prefix = "tools/host/qml_viewer/"
        storage = ModuleType("viewer_storage")
        with viewer_bundle() as bundle:
            exec(compile(bundle.read(prefix + "storage.py"), "storage.py", "exec"), storage.__dict__)
            qml = bundle.read(prefix + "Main.qml").decode()
            for code in ("zh", "en"):
                self.assertIn(f'LanguageButton {{ code: "{code}" }}', qml)
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            path = root / "settings.json"
            path.write_text('{"other": 42}')
            settings = storage.StorageSettings(path, root)
            self.assertEqual(settings.language, "zh")
            locked = PermissionError("file busy")
            locked.winerror = 32
            replace = storage.os.replace
            def retry_once(src, dst):
                if swap.call_count == 1:
                    raise locked
                return replace(src, dst)
            with patch.object(storage.os, "replace", side_effect=retry_once) as swap:
                settings.set_language("en")
                self.assertGreaterEqual(swap.call_count, 2)
            settings.set_recording_directory(root)
            restored = storage.StorageSettings(path, root / "default")
            self.assertEqual(restored.language, "en")
            restored.set_language("zh")
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), {
                "language": "zh", "recording_directory": str(root), "other": 42})
            path.write_text('{"language":"unsupported"}')
            self.assertEqual(storage.StorageSettings(path, root).language, "zh")
            path.write_text("damaged")
            with self.assertRaises(OSError):
                storage.StorageSettings(path, root).set_language("en")
            self.assertEqual(path.read_text(), "damaged")

    def test_viewer_ota_verification(self):
        """Check the embedded modules with an in-memory band, without Qt, radios or firmware."""
        package = ModuleType("viewer_test")
        package.__path__ = []
        modules = {package.__name__: package}
        with viewer_bundle() as bundle, patch.dict(sys.modules, modules):
            for name in ("ota_wire", "ota"):
                path = f"tools/host/qml_viewer/{name}.py"
                module = ModuleType(f"viewer_test.{name}")
                module.__package__ = "viewer_test"
                sys.modules[module.__name__] = module
                setattr(package, name, module)
                exec(compile(bundle.read(path), path, "exec"), module.__dict__)
            ota = package.ota
            target = {"address": "020000000001", "ip": "192.0.2.1"}
            app = bytes(range(256))
            role = Mock(role="wristband", sofw_format=2, model="XJ002-V1.68",
                        images={0x20000: app}, build="test", version="test", u8_sha256="a"*64)
            image = ota.image_from_package(role)
            role.role = "gateway"
            with self.assertRaises(ValueError):
                ota.image_from_package(role)
            self.assertEqual(image.data, app)
            ota.transfer = Mock(return_value=target["address"])
            ota.discover = Mock(return_value=[target])
            ota.time = Mock(monotonic=Mock(side_effect=range(120)))

            def reply(ip, frame):
                self.assertEqual(ip, target["ip"])
                self.assertEqual(frame[:5], b"OVQ1\x01")
                self.assertEqual(frame[48:80], app[176:208])
                return b"OVR1\x01\x02" + frame[6:]

            ota._tcp_verify = Mock(side_effect=reply)
            self.assertIn("test", ota.upgrade("udp", target, image, Mock(), Mock()))
            self.assertEqual(ota._tcp_verify.call_count, 1)
            # A lost U8 write acknowledgement must never cause an automatic second write.
            def lost(ip, frame):
                if frame[4] == 2:
                    raise OSError("lost")
                return b"OVR1\x01\x03" + frame[6:]

            ota._tcp_verify = Mock(side_effect=lost)
            with self.assertRaisesRegex(RuntimeError, "请勿重复写入"):
                ota.upgrade("udp", target, image, Mock(), Mock())
            self.assertEqual([call.args[1][4] for call in ota._tcp_verify.call_args_list], [1, 2])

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
        self.assertIn(b"--lang", self.run_script("tools/viewer/EMGIMUViewer.py", "--help"))
        with TemporaryDirectory() as tmp:
            self.run_script("examples/python/07_motion.py", "--demo", "--lang", "en", "--out", tmp)
            chart = (Path(tmp) / "motion.svg").read_text(encoding="utf-8")
            self.assertIn("Grip", chart)
            self.assertNotRegex(chart, r"[\u4e00-\u9fff]")
