"""Check an SDK ZIP or both editions, version consistency and every bundled file."""
import argparse
from email.parser import BytesParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
import tomllib
from xml.etree import ElementTree
from zipfile import ZipFile


def require(condition, message):
    if not condition:
        raise ValueError(message)


EDITIONS = {"band": "EmbodiedBand-SDK", "ego": "EmbodiedBand-Ego-SDK"}


def manifest_for(matrix, commit, edition):
    manifest = dict(matrix, commit=commit, edition=edition)
    manifest["licensing"] = {
        "sdk": "MIT", "license_file": "LICENSE",
        "scope": "Snow Origin SDK source code, examples and accompanying developer documentation",
        "excluded": ["Viewer executable", "firmware", "trademarks", "brand imagery", "videos", "third-party components"],
        "viewer_notices": "docs/Viewer-Third-Party-Notices.txt",
    }
    if edition == "ego":
        manifest["ego"] = {"camera": "UVC", "wrist": "usb", "entry": "python -m ego",
                           "backends": ["uvc", "orbbec"], "orbbec_reference": "2.10.6_202611211506_2cabec04",
                           "orbbec_runtime_included": False,
                           "live_validation": "pending", "physical_sync_accuracy_verified": False}
    return manifest


def verify(path, tag, commit):
    require(re.fullmatch(r"v\d+\.\d+\.\d+", tag), "Expected vMAJOR.MINOR.PATCH")
    require(re.fullmatch(r"[0-9a-f]{40}", commit), "Expected full commit SHA")
    version = tag[1:]
    roots = {f"{prefix}-{version}": edition for edition, prefix in EDITIONS.items()}
    if path.is_dir():
        expected = {path / (root + ".zip") for root in roots}
        require(set(path.iterdir()) == expected, "Expected both SDK ZIPs")
        band, ego = (verify(path / (root + ".zip"), tag, commit) for root in roots)
        require(band == ego, "Common payloads differ between editions")
        return
    root = path.stem
    require(root in roots and path.suffix == ".zip", "Wrong bundle filename")
    edition = roots[root]
    with ZipFile(path) as bundle:
        require(bundle.comment == commit.encode(), "Wrong source revision")
        names = bundle.namelist()
        require(len(names) == len(set(names)), "Duplicate ZIP entry")
        for name in names:
            require(name.startswith(root + "/") and ".." not in PurePosixPath(name).parts
                    and "\\" not in name and not name.lower().endswith(
                        (".zip", ".h264", ".dll", ".lib", ".so", ".dylib")), "Unexpected ZIP entry")
        def read(rel):
            return bundle.read(root + "/" + rel)
        paths = [n[len(root)+1:] for n in names if not n.endswith("/")]
        expected = [f"{sha256(read(n)).hexdigest()}  {n}" for n in sorted(paths) if n != "SHA256SUMS.txt"]
        require(read("SHA256SUMS.txt").decode().splitlines() == expected, "Checksum mismatch")
        matrix = json.loads(read("docs/compatibility.json"))
        require(json.loads(read("manifest.json")) == manifest_for(matrix, commit, edition), "Manifest mismatch")
        extra = {n for n in paths if n.startswith("ego/")}
        if edition == "ego":
            require({"ego/__init__.py", "ego/__main__.py", "ego/README.md",
                     "ego/orbbec.py", "ego/requirements-orbbec.txt", "ego/test_orbbec.py",
                     "ego/requirements.txt", "ego/replay.py", "ego/recover.py",
                     "ego/test_record.py"} <= extra, "Incomplete Ego extension")
        else:
            require(not extra, "Ego components in the band SDK")
        bundle.getinfo(f"{root}/.agents/skills/embodiedband-sdk/SKILL.md")
        require(read("docs/EmbodiedBand-Guide-ZH.pdf").startswith(b"%PDF-"), "Missing wristband PDF")
        for script in ("08_wifi_align.py", "09_ble_mode.py"):
            bundle.getinfo(f"{root}/examples/python/{script}")
        ros = matrix["ros2"]
        require(matrix["transport"] == ros["transport"] == "usb" and
                matrix["python_transports"] == ros["transports"] ==
                ["usb", "ble", "wifi", "ble_dongle", "esp_now"], "Invalid transport matrix")
        require(matrix["viewer_dual_transports"] == matrix["dual_transports"] == ros["dual_transports"] == ["usb", "wifi"],
                "Unsupported dual transport configuration")
        xml = ElementTree.fromstring(read(f"ros2/{ros['package']}/package.xml"))
        project = tomllib.loads(read("sdk/python/pyproject.toml").decode())["project"]
        license_text = read("LICENSE")
        header = [line.strip() for line in license_text.splitlines() if line.strip()][:2]
        require(header == [b"MIT License", b"Copyright (c) 2026 Snow Origin"]
                and project["license"] == xml.findtext("license") == "MIT",
                "Missing or inconsistent SDK license")
        for package in ("sdk/python", "sdk/c", f"ros2/{ros['package']}"):
            require(read(f"{package}/LICENSE") == license_text, f"License mismatch in {package}")
        require(matrix["sdk"] == matrix["c_sdk"]["version"] == ros["version"] ==
                xml.findtext("version") == project["version"] == version, "SDK versions disagree")
        require(f'#define WRIST_SDK_VERSION "{version}"' in read("sdk/c/include/wrist_sdk.h").decode()
                and f"project(wrist_sdk VERSION {version} " in read("sdk/c/CMakeLists.txt").decode(),
                "C SDK version mismatch")
        for lang in ("", "_EN"):
            require(read(f"CHANGELOG{lang}.md").decode().split("## ", 1)[1].startswith(version + " "),
                    "Wrong latest changelog version")
            for guide in ("docs/compatibility", "docs/release"):
                require(version in read(guide + lang + ".md").decode(), "Wrong guide version: " + guide)
        require(not any(re.search(r"^docs/protocol/.*_EN\.md$", path, re.I) for path in paths),
                "Unexpected separate protocol chapter")
        for chapter in ("usb", "wifi", "ble", "gateway", "electrodes", "controls", "data-model"):
            name = f"docs/protocol/{chapter}.md"
            sections = read(name).decode().split("\n## 简体中文\n")
            require(len(sections) == 2 and "[简体中文](#简体中文)" in sections[0]
                    and "[English](#" in sections[1], "Missing bilingual navigation: " + name)
        folders = ["", "docs/", "docs/protocol/", "examples/python/", "ros2/", "samples/",
                   "sdk/", "sdk/c/", "sdk/python/", "tools/viewer/"]
        if edition == "ego":
            folders.append("ego/")
        for folder in folders:
            for filename, switch in (("README.md", "**English** · [简体中文](README_ZH.md)"),
                                     ("README_ZH.md", "[English](README.md) · **简体中文**")):
                name = folder + filename
                page = read(name).decode()
                require(switch in page and "\n## 简体中文\n" not in page,
                        "Wrong README language navigation: " + name)
                if folder in ("", "sdk/", "sdk/c/"):
                    require(version in page, "Wrong guide version: " + name)
                if not folder:
                    require(all(f"<!-- {key} -->" not in page for key in EDITIONS),
                            "Unprocessed edition marker: " + name)
                    require(("](ego/README" in page) == (edition == "ego"), "Wrong edition guide")
                    download = page.find("/EmbodiedBand-SDK/releases")
                    logo = page.find('src="docs/assets/snow-origin-on-black.svg"')
                    photo = page.find("](docs/assets/wearing.png)")
                    require(0 <= logo < page.find("# ") < download < photo,
                            "Expected SDK logo, title, download and product image: " + name)
        bundle.getinfo(f"{root}/docs/assets/snow-origin-on-black.svg")
        bundle.getinfo(f"{root}/docs/assets/wearing.png")
        viewer = "tools/viewer/EMGIMUViewer.exe"
        require(matrix["viewer_executable"] == viewer and matrix["viewer_platform"] == "windows-x64",
                "Expected standalone Windows x64 Viewer")
        require({n for n in paths if n.startswith("tools/viewer/")} ==
                {viewer, "tools/viewer/README.md", "tools/viewer/README_ZH.md"},
                "Only the Viewer EXE and its two guides may be shipped")
        exe = read(viewer)
        offset = int.from_bytes(exe[60:64], "little")
        require(exe.startswith(b"MZ") and exe[offset:offset+6] == b"PE\0\0\x64\x86"
                and sha256(exe).hexdigest() == matrix["viewer_sha256"],
                "Viewer binary or checksum mismatch")
        for file in ("sdk/c/examples/replay.c", "sdk/c/examples/capture.c",
                     "sdk/c/src/v168.c", "sdk/c/tests/vectors.h", "samples/session-01.hex",
                     "samples/protocol.json", "samples/check_protocol.py", "docs/Viewer-Third-Party-Notices.txt"):
            bundle.getinfo(f"{root}/{file}")
        wheel = f"sdk/python/dist/embodiedband-{version}-py3-none-any.whl"
        require([n for n in paths if n.endswith(".whl")] == [wheel], "Unexpected wheel")
        with ZipFile(BytesIO(read(wheel))) as package:
            meta = BytesParser().parsebytes(package.read(f"embodiedband-{version}.dist-info/METADATA"))
            require(meta["Version"] == version and meta["Name"] == "embodiedband", "Wheel metadata mismatch")
            require(meta["License-Expression"] == "MIT" and "LICENSE" in meta.get_all("License-File", [])
                    and package.read(f"embodiedband-{version}.dist-info/licenses/LICENSE").splitlines()
                    == license_text.splitlines(), "Wheel must include the SDK MIT license")
            for module in ("v168", "pair", "_radio", "_gateway", "_wifi", "_wifi_replay", "clock", "_ble"):
                package.getinfo(f"embodiedband/{module}.py")
            require("ble" in meta.get_all("Provides-Extra", []), "Missing BLE extra")
            require(package.testzip() is None, "Corrupt wheel")
            require("opencv" not in str(meta).lower(), "Camera dependency in shared wheel")
        return [h for h in expected if h.split("  ", 1)[1] not in
                {"manifest.json", "README.md", "README_ZH.md"} | extra]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--commit", required=True)
    args = parser.parse_args()
    verify(args.path, args.tag, args.commit)
    print(f"Verified {args.tag} at {args.commit}")
