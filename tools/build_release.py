"""Build one versioned SDK ZIP with the wheel, manifest and SHA-256 list inside."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import tomllib
from zipfile import ZIP_DEFLATED, ZipFile

from verify_release import verify

ROOT = Path(__file__).resolve().parents[1]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def build(destination, tag=None):
    if git("status", "--porcelain", "--untracked-files=no"):
        raise SystemExit("Commit tracked changes before building a release")
    commit = git("rev-parse", "HEAD")
    version = json.loads(git("show", f"{commit}:docs/compatibility.json"))["sdk"]
    if tag and tag != "v" + version:
        raise SystemExit("Tag does not match SDK version")
    prefix = f"EmbodiedBand-SDK-{version}"
    with TemporaryDirectory() as folder:
        work = Path(folder)
        archive = work / f"{prefix}.zip"
        git("archive", "--format=zip", f"--prefix={prefix}/", "-o", str(archive), commit)
        with ZipFile(archive) as bundle:
            if any(f.lower().endswith((".sofw", ".bin", ".pem", ".device.json"))
                   for f in bundle.namelist()):
                raise SystemExit("Unexpected device data or firmware in source archive")
            bundle.extractall(work)
        base = work / prefix
        matrix = json.loads((base/"docs/compatibility.json").read_text(encoding="utf-8"))
        project = tomllib.loads((base/"sdk/python/pyproject.toml").read_text(encoding="utf-8"))["project"]
        if version != project["version"] or project["requires-python"] != matrix["python"]:
            raise SystemExit("SDK and compatibility matrix disagree")
        if ("## " + version + " ") not in (base/"CHANGELOG.md").read_text(encoding="utf-8"):
            raise SystemExit("Missing changelog entry")
        subprocess.run([sys.executable, "-m", "pip", "wheel", "--no-deps", "--wheel-dir",
                        str(work), str(base/"sdk/python")], check=True)
        wheel, = work.glob("*.whl")
        if not wheel.name.startswith(f"embodiedband-{version}-"):
            raise SystemExit("Unexpected wheel name")
        with ZipFile(archive, "a", compression=ZIP_DEFLATED) as bundle:
            bundle.writestr(f"{prefix}/sdk/python/dist/{wheel.name}", wheel.read_bytes())
            bundle.writestr(f"{prefix}/manifest.json", json.dumps(dict(matrix, commit=commit), indent=2))
            hashes = [f"{sha256(bundle.read(name)).hexdigest()}  {name[len(prefix)+1:]}\n"
                      for name in sorted(bundle.namelist()) if not name.endswith("/")]
            bundle.writestr(f"{prefix}/SHA256SUMS.txt", "".join(hashes))
        verify(archive, "v" + version, commit)
        destination.mkdir(parents=True, exist_ok=False)
        output = destination / archive.name
        shutil.copyfile(archive, output)
    verify(destination, "v" + version, commit)
    print(f"{output.resolve()}  SHA256 {sha256(output.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT/"dist"/"release")
    parser.add_argument("--tag", help="Check a v-prefixed release tag against package metadata")
    args = parser.parse_args()
    build(args.out, args.tag)
