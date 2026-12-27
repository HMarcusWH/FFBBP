"""Assemble the corrected owner review bundle without publishing a release."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "verification/maintenance"))
import ffbbp_maintenance as backend

BUNDLE = "FFBBP_DEV62_rc3_Research_Candidate.zip"
STUDIES = ("probe", "forecast", "conditioning", "bridge", "clock", "interval")
FILES = (
    "USER_MANUAL.md", "CITATION.cff", "CHANGELOG.md", "THIRD_PARTY_NOTICES.md",
    "governance/PUBLICATION_SCOPE.md", "verification/maintenance/source.json",
    "verification/maintenance/dev62-rc2.json",
    "release/current/edition.json", "release/current/README.md",
    "docs/manual/guide_walkthrough.py", "docs/manual/guide_walkthrough.txt",
    "docs/manual/check_commands.py", "docs/INSTALL.md", "docs/QUICKSTART.md",
    "docs/API.md", "docs/OWN_DATA.md",
    *(f"runtime/requirements-{name}.txt" for name in ("build", "replay", "extended")),
    *(f"paper/current/{name}" for name in (
        "README.md", "FFBBP.pdf", "FFBBP.tex", "figures.py", "coordinates.tex",
        "paper_clock_protocol.json", "reproduce.py", "census.json", "paired.json", "regenerated.json")),
    *(f"paper/current/paper_{name}_check.{ext}" for name in STUDIES for ext in ("py", "tsv")),
)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def require(test, message):
    if not test:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def validate(files):
    record = json.loads(files["release/current/edition.json"])
    lock = json.loads(files["verification/maintenance/source.json"])
    for key in ("release_authorized", "redistribution_approved", "independent_acceptance",
                "operational_authority"):
        require(record[key] is False, f"Unexpected decision for {key}")
    require(record["project_license"] is None and record["edition"] == "DEV62-rc.3",
            "Review the edition and rights")
    require(record["paper_sha256"] == digest(files["paper/current/FFBBP.pdf"]), "PDF differs")
    runtime = record["runtime"]
    for key in ("source_files", "source_sha256", "version"):
        require(runtime[key] == lock[key], f"Wrong source {key}")
    historical = files["verification/maintenance/dev62-rc2.json"]
    require(digest(historical) == "09a0c420cb274d606dc571843370cb52411686ff8f3525fbf982d7eaf3543608",
            "The archived source manifest changed")
    paper = json.loads(historical)
    require(paper["source_sha256"] == record["paper_source_sha256"] ==
            "b68323e3afd93cc83f5f4561f616be097ad6926e1271cc63b4b22a6561743338",
            "The historical studies must identify the original corrected source")
    census = json.loads(files["paper/current/census.json"])
    require(census["source"] == paper["source_sha256"] and census["transferred_passes"] == 0,
            "Census provenance changed")
    require(sum(census["primary_disposition"].values()) == 8028, "Historical identity count changed")
    for study in ("paired", "regenerated"):
        data = json.loads(files[f"paper/current/{study}.json"])
        require(data["source_sha256"] == paper["source_sha256"], f"Wrong source for {study}")
    return runtime


def packages(tmp, runtime):
    wheel = tmp / backend.build_wheel(str(tmp))
    sdist = tmp / backend.build_sdist(str(tmp))
    for path, key in [(wheel, "wheel_sha256"), (sdist, "sdist_sha256")]:
        require(digest(path.read_bytes()) == runtime[key], f"Distribution differs at {path.name}")
    rebuilt = tmp / "rebuilt"
    subprocess.run([sys.executable, "-I", "-B", "-m", "pip", "wheel", "--no-build-isolation",
                    "--no-index", "--no-deps", "--no-cache-dir", "--wheel-dir", rebuilt, sdist],
                   check=True, cwd=tmp)
    other, = rebuilt.glob("*.whl")
    require(wheel.name == other.name and wheel.read_bytes() == other.read_bytes(),
            "Wheel rebuilt from source differs")
    return {f"dist/{p.name}": p.read_bytes() for p in (wheel, sdist)}


def assemble(out):
    require(sys.version_info[:3] == (3, 12, 16), "Use CPython 3.12.16")
    require(not out.is_relative_to(ROOT), "Select an output directory outside this checkout")
    require(not git("status", "--porcelain", "--untracked-files=no"), "Use a clean commit")
    revision = git("rev-parse", "HEAD")
    files = {name: (ROOT / name).read_bytes() for name in FILES}
    runtime = validate(files)
    os.umask(0o022)
    with tempfile.TemporaryDirectory() as work:
        files.update(packages(Path(work), runtime))
    files["START_HERE.md"] = (
        "# FFBBP DEV62-rc.3\n\nOwner review copy. Existing rights reserved. "
        "No redistribution approval or project-wide license grant.\n\n"
        "Read [the paper](paper/current/FFBBP.pdf) and [the manual](USER_MANUAL.md). "
        "The dist folder contains the corrected Python wheel and source distribution. "
        "The [build notes](release/current/README.md) identify their checksums and scope.\n\n"
        f"Use the [complete checkout](https://github.com/HMarcusWH/FFBBP/tree/{revision}) "
        "for the examples, relative links outside this selection and all reproduction commands. "
        "Run `sha256sum -c SHA256SUMS` in the extracted folder to verify file integrity.\n"
    ).encode()
    files["SHA256SUMS"] = "".join(f"{digest(files[k])}  {k}\n" for k in sorted(files)).encode()
    out.mkdir(parents=True, exist_ok=True)
    target = out / BUNDLE
    with ZipFile(target, "x") as archive:
        for name in sorted(files):
            info = ZipInfo(name, (2026, 12, 15, 0, 0, 0))
            info.external_attr = 0o100644 << 16
            archive.writestr(info, files[name])
    with ZipFile(target) as archive:
        require(archive.namelist() == sorted(files), "Unexpected archive entries")
        for name, raw in files.items():
            require(archive.read(name) == raw, f"Archive mismatch at {name}")
    print(f"Verified {len(files)} entries and the source rebuild for {revision}")
    print(f"{digest(target.read_bytes())}  {target.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    assemble(args.out.resolve())
