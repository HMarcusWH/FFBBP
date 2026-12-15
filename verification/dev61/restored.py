"""Observe all 31 restored modules and 109 legacy tests on the locked edition.

The original journals remain bound to their historical sources. Recovering a
fixture cannot grant the new runtime permission to accept that receipt.
The runner also supports a public, archive-free R93 custody check.
"""
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import os
from pathlib import Path
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "diagnostics")]
import edition
import dev54_custody as custody
from dev59_replay import ledger, stage, current, prior, sweep, recovery, require, digest, file_digest


def public_custody(out):
    """Reuse the frozen custody test and fixtures with the edition as the only source."""
    require(not out.resolve().is_relative_to(edition.ROOT), "use a new external directory")
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        for path in (*custody.PINS, "runtime/evidence/r8/identities.csv"):
            (root / path).parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(edition.ROOT / path, root / path)
        manifest = edition.materialize(root / "runtime/source")
        original = custody.ROOT
        try:
            custody.ROOT = root
            result = custody.run(out)
        finally:
            custody.ROOT = original
        require(result["source_sha256"] == manifest["source_sha256"] and result["receipt_valid"],
                "custody edition differs")
        print(result["counts"])
        return int(result["counts"] != {"passed": 40})


def run(args):
    if args.custody:
        require(not args.r6 and not args.native, "public custody takes no private inputs")
        return public_custody(args.out)
    require(args.r6 and args.native, "provide both private inputs or select --custody")
    context = current.check_current()
    rows = ledger()
    out = args.out.resolve()
    require(not out.exists() and not out.is_relative_to(current.ROOT), "need a new external output")
    out.mkdir(parents=True, mode=0o700)
    clean = current.sanitized_environment()
    os.environ.clear()
    os.environ.update(clean)
    selected = {key: row for key, row in rows.items()
                if row["classification"] == "MISSING_ORIGINAL_INPUTS"
                and row["reason_key"] not in prior.EXTERNAL}
    modules = sorted({row["source_module"] for row in selected.values()
                      if row["reason_key"] != prior.LEGACY},
                     key=lambda name: ("d24k_source_bound" not in name, name))
    require(len(modules) == 31, "recovered module selection changed")
    legacy_ids = {key for key, row in selected.items() if row["reason_key"] == prior.LEGACY}
    with tempfile.TemporaryDirectory(prefix="ffbbp-dev61-restored-") as temp:
        runtime = Path(temp) / "runtime"
        source = runtime / "source"
        supplements = stage(runtime, args.r6)
        # stage() verifies every archive file before initializing read-only
        # SQLite readers. Capture their sidecars separately from the 1,264 inputs.
        original = sweep.inventory(source)
        expected = current.current_inventory() | supplements
        sidecars = {path + suffix for path in supplements
                    if path.startswith(("evidence/n32/", "evidence/n33/")) and path.endswith(".sqlite")
                    for suffix in ("-shm", "-wal")}
        require(len(sidecars) == 6 and original.keys() == expected.keys() | sidecars
                and all(original[k] == v for k, v in expected.items()), "unexpected initialized fixture set")
        initialized = {k: original[k] for k in sorted(sidecars)}
        candidate = Path(temp) / "edition"
        lock = edition.materialize(candidate)
        package = sweep.inventory(candidate)
        require(not package.keys() & (supplements.keys() | sidecars), "supplement overlaps edition")
        shutil.copytree(candidate, source, dirs_exist_ok=True)
        require(sweep.inventory(source) == package | supplements | initialized, "restored edition differs")
        shutil.rmtree(candidate)
        fixtures = runtime / "regression/fixtures"
        index, = fixtures.glob("*3I3*.zip")
        os.environ.update(FFBBP_N24_INPUT_DIR=str(fixtures), N21_INDEXED_ARCHIVE=str(index),
                          N22_INDEXED_ARCHIVE=str(index),
                          FFBBP_P0_N33_DB=str(source / "evidence/n33/N33_GOVERNED_JOURNAL.sqlite"))
        natives = prior.native_roots(args.native, Path(temp) / "native")
        before = sweep.inventory(Path(temp))
        source_map = sweep.inventory(source)

        def execute(module):
            expected = {key for key, row in rows.items() if row["source_module"] == module}
            with ExitStack() as cleanup:
                if module == "tests/test_e7_e3g_d24k_source_bound.py":
                    cleanup.enter_context(prior.prior_source(fixtures))
                result = sweep.run_module(module, source, source_map, out, 1200, True)
            (out / (Path(module).stem + ".json")).write_bytes(sweep.canonical(result))
            outcomes = {digest(key.encode()): value["outcome"] for key, value in result["outcomes"].items()}
            require(result["receipt_valid"] and outcomes.keys() == expected,
                    "incomplete recovered replay: " + module)
            print(module, dict(Counter(outcomes.values())), flush=True)
            return {"outcomes": outcomes, "observed_returncode": result["returncode"],
                    "source_unchanged_observed": result["source_unchanged"],
                    "timed_out_observed": result["timed_out"],
                    "receipt_valid": result["receipt_valid"], "raw_artifact_sha256": result["files"]}

        with ThreadPoolExecutor(max_workers=2) as pool:
            tasks = {name: pool.submit(execute, name) for name in modules}
            inherited = pool.submit(prior.legacy, runtime, out, legacy_ids)
            results = {name: task.result() for name, task in tasks.items()}
            legacy = inherited.result()
        require(sweep.inventory(Path(temp)) == before, "original staged fixtures changed")
        require(current.check_current() == context, "live source changed during replay")
        report = {"schema": "FFBBP_DEV61_RESTORED_REPLAY_V1",
                  "parent": context, "source_sha256": lock["source_sha256"],
                  "source_files": lock["source_files"], "edition_sha256": file_digest(edition.LOCK),
                  "runner_sha256": file_digest(Path(__file__)),
                  "sweep_runner_sha256": sweep.RUNNER_SHA256,
                  "source_helper_sha256": file_digest(Path(current.__file__)),
                  "r6_sha256": recovery.R6_SHA, "native_archive_sha256": natives,
                  "prior_archive_sha256": [prior.D15, prior.D24J],
                  "supplement_count": len(supplements), "sqlite_sidecars": initialized,
                  "supplement_sha256": digest(sweep.canonical(supplements)),
                  "staged_sha256": digest(sweep.canonical(source_map)), "staged_files": len(source_map),
                  "staged_files_unchanged_observed": True,
                  "environment": sweep.environment(), "modules": results, "legacy": legacy,
                  "observation_basis": "Fresh process return codes, exact identities, and before/after inventories.",
                  "private_raw_artifacts_required_for_independent_replay": True,
                  "historical_receipts_modified": False, "host_qualified": False}
    (out / "receipt.json").write_bytes(sweep.canonical(report))
    return int(legacy["status"] != "PASS" or any(
        value != "passed" for module in results.values() for value in module["outcomes"].values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--custody", action="store_true")
    parser.add_argument("--r6", type=Path)
    parser.add_argument("--native", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    raise SystemExit(run(parser.parse_args()))
