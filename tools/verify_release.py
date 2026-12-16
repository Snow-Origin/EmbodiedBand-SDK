"""Check SDK release contents against a trusted commit and version before upload."""
import argparse
from email.parser import BytesParser
from hashlib import sha256
import json
from pathlib import Path
import re
from xml.etree import ElementTree
from zipfile import ZipFile


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(directory, tag, commit):
    require(re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+(?:a[0-9]+)?", tag), "Invalid tag")
    require(re.fullmatch(r"[0-9a-f]{40}", commit), "Expected full commit SHA")
    version = tag[1:]
    source = directory / f"EmbodiedBand-SDK-{version}.zip"
    wheel = directory / f"embodiedband-{version}-py3-none-any.whl"
    manifest = directory / "manifest.json"
    sums = directory / "SHA256SUMS.txt"
    assets = (source, wheel, manifest)
    require(set(directory.iterdir()) == {*assets, sums}, "Missing or unexpected release asset")
    expected = [f"{sha256(f.read_bytes()).hexdigest()}  {f.name}" for f in assets]
    require(sorted(sums.read_text(encoding="ascii").splitlines()) == sorted(expected), "Checksum mismatch")
    matrix = json.loads(manifest.read_bytes())
    require(matrix.pop("commit") == commit and matrix["sdk"] == version, "Wrong manifest revision")
    with ZipFile(source) as bundle:
        require(bundle.comment == commit.encode(), "Wrong source revision")
        base = "EmbodiedBand-SDK/"
        require(json.loads(bundle.read(base + "docs/compatibility.json")) == matrix, "Matrix mismatch")
        for lang in ("", "_EN"):
            changes = bundle.read(base + f"CHANGELOG{lang}.md").decode()
            require(f"## {version} " in changes, "Missing changelog entry")
            require(version in bundle.read(base + f"README{lang}.md").decode(), "Wrong README version")
            for guide in ("ros2/README", "docs/protocol/electrodes", "docs/release"):
                bundle.getinfo(base + guide + lang + ".md")
        ros = matrix["ros2"]
        package = ElementTree.fromstring(bundle.read(base + f"ros2/{ros['package']}/package.xml"))
        require(package.findtext("version") == ros["version"], "ROS package version mismatch")
        require(bundle.testzip() is None, "Corrupt source ZIP")
    with ZipFile(wheel) as bundle:
        meta = BytesParser().parsebytes(bundle.read(f"embodiedband-{version}.dist-info/METADATA"))
        require(meta["Version"] == version and meta["Name"] == "embodiedband", "Wrong wheel metadata")
        bundle.getinfo("embodiedband/v168.py")
        require(bundle.testzip() is None, "Corrupt wheel")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--commit", required=True)
    args = parser.parse_args()
    verify(args.directory, args.tag, args.commit)
    print(f"Verified {args.tag} at {args.commit}")
