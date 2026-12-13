"""Bind DEV57 observations to current bytes and reproduce DEV56 at its own commit.

Historical receipts stay immutable. Their checkers run in a separate checkout
of the exact recorded owner, never against a substituted current-source map.
"""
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
from dev55_recovery import require, parse, file_digest

ROOT = HERE.parents[1]
SOURCE = ROOT / "runtime/source"
EVIDENCE = HERE.parent / "evidence"
BASE_COMMIT = "db2f226f3ec370471cd95ed390130ebc03ac07d0"
BASE_TREE = "d97dd32f875a2c1a9dd8a2dddd962ec7369007e9"
BASE_SOURCE_SHA256 = "cf02ebd5177b86277ca54ad7b6cd33a23d0d3f5b47e87ca74254d92d04da6416"
CURRENT = EVIDENCE / "DEV57_SOURCE.json"
CHANGED_TESTS = frozenset({
    "tests/test_n31_governed_worker.py",
    "tests/test_u08c_bytetrack.py",
})
ENVIRONMENT_NAMES = frozenset({
    "PATH", "SYSTEMROOT", "SystemRoot", "WINDIR", "COMSPEC", "PATHEXT",
    "TMPDIR", "TMP", "TEMP", "LANG", "LC_ALL", "LC_CTYPE", "TZ",
    "OPENBLAS_CORETYPE", "NPY_DISABLE_CPU_FEATURES", "MKL_CBWR",
    "CUDA_VISIBLE_DEVICES",
})


def sanitized_environment(parent=None):
    """Use a named allowlist, without credentials, Git configuration or fixtures."""
    parent = os.environ if parent is None else parent
    result = {key: value for key, value in parent.items() if key in ENVIRONMENT_NAMES}
    result.setdefault("PATH", os.defpath)
    result.update(PYTHONDONTWRITEBYTECODE="1", PYTEST_DISABLE_PLUGIN_AUTOLOAD="1",
                  OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
    return result


def current_inventory():
    old_raw = (EVIDENCE / "DEV56_SOURCE.json").read_bytes()
    require(sweep.sha(old_raw) == BASE_SOURCE_SHA256, "DEV56 source map changed")
    old = parse(old_raw)
    actual = sweep.inventory(SOURCE)
    require(actual.keys() == old.keys(), "current source path set changed")
    changed = {name for name in actual if actual[name] != old[name]}
    require(changed == CHANGED_TESTS, "unexpected DEV57 source changes")
    return actual


def check_current():
    actual = current_inventory()
    raw = CURRENT.read_bytes()
    require(parse(raw) == actual and raw == sweep.canonical(actual), "DEV57 inventory mismatch")
    return {
        "source_files": len(actual), "source_sha256": sweep.sha(raw),
        "baseline_source_sha256": BASE_SOURCE_SHA256,
        "changed_test_files": sorted(CHANGED_TESTS), "production_source_unchanged": True,
        "independent_acceptance": False, "release_authorized": False,
    }


def git(*args, cwd=ROOT, capture=True):
    return subprocess.run(
        ["git", "-c", "core.autocrlf=false", "-c", "safe.directory=" + str(ROOT),
         "-c", "safe.directory=" + str(cwd),
         "--no-replace-objects", *args], cwd=cwd, env=sanitized_environment(),
        check=True, stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.PIPE if capture else None, timeout=180,
    )


@contextmanager
def historical_checkout():
    """Create and remove only our own temporary, detached, immutable-owner checkout."""
    found = git("rev-parse", BASE_COMMIT + "^{tree}").stdout.decode().strip()
    require(found == BASE_TREE, "wrong historical Git tree")
    with tempfile.TemporaryDirectory(prefix="ffbbp-dev57-history-") as temp:
        checkout = Path(temp) / "dev56"
        git("worktree", "add", "--detach", str(checkout), BASE_COMMIT)
        try:
            expected = parse((EVIDENCE / "DEV56_SOURCE.json").read_bytes())
            require(sweep.inventory(checkout / "runtime/source") == expected,
                    "historical checkout source mismatch")
            yield checkout
            require(sweep.inventory(checkout / "runtime/source") == expected,
                    "historical source changed during validation")
            git("diff", "--exit-code", "--quiet", cwd=checkout)
        finally:
            git("worktree", "remove", "--force", str(checkout))


def historical_controls(owner=False):
    """Recheck dated evidence under its unchanged producer/checker code."""
    commands = [("dev56_owner.py", "--check")] if owner else [
        ("test_dev56_profiles.py", "-v"), ("test_dev56_reconcile.py", "-v"),
        ("dev56_reconcile.py", "--check"),
    ]
    with historical_checkout() as checkout:
        env = sanitized_environment()
        # Container checkouts can have another UID; scope Git's exception to
        # this newly created detached worktree, never to an arbitrary '*'.
        env.update(GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="safe.directory",
                   GIT_CONFIG_VALUE_0=str(checkout))
        for name, *args in commands:
            subprocess.run([sys.executable, "-I", "-B",
                            str(checkout / "verification/diagnostics" / name), *args],
                           cwd=checkout, env=env, check=True, timeout=1200)
    return {"validated_commit": BASE_COMMIT, "validated_tree": BASE_TREE,
            "owner_measurements_repeated": owner,
            "current_candidate_tests": False, "release_authorized": False}


def u06(out):
    """Repeat U06 on DEV57, retaining the original native admission checks."""
    import dev56_profiles
    context = check_current()
    out = out.resolve()
    require(not out.exists() and not out.is_relative_to(ROOT), "need a new external output")
    out.mkdir(parents=True, mode=0o700)
    env = sanitized_environment()
    os.environ.clear()
    os.environ.update(env)
    for name in sweep.FIXTURE_ENVIRONMENT | {"NPY_DISABLE_CPU_FEATURES", "OPENBLAS_CORETYPE", "MKL_CBWR"}:
        os.environ.pop(name, None)
    os.environ.update({k: env[k] for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS")})
    sys.path.insert(0, str(SOURCE))
    profile, comparison = dev56_profiles.native_probe()
    files = current_inventory()
    result = sweep.run_module("tests/test_u06_gp_graph_contract.py", SOURCE, files,
                              out, timeout=180, warnings_error=True)
    require(result["receipt_valid"] and result["all_passed"], "current U06 replay failed")
    require(sweep.inventory(SOURCE) == files, "current source changed during U06")
    require(len(result["outcomes"]) == 23, "U06 identity count changed")
    receipt = {"schema": "FFBBP_DEV57_U06_V1", **context,
               "profile": profile, "original_admission_comparison": comparison,
               "runner_sha256": file_digest(Path(__file__)),
               "source_unchanged_observed": True, "warnings_as_errors": True,
               "execution": result}
    (out / "receipt.json").write_bytes(sweep.canonical(receipt))
    return {"u06_passed": 23, **context}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true")
    group.add_argument("--historical-controls", action="store_true")
    group.add_argument("--historical-owner", action="store_true")
    group.add_argument("--u06", type=Path, metavar="OUT")
    args = parser.parse_args()
    if args.check:
        result = check_current()
    elif args.u06:
        result = u06(args.u06)
    else:
        result = historical_controls(args.historical_owner)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
