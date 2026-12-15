"""Reproduce the DEV61 baseline wheel, compare three builds and test the installed runtime."""
from __future__ import annotations

import argparse
from importlib import metadata
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import edition
from edition import parent, ROOT, digest, canonical

dist = parent.dist
require = parent.require


def checkout_build(out, wheel, sdist):
    """Compare the historical entry point and the project sdist to the clean builds."""
    checkout = out / "checkout"
    checkout.mkdir()
    env = dict(os.environ, PIP_DISABLE_PIP_VERSION_CHECK="1", PYTHONDONTWRITEBYTECODE="1")
    env.pop("SOURCE_DATE_EPOCH", None)
    commands = [
        ["-m", "pip", "wheel", "--no-cache-dir", "--no-index", "--no-build-isolation",
         "--no-deps", "--wheel-dir", str(checkout), str(HERE)],
        ["-c", "import sys; sys.path.insert(0, 'verification/dev61'); "
         "import ffbbp_backend as b; b.build_sdist(sys.argv[1])", str(checkout)],
    ]
    with (out / "checkout.log").open("xb") as stream:
        for command in commands:
            subprocess.run([sys.executable, "-I", "-B", *command], cwd=ROOT, env=env,
                           stdout=stream, stderr=subprocess.STDOUT, check=True, timeout=300)
    for artifact in (wheel, sdist):
        require(digest(checkout / artifact.name) == digest(artifact), "Repository build differs")


def installed_checks(tmp, interpreter, out, label):
    import check_wheel as smoke
    empty = tmp / "empty"
    probe = json.loads(smoke.run(empty, interpreter, "-I", "-B", "-c", parent.PROBE, edition.LOCK))
    require(probe["imports"] == sorted(json.loads(edition.LOCK.read_bytes())["additions"]),
            "Unexpected installed DEV61 module inventory")
    # Run the same unfrozen API tests in a process with no checkout on sys.path.
    site = smoke.run(empty, interpreter, "-I", "-B", "-c",
                     "import sysconfig;print(sysconfig.get_paths()['purelib'])").strip()
    require(Path(site).resolve().is_relative_to(interpreter.parent.parent), "Unisolated runtime")
    env = dict(smoke.ENV, FFBBP_DEV61_SOURCE=site)
    for name in ("test_tails", "test_posterior", "test_bounds"):
        path = HERE / "tests" / (name + ".py")
        with (out / f"{label}-{name}.log").open("xb") as stream:
            subprocess.run([interpreter, "-I", "-B", path, "-v"], cwd=empty, env=env, check=True,
                           stdout=stream, stderr=subprocess.STDOUT, timeout=600)
    return probe


def build(out, schemas, cold, extras):
    sys.path.insert(0, str(parent.SOURCE / "scripts"))
    import check_wheel as smoke
    out = out.resolve()
    require(not out.exists() and not out.is_relative_to(ROOT), "New external output required")
    out.mkdir(parents=True)
    installed = smoke.dependencies()
    pins = {k: v.version for k, v in installed.items()}
    tools = dist.lock_versions([parent.BUILD])
    require(all(metadata.version(k) == v for k, v in tools.items()), "Build tools differ")
    full = dist.lock_versions([parent.REPLAY, parent.BUILD, parent.EXTENDED])
    selected = full if extras else pins | tools
    for name, mapping in (("runtime-only.txt", pins), ("selected.txt", selected)):
        (out / name).write_bytes("".join(f"{k}=={v}\n" for k, v in sorted(mapping.items())).encode())
    with tempfile.TemporaryDirectory() as work:
        tmp = Path(work)
        stage = tmp / "runtime"
        spec = edition.materialize(stage)
        result = dist.check_build(stage, out)
        wheel, = (out / "0").glob("*.whl")
        sdist, = (out / "0").glob("*.tar.gz")
        require(result["source_sha256"] == spec["source_sha256"], "Source changed during build")
        checkout_build(out, wheel, sdist)
        report = dist.sbom(stage, wheel, [out / "selected.txt"], out,
                           ("verify",) if extras else (), schemas)
        require(report["schema_validated"] and report["wheel_sha256"] == result["wheel_sha256"],
                "Dependency evidence incomplete")
        records = {
            "profiles": {"runtime": pins, "build": tools, "verify": full,
                         "separate_native_profile": parent.native_profile(parent.NATIVE),
                         "wheel_static_imports": parent.surface(wheel)},
            "notices": parent.notices(selected),
            "archive-review": parent.archive_review.review(stage, wheel, sdist),
            "installed": smoke.smoke(tmp, wheel, installed),
        }
        records["witnesses"] = installed_checks(tmp, tmp / "env/bin/python", out, "installed")
        if cold:
            records["cold"] = parent.clean_install(tmp, wheel, pins, out, smoke)
            observed = installed_checks(tmp, tmp / "cold/bin/python", out, "cold")
            require(observed == records["witnesses"], "Fresh install differs")
        for name, data in records.items():
            (out / (name + ".json")).write_bytes(canonical(data))
        require(digest(wheel) == result["wheel_sha256"] == records["installed"]["wheel_sha256"]
                and digest(sdist) == result["sdist_sha256"], "Artifact changed during checks")
    summary = {"schema": "FFBBP_DEV61_PACKAGE_V1", "source": spec,
               "build": {k: v for k, v in result.items() if k != "wheel_files"},
               "repository_build_identical": True, "cold_install_executed": cold,
               "verify_extras_inventoried": extras, "independent_acceptance": False,
               "release_authorized": False, "redistribution_approved": False,
               "records": {p.name: digest(p) for p in sorted(out.iterdir()) if p.is_file()}}
    (out / "candidate.json").write_bytes(canonical(summary))
    print(json.dumps(summary["build"], sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--schema-dir", type=Path, required=True)
    parser.add_argument("--cold", action="store_true", help="Acquire locked wheels and install offline")
    parser.add_argument("--verify-extra", action="store_true")
    args = parser.parse_args()
    build(args.out, args.schema_dir, args.cold, args.verify_extra)
