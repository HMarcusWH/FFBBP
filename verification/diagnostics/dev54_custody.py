"""Replay the original 40 R93 custody cases against an isolated current source.

This separate receipt never rewrites historical/source-sweep outcomes and never
publishes ephemeral journals or signing keys. It grants no release authority.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUNNER_SHA256 = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
TEST = "runtime/regression/test_r93_custody.py"
PINS = {
    TEST: "ddf3b467f375239523d66f3ad3ba79dd8a6991cf38d113c4d12018571dad434d",
    "runtime/regression/legacy/fixtures/r90/external/r83/fixtures/R83_SYNTHETIC_JOINT_LAW.json":
        "6d718479be001922d1c735861f060ce2903f24b500442dbeb6ad1fbf98610309",
    "runtime/regression/legacy/fixtures/r90/external/r88/fixtures/R88_FROZEN_PROTOCOL.json":
        "6211ffbabc14822d4d72392acbbf7a58f46cff4b280d376b7bffd4785cb43449",
}
TIMEOUT_SECONDS = 180


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def run(out):
    spec = importlib.util.spec_from_file_location("dev54_custody_sweep", HERE / "dev54_regression.py")
    sweep = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sweep)
    for path, digest in PINS.items():
        require(sha(ROOT / path) == digest, "original test/fixture identity mismatch: " + path)
    expected = [r for r in sweep.historical()
                if r["test_identity"].startswith("r93_overlay.tests.test_r93_custody::")]
    require(len(expected) == len({r["test_identity"] for r in expected}) == 40,
            "expected exactly 40 original custody identities")
    source_map = sweep.inventory(ROOT / "runtime/source")
    out = out.resolve()
    require(not out.exists() and not out.is_relative_to(ROOT),
            "use a new output directory outside the repository")
    out.mkdir(parents=True, mode=0o700)
    (out / "source-manifest.json").write_bytes(sweep.canonical(source_map))
    profile = sweep.environment()
    with tempfile.TemporaryDirectory(prefix="ffbbp-custody40-") as temp:
        stage = Path(temp)
        source = stage / "source"
        shutil.copytree(ROOT / "runtime/source", source,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"))
        require(sweep.inventory(source) == source_map, "source changed while snapshotting")
        test = stage / "r93_overlay/tests/test_r93_custody.py"
        test.parent.mkdir(parents=True)
        shutil.copyfile(ROOT / TEST, test)
        reference = stage / "reference"
        reference.mkdir()
        fixtures = {Path(path).name: path for path in PINS if path != TEST}
        for name, path in fixtures.items():
            shutil.copyfile(ROOT / path, reference / name)
        (stage / "dev54_collection_plugin.py").write_text(sweep.PLUGIN)
        env = sweep.child_environment(source, stage, out / "collection.json")
        env.update(FFBBP_R93_ROOT=str(source), FFBBP_R93_REFERENCE=str(reference))
        argv = [sys.executable, "-B", "-m", "pytest", "-p", "no:cacheprovider",
                "-p", "dev54_collection_plugin", "--rootdir=.", "--tb=short", "-q",
                "--junitxml=" + str(out / "tests.xml"),
                "--basetemp=" + str(stage / "pytest-temp"),
                "r93_overlay/tests/test_r93_custody.py", "-W", "error"]
        with (out / "pytest.log").open("xb") as stream:
            process = subprocess.run(argv, cwd=stage, env=env, stdout=stream,
                                     stderr=subprocess.STDOUT, timeout=TIMEOUT_SECONDS)
        unchanged = (sweep.inventory(source) == source_map
                     and sha(test) == PINS[TEST]
                     and all(sha(reference / name) == PINS[path] for name, path in fixtures.items()))
    collection = json.loads((out / "collection.json").read_bytes())
    outcomes = sweep.junit((out / "tests.xml").read_bytes())
    wanted = {r["test_identity"] for r in expected}
    require(collection["collection_errors"] == 0, "custody collection failed")
    require(len(collection["collected"]) == len(outcomes) == 40
            and {r["identity"] for r in collection["collected"]} == set(outcomes) == wanted,
            "custody collection/JUnit identities do not match the exact original 40")
    counts = dict(Counter(r["outcome"] for r in outcomes.values()))
    receipt_valid = (unchanged and process.returncode == int(bool(counts.get("failed", 0)
                                                               + counts.get("error", 0))))
    passed = receipt_valid and counts == {"passed": 40}
    identities = [{"identity": r["test_identity"], "frozen_identity_sha256": r["frozen_identity_sha256"],
                   "outcome": outcomes[r["test_identity"]]["outcome"]} for r in expected]
    (out / "identities.json").write_bytes(sweep.canonical(identities))
    record = {
        "schema": "FFBBP_DEV54_CURRENT_SOURCE_CUSTODY40_V1",
        "status": "PASS_CURRENT_SOURCE_ONLY" if passed else "FAIL",
        "source_sha256": sweep.sha(sweep.canonical(source_map)), "source_files": len(source_map),
        "source_unchanged_after_tests": unchanged, "receipt_valid": receipt_valid,
        "test_path": TEST, "test_sha256": PINS[TEST],
        "fixture_sha256": {path: digest for path, digest in PINS.items() if path != TEST},
        "r8_identities_sha256": sha(ROOT / "runtime/evidence/r8/identities.csv"),
        "runner_sha256": RUNNER_SHA256, "runner_helper_sha256": sweep.RUNNER_SHA256,
        "environment": profile, "counts": counts, "collected": 40, "executed": len(outcomes),
        "exit_code": process.returncode, "timeout_seconds": TIMEOUT_SECONDS, "warnings": "error",
        "command": ["<current-python>", "-B", "-m", "pytest", "-p", "no:cacheprovider",
                    "-p", "dev54_collection_plugin", "--rootdir=.", "--tb=short", "-q",
                    "--junitxml=<evidence>/tests.xml", "--basetemp=<disposable-stage>/pytest-temp",
                    "r93_overlay/tests/test_r93_custody.py", "-W", "error"],
        "context": "Isolated current source, exact original test body and fixtures; test journals and signing keys are not published.",
        "disposable_test_tree_removed": True,
        "source_sweep_overlay_count_changed": False, "original_8028_requalification": False,
        "strict_guest_receipt": False, "host_qualification": False,
        "independent_acceptance": False, "release_authorized": False,
        "evidence_sha256": {p.name: sha(p) for p in sorted(out.iterdir()) if p.is_file()},
    }
    (out / "report.json").write_bytes(sweep.canonical(record))
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new output directory outside the repository")
    args = parser.parse_args()
    record = run(args.out)
    print(json.dumps({key: record[key] for key in ("status", "counts", "source_sha256", "receipt_valid")},
                     sort_keys=True, indent=2))
    return 0 if record["status"] == "PASS_CURRENT_SOURCE_ONLY" else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, KeyError, OSError, TypeError, subprocess.TimeoutExpired) as exc:
        raise SystemExit("Custody replay refused: " + str(exc))
