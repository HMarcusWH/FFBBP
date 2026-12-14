"""Bind DEV58's additive runtime and retain DEV57 validation at its own commit."""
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
import dev57_source as previous
from dev55_recovery import require

ROOT, SOURCE = sweep.ROOT, sweep.SOURCE
BASE_COMMIT = "ee1c8e442f790490e0fdd99b221e69610271d632"
BASE_TREE = "a96ac68437610efb9c6f3a95028fe8735201264e"
BASE_MAP_SHA = "8eaf93484a791bf4f91ee2bf7c092dc1376213797fc98c97a24afa42ac828be0"
ADDED = frozenset({"ffbbp/dev58_certified_inference.py"})
CURRENT = HERE.parent / "evidence/DEV58_SOURCE.json"


def current_inventory():
    raw = (HERE.parent / "evidence/DEV57_SOURCE.json").read_bytes()
    require(sweep.sha(raw) == BASE_MAP_SHA, "DEV57 source map changed")
    old = json.loads(raw)
    actual = sweep.inventory(SOURCE)
    require(actual.keys() == old.keys() | ADDED, "unexpected DEV58 source membership")
    require(all(actual[path] == digest for path, digest in old.items()), "existing runtime source changed")
    return actual


def check_current():
    actual = current_inventory()
    raw = CURRENT.read_bytes()
    require(raw == sweep.canonical(actual), "DEV58 recorded source inventory mismatch")
    return {"source_files": len(actual), "source_sha256": sweep.sha(raw), "parent_commit": BASE_COMMIT,
            "parent_source_sha256": BASE_MAP_SHA, "added_runtime_files": sorted(ADDED),
            "existing_runtime_files_unchanged": True, "default_runtime_route_changed": False,
            "independent_acceptance": False, "release_authorized": False}


@contextmanager
def historical_checkout():
    require(previous.git("rev-parse", BASE_COMMIT + "^{tree}").stdout.decode().strip() == BASE_TREE,
            "incorrect DEV57 historical tree")
    with tempfile.TemporaryDirectory(prefix="ffbbp-dev58-history-") as temp:
        checkout = Path(temp) / "dev57"
        previous.git("worktree", "add", "--detach", str(checkout), BASE_COMMIT)
        try:
            expected = json.loads((HERE.parent / "evidence/DEV57_SOURCE.json").read_bytes())
            require(sweep.inventory(checkout / "runtime/source") == expected, "historical source differs")
            yield checkout
            require(sweep.inventory(checkout / "runtime/source") == expected, "historical source changed during check")
            previous.git("diff", "--exit-code", "--quiet", cwd=checkout)
        finally:
            previous.git("worktree", "remove", "--force", str(checkout))


def historical_controls():
    commands = [("test_dev57_source.py", "-v"), ("test_dev57_review.py", "-v"),
                ("test_dev57_certificates.py", "-v"), ("test_dev57_native.py", "-v"),
                ("test_dev57_reconcile.py", "-v"), ("dev57_certificates.py", "--check"),
                ("dev57_native.py", "--check"),
                ("dev57_review.py", "--check-exports", "verification/evidence/dev57_public_junit",
                 "--check-owners", "verification/evidence/DEV57_OTHER_OWNERS.json"),
                ("dev57_reconcile.py", "--check")]
    with historical_checkout() as checkout:
        env = previous.sanitized_environment()
        env.update(GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="safe.directory", GIT_CONFIG_VALUE_0=str(checkout))
        for name, *args in commands:
            subprocess.run([sys.executable, "-I", "-B", str(checkout / "verification/diagnostics" / name), *args],
                           cwd=checkout, env=env, check=True, timeout=1200)
    return {"historical_commit_checked": BASE_COMMIT, "historical_tree_checked": BASE_TREE,
            "current_candidate_tests": False, "release_authorized": False}


def u06(out):
    import dev56_profiles
    context = check_current()
    out = out.resolve()
    require(not out.exists() and not out.is_relative_to(ROOT), "new external output required")
    out.mkdir(parents=True, mode=0o700)
    env = previous.sanitized_environment()
    for key in ("OPENBLAS_CORETYPE", "NPY_DISABLE_CPU_FEATURES", "MKL_CBWR"):
        env.pop(key, None)
    os.environ.clear()
    os.environ.update(env)
    sweep.EXECUTION_ENVIRONMENT = previous.ENVIRONMENT_NAMES | {"OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"}
    sys.path.insert(0, str(SOURCE))
    profile, comparison = dev56_profiles.native_probe()
    files = current_inventory()
    result = sweep.run_module("tests/test_u06_gp_graph_contract.py", SOURCE, files, out, timeout=180, warnings_error=True)
    require(result["receipt_valid"] and result["all_passed"] and len(result["outcomes"]) == 23,
            "DEV58 U06 replay incomplete")
    require(sweep.inventory(SOURCE) == files, "current source changed during U06")
    report = {"schema": "FFBBP_DEV58_U06_V1", **context, "profile": profile,
              "original_admission_comparison": comparison, "execution": result,
              "runner_sha256": sweep.sha(Path(__file__).read_bytes()),
              "source_unchanged_observed": True, "warnings_as_errors": True}
    (out / "receipt.json").write_bytes(sweep.canonical(report))
    return {"u06_passed": 23, **context}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true")
    group.add_argument("--historical-controls", action="store_true")
    group.add_argument("--u06", type=Path)
    args = parser.parse_args()
    result = historical_controls() if args.historical_controls else u06(args.u06) if args.u06 else check_current()
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
