"""Package a committed checkout, build the Python wheel and emit SHA-256 checksums."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import tomllib
from zipfile import ZipFile

from verify_release import verify

ROOT = Path(__file__).resolve().parents[1]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def build(destination, tag=None):
    if git("status", "--porcelain", "--untracked-files=no"):
        raise SystemExit("Commit tracked changes before building a release")
    commit = git("rev-parse", "HEAD")
    with TemporaryDirectory() as folder:
        work = Path(folder)
        archive = work / "source.zip"
        git("archive", "--format=zip", "--prefix=EmbodiedBand-SDK/", "-o", str(archive), commit)
        with ZipFile(archive) as bundle:
            if any(f.lower().endswith((".sofw", ".bin", ".pem", ".device.json"))
                   for f in bundle.namelist()):
                raise SystemExit("Unexpected device data or firmware in source archive")
            bundle.extractall(work)
        base = work / "EmbodiedBand-SDK"
        matrix = json.loads((base/"docs/compatibility.json").read_text(encoding="utf-8"))
        project = tomllib.loads((base/"sdk/python/pyproject.toml").read_text(encoding="utf-8"))["project"]
        version = project["version"]
        if version != matrix["sdk"] or project["requires-python"] != matrix["python"]:
            raise SystemExit("SDK and compatibility matrix disagree")
        if tag and tag != "v" + version:
            raise SystemExit("Tag does not match SDK version")
        if ("## " + version + " ") not in (base/"CHANGELOG.md").read_text(encoding="utf-8"):
            raise SystemExit("Missing changelog entry")
        subprocess.run([sys.executable, "-m", "pip", "wheel", "--no-deps", "--wheel-dir",
                        str(work), str(base/"sdk/python")], check=True)
        wheel, = work.glob("*.whl")
        if not wheel.name.startswith(f"embodiedband-{version}-"):
            raise SystemExit("Unexpected wheel name")
        manifest = work/"manifest.json"
        manifest.write_text(json.dumps(dict(matrix, commit=commit), indent=2), encoding="utf-8")
        source = archive.rename(work/f"EmbodiedBand-SDK-{version}.zip")
        destination.mkdir(parents=True, exist_ok=False)
        with (destination/"SHA256SUMS.txt").open("x", encoding="ascii", newline="\n") as hashes:
            for asset in (source, wheel, manifest):
                shutil.copyfile(asset, destination/asset.name)
                hashes.write(f"{sha256(asset.read_bytes()).hexdigest()}  {asset.name}\n")
    verify(destination, "v" + version, commit)
    print(destination.resolve())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT/"dist"/"release")
    parser.add_argument("--tag", help="Check a v-prefixed release tag against package metadata")
    args = parser.parse_args()
    build(args.out, args.tag)
