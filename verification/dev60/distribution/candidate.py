"""Reproduce the DEV60 candidate outside the archived source and probe its actual wheel."""
from __future__ import annotations

import argparse
import ast
from importlib import metadata
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile

from packaging.utils import canonicalize_name, parse_wheel_filename

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
RUNTIME = REPO / "runtime"
SOURCE = RUNTIME / "source"
ADDITIONS = HERE.parent / "runtime"
LOCK = HERE / "source.json"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "verification/diagnostics"))
import dev54_distribution as dist
import dev59_source as owner
import archive_review
from dev54_distribution import canonical, sha
from dev54_regression import inventory

BASE = "a9169892186d49c8b33961d545a91a01411db3f0ffc982aacf96d97403cad5c6"
PARENT_VERSION = "2.0.0.post2.dev54+build20261213"
VERSION = "2.0.0.post2.dev60+build20261215.2"
VERSION_FILES = ("ffbbp/__init__.py", "pyproject.toml")
NATIVE = RUNTIME / "requirements-native-dev54.txt"
REPLAY = RUNTIME / "requirements-replay.txt"
BUILD = RUNTIME / "requirements-build.txt"
EXTENDED = RUNTIME / "requirements-extended.txt"
LOCK_FILES = (REPLAY, BUILD, EXTENDED, NATIVE)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return sha(path.read_bytes())


def overlay_files(folder):
    require(folder.is_dir() and not folder.is_symlink(), "invalid overlay root")
    files = inventory(folder)
    for name in files:
        require(re.fullmatch(r"ffbbp/dev60_[a-z][a-z0-9_]*\.py", name), "unexpected overlay: " + name)
    return files


def version_bytes(content):
    require(content.count(PARENT_VERSION.encode()) == 1, "unexpected version marker")
    return content.replace(PARENT_VERSION.encode(), VERSION.encode())


def contract():
    require(owner.check_current()["source_sha256"] == BASE, "unexpected DEV59 base")
    parent = json.loads(owner.CURRENT.read_bytes())
    additions = overlay_files(ADDITIONS)
    require(not additions.keys() & parent.keys(), "overlay collision")
    staged = parent | additions
    for name in VERSION_FILES:
        staged[name] = sha(version_bytes((SOURCE / name).read_bytes()))
    return {
        "schema": "FFBBP_DEV60_STAGED_SOURCE_V1",
        "base_commit": "8956cf23ae56b24b894878fe6eea4ec79a6058d7",
        "base_source_sha256": BASE, "base_count": len(parent),
        "version": VERSION, "version_only": {n: staged[n] for n in VERSION_FILES},
        "additions": additions, "source_files": len(staged),
        "source_sha256": sha(canonical(staged)),
        "dependency_locks": {p.name: digest(p) for p in LOCK_FILES},
        "release_authorized": False, "independent_acceptance": False,
    }


def materialize(stage, spec):
    require(canonical(spec) == LOCK.read_bytes(), "frozen source contract mismatch")
    shutil.copytree(SOURCE, stage, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    for name in spec["additions"]:
        with (stage / name).open("xb") as target:
            target.write((ADDITIONS / name).read_bytes())
    for name in VERSION_FILES:
        path = stage / name
        path.write_bytes(version_bytes(path.read_bytes()))
    require(sha(canonical(inventory(stage))) == spec["source_sha256"], "staged source drift")


def native_profile(path):
    """Parse the isolated native lock without installing any workers."""
    rows = {}
    for line in path.read_text().splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        pin, sep, checksum = line.partition(" --hash=sha256:")
        require(sep and re.fullmatch("[0-9a-f]{64}", checksum), "missing native digest")
        if " @ " in pin:
            name, url = pin.split(" @ ")
            location = urlsplit(url)
            require(location.scheme == "https", "unapproved wheel scheme")
            file = unquote(Path(location.path).name)
            parsed, version, _, tags = parse_wheel_filename(file)
            require(canonicalize_name(name) == parsed, "native URL package mismatch")
            row = {"version": str(version), "filename": file, "tags": sorted(map(str, tags))}
        else:
            require(re.fullmatch(r"[a-z0-9-]+==[A-Za-z0-9_.+!]+", pin), "unlocked dependency")
            name, version = pin.split("==")
            row = {"version": version}
        name = canonicalize_name(name)
        require(name not in rows, "duplicate native pin")
        rows[name] = dict(row, sha256=checksum)
    require(rows, "empty native profile")
    return rows


def surface(wheel):
    """Inventory static import sites. Dynamic loading needs separate provider review."""
    with ZipFile(wheel) as z:
        internal = {p.split("/")[0] for p in z.namelist()}
        sites = {}
        for file in sorted(p for p in z.namelist() if p.endswith(".py")):
            for n in ast.walk(ast.parse(z.read(file), filename=file)):
                names = []
                if isinstance(n, ast.Import):
                    names = [a.name for a in n.names]
                elif isinstance(n, ast.ImportFrom) and not n.level and n.module:
                    names = [n.module]
                for name in names:
                    root = name.split(".")[0]
                    if root not in internal and root not in sys.stdlib_module_names:
                        sites.setdefault(root, []).append([file, n.lineno])
    return sites


def notices(versions):
    result = {}
    for name, version in versions.items():
        package = metadata.distribution(name)
        require(package.version == version, "notice version mismatch")
        texts = {str(f): digest(package.locate_file(f)) for f in package.files
                 if re.search(r"licen[cs]e|copyright|notice|copying|authors", f.name, re.I)
                 and f.suffix not in {".py", ".pyc"}}
        result[name] = {
            "version": version, "notice_candidates_sha256": texts,
            "license_expression": package.metadata.get("License-Expression"),
            "declared_license_files": package.metadata.get_all("License-File", []),
            "metadata_declaration_sha256": sha((package.metadata.get("License") or "").encode()),
            "review": "UNREVIEWED_ARTIFACT_METADATA", "redistribution_approved": False,
        }
    return result


def check_wheelhouse(folder, pins):
    observed = {}
    for file in sorted(folder.iterdir()):
        require(file.is_file() and not file.is_symlink(), "unexpected wheel input")
        name, version, _, _ = parse_wheel_filename(file.name)
        require(name not in observed and pins.get(name) == str(version), "unmatched dependency wheel")
        observed[name] = {"filename": file.name, "version": str(version), "sha256": digest(file)}
    require(observed.keys() == pins.keys(), "incomplete wheelhouse")
    return observed


def clean_install(scratch, wheel, pins, out, smoke):
    """Download only pinned artifacts into disposable storage, then disconnect pip."""
    house = scratch / "wheels"
    house.mkdir()
    lock = out / "runtime-only.txt"
    subprocess.run([sys.executable, "-I", "-B", "-m", "pip", "download", "--no-cache-dir",
                    "--only-binary=:all:", "--no-deps", "-r", str(lock), "-d", str(house)],
                   cwd=scratch, check=True, timeout=600)
    files = check_wheelhouse(house, pins)
    hashed = out / "runtime-only-hashed.txt"
    hashed.write_text("".join(f"{n}=={pins[n]} --hash=sha256:{files[n]['sha256']}\n"
                              for n in sorted(pins)))
    env = scratch / "cold"
    smoke.run(scratch, sys.executable, "-I", "-B", "-m", "venv", "--without-pip", env)
    interpreter = env / "bin/python"
    pip = (sys.executable, "-I", "-B", "-m", "pip", "--python", interpreter)
    smoke.run(scratch, *pip, "install", "--no-index", "--no-cache-dir", "--no-compile",
              "--find-links", house, "--require-hashes", "-r", hashed)
    smoke.run(scratch, *pip, "install", "--no-index", "--no-deps", "--no-compile", wheel)
    smoke.run(scratch, *pip, "check")
    report = json.loads(smoke.run(scratch, interpreter, "-I", "-B", "-c", smoke.PROBE))
    for command in ("ffbbp", "ffbbp-journal"):
        smoke.run(scratch, env / "bin" / command, "--help")
    report.update(install="OFFLINE_AFTER_ONLINE_ACQUISITION", acquired=files,
                  dependency_lock_sha256=digest(hashed), wheel_sha256=digest(wheel),
                  upstream_hashes_independently_authenticated=False)
    return report


# Run from the new environment without making the checkout importable.
PROBE = """
from importlib import import_module, metadata
from pathlib import Path
import hashlib, json, sys
dist = metadata.distribution('ffbbp-runtime')
expected = json.loads(Path(sys.argv[1]).read_bytes())
for name, digest in expected['additions'].items():
    member = import_module(name[:-3].replace('/', '.'))
    path = Path(member.__file__).resolve()
    if not path.is_relative_to(Path(sys.prefix).resolve()) or path != dist.locate_file(name).resolve():
        raise ValueError('import outside fresh installation')
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError('wrong installed member')
if dist.version != expected['version']:
    raise ValueError('wrong installed version')
from ffbbp.dev60_joint import joint_history_inference
from ffbbp.dev60_performance import polynomial_moments
history = joint_history_inference({
    "schema": "FFBBP_DEV59_FINITE_HISTORY_V1",
    "target": {"model": "cold", "history": "single"},
    "states": [{"label": "empty", "cardinality": 0}, {"label": "one", "cardinality": 1}],
    "initial": {"target_lower": [1, 2], "target_upper": [1, 2], "approximate_weights": [1, 2]},
    "precision_bits": 32, "epochs": [{"name": "first", "transition": None,
        "observation": {"kind": "missing"}, "prune": None, "events": []}]}, beam_width=1)
moment = polynomial_moments({
    "schema": "FFBBP_DEV59_ADAPTIVE_POLYNOMIAL_V1",
    "target": {"model": "cold", "observation": "affine"},
    "domain": [0, 1], "density": [1], "likelihood": [1, 2],
    "observables": [{"name": "x", "coefficients": [0, 1]}],
    "budget": {"max_cells": 1, "max_evaluations": 1, "max_depth": 0,
               "initial_precision_bits": 8, "max_precision_bits": 64,
               "bisection_steps": 1, "tolerance": "1/20"}, "strategy": "uniform"})
if (history["joint_tv_upper"] != "1/3" or history["omitted_target_probability_interval"] != ["1/3"]*2
        or moment["results"][0]["exact"] != "7/12" or not moment["tolerance_met"]
        or any(r["release_authorized"] or r["scientific_qualification"] for r in (history, moment))):
    raise ValueError("installed numerical witness or scope mismatch")
from tempfile import TemporaryDirectory
from ffbbp.dev60_hgco import commit_checkpoint, verify_checkpoint
from ffbbp.n30_durable_replay import RevisionJournal
from ffbbp_research_reference.n29_independent_generator import generate
with TemporaryDirectory() as work:
    journal = RevisionJournal.initialize(Path(work) / "journal", generate(index=0, seed=5)[0])
    token = journal.snapshot()[1]
    checkpoint = commit_checkpoint(journal, token)
    if verify_checkpoint(journal, token, checkpoint) is not True:
        raise ValueError("installed HGCO checkpoint failed replay")
print(json.dumps({"imports": sorted(expected["additions"]), "joint": history, "moment": moment,
                  "hgco_replayed": True, "hgco_synthetic_case": token["case_sha256"]}))
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--print-source", action="store_true", help="print a proposed review lock only")
    mode.add_argument("--out", type=Path)
    parser.add_argument("--schema-dir", type=Path, help="directory with the three pinned CycloneDX schemas")
    parser.add_argument("--verify-extra", action="store_true", help="also inventory installed verify tools")
    parser.add_argument("--fetch-wheels", action="store_true", help="download locked wheels for a second offline install")
    args = parser.parse_args()
    spec = contract()
    if args.print_source:
        sys.stdout.buffer.write(canonical(spec))
        return
    require(args.schema_dir, "pinned schemas required for distribution evidence")
    out = args.out.resolve()
    require(not out.exists() and not out.is_relative_to(REPO), "choose a new path outside checkout")
    out.mkdir(parents=True, mode=0o700)
    sys.path.insert(0, str(SOURCE / "scripts"))
    import check_wheel as smoke
    installed = smoke.dependencies()
    pins = {k: v.version for k, v in installed.items()}
    full = dist.lock_versions([REPLAY, EXTENDED, BUILD])
    build = dist.lock_versions([BUILD])
    require(all(metadata.version(k) == v for k, v in build.items()), "builder version mismatch")
    selected = full if args.verify_extra else pins | build
    native = native_profile(NATIVE)
    for name, mapping in (("runtime-only.txt", pins), ("selected.txt", selected)):
        (out / name).write_bytes("".join(f"{k}=={v}\n" for k, v in sorted(mapping.items())).encode())
    with tempfile.TemporaryDirectory(prefix="ffbbp-dev60-") as tmp:
        stage = Path(tmp) / "runtime"
        materialize(stage, spec)
        result = dist.check_build(stage, out)
        wheel, = (out / "0").glob("*.whl")
        require(result["source_sha256"] == spec["source_sha256"], "build saw other source")
        sbom = dist.sbom(stage, wheel, [out / "selected.txt"], out,
                         ("verify",) if args.verify_extra else (), args.schema_dir)
        require(sbom["schema_validated"] and sbom["wheel_sha256"] == result["wheel_sha256"],
                "unvalidated or mismatched SBOM")
        profiles = {
            "runtime": pins, "build": build, "replay_build_verify": full,
            "project": tomllib.loads((stage / "pyproject.toml").read_text())["project"],
            "native_separate_unexecuted_here": native,
            "conflicting_pins_if_merged": {n: [v, native[n]["version"]] for n, v in full.items()
                                           if n in native and v != native[n]["version"]},
            "wheel_static_imports": surface(wheel),
            "installed_profiles_audited_for_notices": sorted(selected),
            "optional_profiles_qualified": False,
        }
        sdist, = (out / "0").glob("*.tar.gz")
        records = {"profiles.json": profiles, "notices.json": notices(selected),
                   "archive-review.json": archive_review.review(stage, wheel, sdist)}
        # Feed the exact reproducible wheel to the legacy CLI + checkpoint probes.
        records["installed.json"] = smoke.smoke(Path(tmp), wheel, installed)
        require(records["installed.json"]["wheel_sha256"] == result["wheel_sha256"],
                "installed wheel differs from reproducible build")
        observed = json.loads(smoke.run(Path(tmp) / "empty", Path(tmp) / "env/bin/python",
                                        "-I", "-B", "-c", PROBE, LOCK))
        require(observed["imports"] == sorted(spec["additions"]), "missing installed addition")
        records["installed-witnesses.json"] = observed
        if args.fetch_wheels:
            records["cold.json"] = clean_install(Path(tmp), wheel, pins, out, smoke)
            fresh = smoke.run(Path(tmp), Path(tmp) / "cold/bin/python", "-I", "-B", "-c", PROBE, LOCK)
            require(json.loads(fresh) == observed, "fresh and staged installation disagreement")
        require(digest(wheel) == result["wheel_sha256"] and digest(sdist) == result["sdist_sha256"]
                and contract() == spec,
                "wheel or source changed during validation")
        for name, record in records.items():
            (out / name).write_bytes(canonical(record))
    summary = {
        "schema": "FFBBP_DEV60_PACKAGE_V1", "source": spec,
        "build": {k: v for k, v in result.items() if k != "wheel_files"}, "sbom": sbom,
        "observed_installed_additions": observed["imports"], "runtime_dependency_count": len(pins),
        "native_pins_inventoried": len(native), "verified_installed_extras": args.verify_extra,
        "runtime_cli_probe": "ISOLATED_ENVIRONMENT_WITH_STAGED_RECORD_FILES",
        "second_cold_install": "OFFLINE_FROM_WHEELS" if args.fetch_wheels else "NOT_REQUESTED",
        "runner_sha256": digest(Path(__file__)), "independent_acceptance": False,
        "archive_checker_sha256": digest(Path(archive_review.__file__)),
        "release_authorized": False, "redistribution_approved": False,
        "records": {p.name: digest(p) for p in sorted(out.iterdir())
                    if p.suffix in {".json", ".txt"}},
    }
    (out / "candidate.json").write_bytes(canonical(summary))
    print(canonical(summary).decode())


if __name__ == "__main__":
    main()
