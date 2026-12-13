"""Replay two complete modules on DEV56 in their separate dependency profiles.

A recorded N17 refusal is a failed module. Checking the evidence for that
refusal is a separate operation and does not grant a test pass.
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dev54_regression as sweep

EVIDENCE = HERE.parent / "evidence"
SAVED = EVIDENCE / "dev56_profiles"
BASELINE = "f5588a1f23e77f02dc4f63edf3e12bae2b250401db161346d5f316e755595c0c"
MANIFEST = "cf02ebd5177b86277ca54ad7b6cd33a23d0d3f5b47e87ca74254d92d04da6416"
LEDGER = "016a17a390f8e492ac3dfc02740ab8a2124d020eb076a4823f43d14471995f18"
MODULES = {"u06": "tests/test_u06_gp_graph_contract.py",
           "n17": "tests/test_b017_native_beta_gamma_n17.py"}
OWNER_ERROR = 'failed on setup with "ffbbp.common.Refusal: N16 independent original-source lock mismatch ffbbp/common.py"'


def require(check, message):
    if not check:
        raise ValueError(message)


def inputs():
    raw = (EVIDENCE / "dev54_distribution/source-files.json").read_bytes()
    require(sweep.sha(raw) == BASELINE, "wrong baseline")
    baseline = json.loads(raw)
    raw = (EVIDENCE / "DEV56_SOURCE.json").read_bytes()
    require(sweep.sha(raw) == MANIFEST, "wrong source inventory")
    files = json.loads(raw)
    require(files.keys() == baseline.keys() and {p for p in files if files[p] != baseline[p]}
            == {"tests/test_n31_governed_worker.py"}, "unexpected change since DEV54")
    require(files == sweep.inventory(sweep.SOURCE), "source differs from DEV56")
    raw = (EVIDENCE / "DEV54_SWEEP_IDENTITIES.csv").read_bytes()
    require(sweep.sha(raw) == LEDGER, "wrong sweep ledger")
    return files, list(csv.DictReader(io.StringIO(raw.decode("utf-8"))))


def native_probe():
    from dev54_backends import verify_profile
    profile = verify_profile()
    from ffbbp.common import Refusal
    from ffbbp.u08b_native_graph import LOCK, admit_native

    # Check the original admission before comparing installed files. No
    # substituted roots or changes to the native gate are permitted here.
    try:
        admit_native(allow_master_ci=True)
    except Refusal as exc:
        require(str(exc) == "U08B_RUNTIME_LOCK_MISMATCH", "unexpected U08B refusal")
    else:
        raise ValueError("unexpected U08B admission")
    comparison = {}
    for name, expected in json.loads(LOCK.read_bytes())["packages"].items():
        folder = Path(importlib.util.find_spec(name).origin).parent
        actual = {p.relative_to(folder.parent).as_posix(): sweep.sha(p.read_bytes())
                  for p in folder.rglob("*") if p.is_file() and "__pycache__" not in p.parts
                  and p.suffix != ".pyc"}
        shared = actual.keys() & expected.keys()
        matches = sum(actual[key] == expected[key] for key in shared)
        comparison[name] = dict(matched=matches, changed=len(shared) - matches,
                                missing=len(expected.keys() - shared), extra=len(actual.keys() - shared))
    return profile, comparison


def measure(name, out):
    files, ledger = inputs()
    require(not out.is_relative_to(sweep.ROOT) and not out.exists(), "need a new external directory")
    for key in sweep.FIXTURE_ENVIRONMENT | {"NPY_DISABLE_CPU_FEATURES", "OPENBLAS_CORETYPE", "MKL_CBWR"}:
        os.environ.pop(key, None)
    os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
    comparison = None
    if name == "u06":
        profile, comparison = native_probe()
    else:
        from dev54_math_historical_replay import PROBE
        os.environ["OPENBLAS_CORETYPE"] = "SkylakeX"
        profile = json.loads(subprocess.check_output([sys.executable, "-I", "-B", "-c", PROBE], timeout=30))
    out.mkdir(parents=True)
    run = sweep.run_module(MODULES[name], sweep.SOURCE, files, out, timeout=180, warnings_error=True)
    require(run["receipt_valid"] and files == sweep.inventory(sweep.SOURCE), "invalid execution")
    receipt = dict(profile=profile, u08b_installed_file_comparison=comparison,
                   source_inventory_sha256=MANIFEST, runner_sha256=sweep.sha(Path(__file__).read_bytes()),
                   sweep_sha256=sweep.RUNNER_SHA256, warnings_as_errors=True,
                   **{key: run[key] for key in ("files", "module", "returncode", "source_unchanged", "timed_out")})
    (out / "receipt.json").write_bytes(sweep.canonical(receipt))
    print(json.dumps(validate(name, out, ledger), sort_keys=True))
    return run["returncode"]


def validate(name, folder, ledger):
    module = MODULES[name]
    tag = module[:-3].replace("/", ".")
    receipt = json.loads((folder / "receipt.json").read_bytes())
    profile = (json.loads((EVIDENCE / "DEV54_BACKENDS.json").read_bytes())["profile"] if name == "u06"
               else json.loads((EVIDENCE / "dev54_historical/profile.stdout").read_bytes()))
    require(receipt["profile"] == profile and receipt["module"] == module, "wrong module or profile")
    require(receipt["source_inventory_sha256"] == MANIFEST and receipt["source_unchanged"] is True
            and receipt["timed_out"] is False and receipt["warnings_as_errors"] is True
            and receipt["runner_sha256"] == sweep.sha(Path(__file__).read_bytes())
            and receipt["sweep_sha256"] == sweep.RUNNER_SHA256, "wrong execution context")
    raw = {tag + ext: (folder / (tag + ext)).read_bytes() for ext in (".collection.json", ".xml", ".log")}
    require(receipt["files"] == {k: sweep.sha(v) for k, v in raw.items()}, "changed evidence")
    collection = json.loads(raw[tag + ".collection.json"])
    outcomes = sweep.junit(raw[tag + ".xml"])
    keys = [item["identity"] for item in collection["collected"]]
    require(collection["collection_errors"] == 0 and keys == list(outcomes), "collection/JUnit mismatch")
    require(all(item["nodeid"].replace(module, tag, 1) == item["identity"]
                and item["nodeid"].startswith(module + "::") for item in collection["collected"]),
            "wrong pytest selector")
    expected = {row["frozen_identity_sha256"]: row for row in ledger if row["source_module"] == module}
    by_id = {sweep.sha(key.encode()): value for key, value in outcomes.items()}
    require(by_id.keys() == expected.keys() and len(keys) == len(expected), "wrong frozen identities")
    for digest, row in expected.items():
        if row["reason_key"] in ("N17_ORIGINAL_ABI", "ORIGINAL_COMMON_OWNER"):
            require(by_id[digest] == {"outcome": "error", "detail": OWNER_ERROR}, "wrong owner diagnosis")
        else:
            require(by_id[digest]["outcome"] == "passed", "missing required pass")
    counts = Counter(row["outcome"] for row in outcomes.values())
    require(receipt["returncode"] == int(bool(counts["error"])), "inconsistent process result")
    return dict(counts=dict(counts), receipt_sha256=sweep.sha((folder / "receipt.json").read_bytes()),
                **{key: sorted(d for d, row in expected.items() if row["classification"] == "DEPENDENCY_PROFILE"
                               and by_id[d]["outcome"] == outcome)
                   for key, outcome in (("passed_sha256", "passed"), ("owner_blocked_sha256", "error"))})


def reconcile(folder):
    _, ledger = inputs()
    reports = {name: validate(name, folder / name, ledger) for name in MODULES}
    passed = reports["u06"]["passed_sha256"]
    blocked = reports["n17"]["owner_blocked_sha256"]
    remaining = Counter(row["reason_key"] for row in ledger if row["classification"] == "DEPENDENCY_PROFILE"
                        and row["frozen_identity_sha256"] not in passed + blocked)
    require(len(passed) == 2 and len(blocked) == 1 and sum(remaining.values()) == 62, "profile census mismatch")
    return dict(schema="FFBBP_DEV56_PROFILE_REPLAY_V1", source_inventory_sha256=MANIFEST,
                dev54_source_sha256=BASELINE, sweep_ledger_sha256=LEDGER, modules=reports, passed_sha256=passed, owner_blocked_sha256=blocked,
                remaining_profile_counts=dict(remaining), host_qualified=False, release_authorized=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    for mode in (*MODULES, "combine", "check"):
        group.add_argument("--" + mode, action="store_const", dest="mode", const=mode)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.mode != "check" and args.out is None:
        parser.error("--out is required for new evidence")
    folder = (args.out or SAVED).resolve()
    if args.mode in MODULES:
        return measure(args.mode, folder)
    report = sweep.canonical(reconcile(folder))
    if args.mode == "combine":
        require(not folder.is_relative_to(sweep.ROOT), "need an external directory")
        with (folder / "report.json").open("xb") as stream:
            stream.write(report)
    else:
        require(report == (folder / "report.json").read_bytes(), "wrong report")
    print(report.decode(), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
