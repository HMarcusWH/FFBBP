"""Bind DEV59 additions and check dated DEV58 evidence at its immutable owner."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dev54_regression as sweep
import dev57_source as history
from dev55_recovery import require

ROOT, SOURCE = sweep.ROOT, sweep.SOURCE
sanitized_environment = history.sanitized_environment
BASE_COMMIT = "891fd00b48b9e2fcade398e4be4b1e5f7effff4b"
BASE_TREE = "20b036e98ffcdfc4f1f08cf29b849675ea7a3019"
BASE_MAP_SHA = "3da3d28e34d8c3c9b80915146608d7e7487033fa7ab7e7fbbf7ffba037ba8851"
ADDED = frozenset({"ffbbp/dev59_certified_inference.py", "ffbbp/dev59_budget.py"})
CURRENT = HERE.parent / "evidence/DEV59_SOURCE.json"


def current_inventory():
    raw = (HERE.parent / "evidence/DEV58_SOURCE.json").read_bytes()
    require(sweep.sha(raw) == BASE_MAP_SHA, "DEV58 source inventory changed")
    old = json.loads(raw)
    actual = sweep.inventory(SOURCE)
    require(actual.keys() == old.keys() | ADDED, "unexpected DEV59 source membership")
    require(all(actual[path] == digest for path, digest in old.items()), "existing runtime source changed")
    return actual


def check_current():
    actual = current_inventory()
    raw = CURRENT.read_bytes()
    require(raw == sweep.canonical(actual), "DEV59 recorded source inventory mismatch")
    return {"source_files": len(actual), "source_sha256": sweep.sha(raw),
            "source_hash_encoding": "sha256(json-sort-keys-indent2-newline)",
            "parent_commit": BASE_COMMIT, "parent_tree": BASE_TREE,
            "parent_source_sha256": BASE_MAP_SHA, "added_runtime_files": sorted(ADDED),
            "existing_runtime_files_unchanged": True, "default_runtime_route_changed": False,
            "independent_acceptance": False, "release_authorized": False}


@contextmanager
def historical_checkout():
    require(history.git("rev-parse", BASE_COMMIT + "^{tree}").stdout.decode().strip() == BASE_TREE,
            "incorrect DEV58 historical tree")
    with tempfile.TemporaryDirectory(prefix="ffbbp-dev59-history-") as temp:
        checkout = Path(temp) / "dev58"
        history.git("worktree", "add", "--detach", str(checkout), BASE_COMMIT)
        try:
            expected = json.loads((HERE.parent / "evidence/DEV58_SOURCE.json").read_bytes())
            require(sweep.inventory(checkout / "runtime/source") == expected, "historical source differs")
            yield checkout
            require(sweep.inventory(checkout / "runtime/source") == expected, "historical source changed during check")
            history.git("diff", "--exit-code", "--quiet", cwd=checkout)
        finally:
            history.git("worktree", "remove", "--force", str(checkout))


def historical_controls():
    # These are dated receipt checks. DEV59 numerical functionality and test
    # results are checked separately against the current candidate.
    commands = [
        ("dev57_source.py", "--historical-controls"),
        ("dev57_source.py", "--historical-owner"),
        ("dev58_source.py", "--historical-controls"),
        ("test_dev58_source.py", "-v"), ("dev58_source.py", "--check"),
        ("test_dev58_native.py", "-v"), ("dev58_native.py", "--check"),
        ("test_dev58_certificates.py", "-v"), ("dev58_certificates.py", "--check"),
        ("test_dev58_tape_replay.py", "-v"), ("dev58_tape_replay.py", "--check"),
        ("test_dev58_math_receipt.py", "-v"), ("check_dev58_math_receipt.py",),
        ("test_dev58_b017.py", "-v"), ("dev58_b017.py", "--check"),
        ("dev58_quadrature.py", "--check"), ("dev58_reconcile.py",),
        ("dev54_programme.py",),
    ]
    with historical_checkout() as checkout:
        env = history.sanitized_environment()
        env.update(GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="safe.directory", GIT_CONFIG_VALUE_0=str(checkout))
        for name, *args in commands:
            subprocess.run([sys.executable, "-I", "-B", str(checkout / "verification/diagnostics" / name), *args],
                           cwd=checkout, env=env, check=True, timeout=1200)
    return {"historical_commit_checked": BASE_COMMIT, "historical_tree_checked": BASE_TREE,
            "commands_completed": len(commands), "current_candidate_tests": False,
            "historical_receipts_modified": False, "release_authorized": False}


def u06(out):
    import dev56_profiles
    context = check_current()
    out = out.resolve()
    require(not out.exists() and not out.is_relative_to(ROOT), "new external output required")
    out.mkdir(parents=True, mode=0o700)
    env = history.sanitized_environment()
    for key in ("OPENBLAS_CORETYPE", "NPY_DISABLE_CPU_FEATURES", "MKL_CBWR"):
        env.pop(key, None)
    os.environ.clear()
    os.environ.update(env)
    sweep.EXECUTION_ENVIRONMENT = history.ENVIRONMENT_NAMES | {"OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"}
    sys.path.insert(0, str(SOURCE))
    profile, comparison = dev56_profiles.native_probe()
    files = current_inventory()
    result = sweep.run_module("tests/test_u06_gp_graph_contract.py", SOURCE, files, out, timeout=180, warnings_error=True)
    require(result["receipt_valid"] and result["all_passed"] and len(result["outcomes"]) == 23,
            "DEV59 U06 replay incomplete")
    require(sweep.inventory(SOURCE) == files, "current source changed during U06")
    report = {"schema": "FFBBP_DEV59_U06_V1", **context, "profile": profile,
              "original_admission_comparison": comparison, "execution": result,
              "runner_sha256": sweep.sha(Path(__file__).read_bytes()),
              "source_unchanged_observed": True, "warnings_as_errors": True}
    (out / "receipt.json").write_bytes(sweep.canonical(report))
    return {"u06_passed": 23, **context}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true")
    group.add_argument("--write", action="store_true")
    group.add_argument("--historical-controls", action="store_true")
    group.add_argument("--u06", type=Path)
    args = parser.parse_args()
    if args.write:
        CURRENT.write_bytes(sweep.canonical(current_inventory()))
    result = historical_controls() if args.historical_controls else u06(args.u06) if args.u06 else check_current()
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
