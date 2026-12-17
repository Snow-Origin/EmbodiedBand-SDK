"""Build the band and band + Ego SDK ZIPs with the wheel, manifest and SHA-256 list inside."""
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

from verify_release import EDITIONS, manifest_for, verify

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
    with TemporaryDirectory() as folder:
        work = Path(folder)
        archive = work / "source.zip"
        git("archive", "--format=zip", "-o", str(archive), commit)
        base = work / "source"
        with ZipFile(archive) as bundle:
            if any(f.lower().endswith((".sofw", ".bin", ".pem", ".device.json", ".avi", ".mp4", ".mkv", ".mov", ".sqlite3"))
                   for f in bundle.namelist()):
                raise SystemExit("Unexpected device data or firmware in source archive")
            bundle.extractall(base)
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
        outputs = []
        with ZipFile(archive) as source:
            for edition, name in EDITIONS.items():
                prefix = f"{name}-{version}"
                output = work / (prefix + ".zip")
                with ZipFile(output, "w", compression=ZIP_DEFLATED) as bundle:
                    bundle.comment = commit.encode()
                    for path in source.namelist():
                        if path.endswith("/") or (edition == "band" and path.startswith("ego/")):
                            continue
                        data = source.read(path)
                        if path in ("README.md", "README_ZH.md"):
                            lines = data.decode().splitlines()
                            data = "".join(line.removeprefix(f"<!-- {edition} -->") + "\n"
                                           for line in lines if not any(
                                               line.startswith(f"<!-- {other} -->")
                                               for other in EDITIONS if other != edition)).encode()
                        bundle.writestr(f"{prefix}/{path}", data)
                    bundle.writestr(f"{prefix}/sdk/python/dist/{wheel.name}", wheel.read_bytes())
                    manifest = manifest_for(matrix, commit, edition)
                    bundle.writestr(f"{prefix}/manifest.json", json.dumps(manifest, indent=2))
                    hashes = [f"{sha256(bundle.read(n)).hexdigest()}  {n[len(prefix)+1:]}\n"
                              for n in sorted(bundle.namelist())]
                    bundle.writestr(f"{prefix}/SHA256SUMS.txt", "".join(hashes))
                verify(output, "v" + version, commit)
                outputs.append(output)
        destination.mkdir(parents=True, exist_ok=False)
        for output in outputs:
            target = destination / output.name
            shutil.copyfile(output, target)
            print(f"{target.resolve()}  SHA256 {sha256(target.read_bytes()).hexdigest()}")
    verify(destination, "v" + version, commit)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT/"dist"/"release")
    parser.add_argument("--tag", help="Check a v-prefixed release tag against package metadata")
    args = parser.parse_args()
    build(args.out, args.tag)
