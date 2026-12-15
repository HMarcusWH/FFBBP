"""Portable replay of private native fixtures. Keep every generated file outside Git."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from importlib import metadata
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1] / "diagnostics")]
from native import admission
import edition
import dev54_regression as sweep
import dev56_native as stage
import dev57_native as compat
import dev59_native as prior
from dev55_recovery import file_digest, parse, require

PROFILE = "FFBBP_DEV61_NATIVE_RESEARCH_V1"
ARCHIVES = {
    "u08b": "0f05ccf429c528520119aacfd9ad479313996ea5b5b1f84a57c106524aec5d2f",
    "r01": "d3f2bd9d3df575536c01e1962af031d6953bc72b0f0650588426f922c1b4a7b7",
    "r02": "dced99b6efb3d36bcdcf9fbe9adddb6b8745b7be96483b187a6b26bd93a54623",
}
PAYLOADS = {
    "ordinary": "2300ad275a7d4825dbc2d5faf52258bef201e9249b10ee2d4d7a8084e44c9a17",
    "strict": "06b2deb00a2de1d99188b6124c286eaa1af0cc80442a47d5d9e101dc05844e95",
}
TRACKER_ARCHIVE = "1e03664f19d637c9a3b08b3aa00d309b0554b6d5d5822cd16e2c82d4634f430e"


def check_host():
    wanted = prior.parent()["packages"]
    require(platform.python_implementation() == "CPython" and platform.python_version() == "3.13.5"
            and sys.platform == "linux" and platform.machine() == "x86_64", "requires CPython 3.13.5 Linux x86_64")
    actual = {}
    for dist in metadata.distributions():
        require(dist.name not in actual, "duplicate native distribution")
        actual[dist.name] = dist.version
    mismatches = sorted(k for k in actual.keys() | wanted.keys() if actual.get(k) != wanted.get(k))
    require(not mismatches, "native environment mismatch: " + ", ".join(mismatches))
    return actual


def tracker_metadata(root):
    # Written by the original staging tool before any derived archive exists.
    environment = {f"U08C_{k.upper()}_ROOT": str(root / "tracker" / k)
                   for k in ("bbox", "bytetrack", "lap", "thop")}
    environment["U08C_NATIVE_PROCESS"] = "1"
    return sweep.canonical(dict(environment=environment, files=182,
                                native_dependency_archive_sha256=TRACKER_ARCHIVE,
                                binary_rebuilt_by_staging=False, production_authorized=False))


def verify_inventory(root, mode):
    """Check all bytes, including absolute paths in the local staging receipt."""
    inventory = sweep.inventory(root)
    expected = sweep.sha(tracker_metadata(root))
    require(inventory.pop("tracker/ENVIRONMENT.json", None) == expected, "tracker environment differs")
    require(sweep.sha(sweep.canonical(inventory)) == PAYLOADS[mode], "native payload differs")
    return {"payload_sha256": PAYLOADS[mode], "files": len(inventory), "local_environment_sha256": expected}


def stage_original(args, root):
    for name, digest in ARCHIVES.items():
        path = getattr(args, name)
        require(path.is_file() and not path.is_symlink() and file_digest(path) == digest,
                f"unrecognized {name} input archive")
    try:
        stage.stage(root, args)
    except (metadata.PackageNotFoundError, ValueError) as exc:
        # stage() extracts and hashes all files before checking host package versions.
        # This branch can never run an inference process or report full admission.
        if not args.assets_only or (not isinstance(exc, metadata.PackageNotFoundError)
                                    and str(exc) != "UNQUALIFIED_HOST_VERSION"):
            raise
    return verify_inventory(root, "ordinary")


def run_controls(source, root, out):
    """The eight original archive controls and the strengthened missing LAP check."""
    sweep.strict_identities()  # verifies the full selectors file, including the assets group
    selectors = parse((sweep.ROOT / "ci18/plan.json").read_bytes())["lanes"]["assets"]
    selectors = selectors + ["tests.test_u08c_bytetrack::test_admission_missing_root"]
    targets = [k.split("::")[0].replace(".", "/") + ".py::" + k.split("::")[1] for k in selectors]
    fixtures = prior.fixtures(root, derived=False)
    env = compat.dev57_source.sanitized_environment() | fixtures[1] | fixtures[3]
    env.update(PYTHONPATH=str(source), PYTHONNOUSERSITE="1", HF_HUB_OFFLINE="1")
    xml = out / "controls.xml"
    command = [sys.executable, "-B", "-m", "pytest", "-p", "no:cacheprovider", "-q",
               "-W", "error", "--rootdir=.", "--basetemp=" + str(root.parent / "pytest"),
               "--junitxml=" + str(xml), *targets]
    with (out / "controls.log").open("xb") as log:
        proc = subprocess.run(command, cwd=source, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=360)
    require(proc.returncode == 0 and sweep.junit(xml.read_bytes()) ==
            {k: {"detail": "", "outcome": "passed"} for k in selectors}, "incomplete asset controls")
    return dict(passed=len(selectors), identities=selectors, junit_sha256=file_digest(xml))


def run_campaign(source, root, out, mode):
    """Execute all five modules and require the complete original identity sets."""
    strict = mode == "strict"
    envs = prior.fixtures(root, derived=strict)
    folder = out / mode
    folder.mkdir()
    original = prior.parent()
    expected = original["campaigns"]["compatibility_warnings_error" if strict else "historical_dependencies"]
    mapping = sweep.inventory(source)
    runs = {name: compat.execute(name, env, source, mapping, folder, strict)
            for name, env in zip(stage.MODULES, envs, strict=True)}
    for name, row in runs.items():
        require(row["returncode"] == 0 and row["outcomes"] == expected[name]["outcomes"]
                and set(row["outcomes"].values()) == {"passed"}, "incomplete native run: " + name)
    probes = {}
    for kind, env in (("tracker", envs[1]), ("detector", envs[3])):
        data, probes[kind] = compat.probe(kind, source, env, folder, strict)
        require(data == original["numerical_comparison"][kind], "changed " + kind + " numerical outputs")
    if strict:
        data, probes["refusals"] = compat.probe("refusals", source, envs[1] | envs[3], folder, True)
        require(data == original["compatibility_controls"], "incomplete compatibility controls")
    require(sweep.inventory(source) == mapping, "native inputs changed")
    return dict(modules=runs, probe_hashes=probes, source_sha256=sweep.sha(sweep.canonical(mapping)))


@contextmanager
def worker_environment(directory):
    previous = os.environ.copy()
    clean = compat.dev57_source.sanitized_environment()
    for k in ("OPENBLAS_CORETYPE", "NPY_DISABLE_CPU_FEATURES", "MKL_CBWR"):
        clean.pop(k, None)
    clean.update(TMPDIR=directory, TEMP=directory, TMP=directory)
    try:
        os.environ.clear()
        os.environ.update(clean)
        yield
    finally:
        os.environ.clear()
        os.environ.update(previous)


def execute(args):
    require(args.assets_only or args.profile == PROFILE, "explicit native research profile required")
    packages = None if args.assets_only else check_host()
    before = prior.current_source()
    out = args.out.resolve()
    require(not out.exists() and not out.is_relative_to(sweep.ROOT), "need a fresh external output directory")
    out.mkdir(parents=True, mode=0o700)
    with tempfile.TemporaryDirectory(dir=out) as d, worker_environment(d):
        root, source = Path(d) / "assets", Path(d) / "source"
        root.mkdir()
        candidate = edition.materialize(source)
        require((source / admission.ADAPTER).read_bytes() == admission.revised_adapter(
            (sweep.SOURCE / admission.ADAPTER).read_bytes()), "unexpected DEV61 adapter")
        test = source / admission.TEST
        test.write_bytes(admission.revised_test(test.read_bytes()))
        current = sweep.inventory(source)
        ordinary = stage_original(args, root)
        controls = run_controls(source, root, out)
        campaigns = {}
        if packages:
            campaigns["ordinary"] = run_campaign(source, root, out, "ordinary")
        require(verify_inventory(root, "ordinary") == ordinary and sweep.inventory(source) == current,
                "original input drift")
        # Work only in a private disposable copy, after checking the ordinary run.
        changes = compat.derive(source, prior.fixtures(root, derived=False))
        require(changes == compat.EXPECTED_DERIVATION, "unrecognized vendor changes")
        strict = verify_inventory(root, "strict")
        if packages:
            campaigns["strict"] = run_campaign(source, root, out, "strict")
        require(verify_inventory(root, "strict") == strict and before == prior.current_source(),
                "source or asset drift")
    report = dict(profile=PROFILE if packages else "DEV61_ASSETS_ONLY", python=platform.python_version(),
                  host_versions=packages, archives=ARCHIVES, ordinary=ordinary, strict=strict, controls=controls,
                  native_execution=bool(packages), campaigns=campaigns, default_runtime_admission=False,
                  independent_acceptance=False, release_authorized=False, historical_credit=0,
                  adapter_sha256=current[admission.ADAPTER], test_sha256=current[admission.TEST],
                  staged_test_source_sha256=sweep.sha(sweep.canonical(current)),
                  candidate_source_sha256=candidate["source_sha256"], runner_sha256=file_digest(__file__))
    (out / "report.json").write_bytes(sweep.canonical(report))
    return {"native_execution": bool(packages), "controls_passed": controls["passed"],
            "campaigns": list(campaigns), "historical_credit": 0}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--requirements", action="store_true")
    mode.add_argument("--check-host", action="store_true")
    mode.add_argument("--assets-only", action="store_true")
    mode.add_argument("--profile", choices=[PROFILE])
    for key in (*ARCHIVES, "out"):
        p.add_argument("--" + key, type=Path)
    args = p.parse_args()
    if args.requirements:
        for name, version in sorted(prior.parent()["packages"].items()):
            print(f"{name}=={version}")
    elif args.check_host:
        print(json.dumps(check_host(), sort_keys=True))
    else:
        if not all(getattr(args, key) for key in (*ARCHIVES, "out")):
            p.error("provide --u08b, --r01, --r02 and --out")
        print(json.dumps(execute(args), sort_keys=True))
