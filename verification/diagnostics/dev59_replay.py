"""Observe DEV59 on the recovered original fixtures without changing old receipts.

Original restricted fixtures and all raw stdout/JUnit remain outside Git. This
runner records real return codes and before/after inventories; the public
receipt is a record of these observations, not an independent attestation.
"""
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import csv
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dev59_source as current
import dev56_replay as prior
from dev55_recovery import digest, file_digest, parse, require

sweep, recovery = prior.sweep, prior.recovery


def ledger():
    require(file_digest(prior.CSV) == prior.CSV_SHA and
            file_digest(prior.CATALOG) == prior.CATALOG_SHA, "historical ledger changed")
    with prior.CSV.open(newline="") as stream:
        rows = {r["frozen_identity_sha256"]: r for r in csv.DictReader(stream)}
    require(len(rows) == 8028 and set(rows) ==
            {r["frozen_identity_sha256"] for r in sweep.historical()}, "historical census changed")
    return rows


def stage(runtime, r6):
    """Use current public bytes and only verified, previously missing originals."""
    current.check_current()
    recovery.audit(r6, prior.ORIGINAL, prior.CATALOG)
    target = runtime / "source"
    public = current.current_inventory()
    shutil.copytree(current.SOURCE, target,
                    ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache", "*.pyc"))
    require(sweep.inventory(target) == public, "current source changed while copying")
    supplements = {}
    with zipfile.ZipFile(r6) as archive:
        prefix, files = recovery.verify_members(archive, recovery.MANIFEST_SHA)
        for path, expected in files.items():
            if path.startswith("source/"):
                rel = path[7:]
                if rel in public or Path(rel).suffix.lower() not in {
                        ".json", ".jsonl", ".sqlite", ".md", ".txt", ".log", ".xml", ".exit", ".pid", ".pdf"}:
                    continue
                supplements[rel] = expected
            elif path.startswith("regression/legacy/"):
                if path.endswith(".py"):
                    prior.write_verified(runtime, path,
                                         (current.ROOT / "runtime" / path).read_bytes(), expected)
                    continue
            elif not (path.startswith("regression/fixtures/") or path == "records/programme_r93.json"):
                continue
            prior.write_verified(runtime, path, archive.read(prefix + path), expected)
    require(sweep.inventory(target) == public | supplements, "staged source inventory mismatch")
    # Initialize the original read-only WAL databases before measuring the
    # complete staged tree. No journal contents or records are replaced.
    for rel in supplements:
        if rel.endswith(".sqlite") and rel.startswith(("evidence/n32/", "evidence/n33/")):
            db = target / rel
            connection = sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)
            try:
                connection.execute("SELECT count(*) FROM sqlite_master").fetchone()
            finally:
                connection.close()
            require(file_digest(db) == supplements[rel] and
                    Path(str(db) + "-wal").stat().st_size == 0, "database changed during initialization")
    return supplements


def run(args):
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
    with tempfile.TemporaryDirectory(prefix="ffbbp-dev59-restored-") as temp:
        runtime = Path(temp) / "runtime"
        source = runtime / "source"
        supplements = stage(runtime, args.r6)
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
        report = {"schema": "FFBBP_DEV59_RESTORED_REPLAY_V1", **context,
                  "runner_sha256": file_digest(Path(__file__)),
                  "sweep_runner_sha256": sweep.RUNNER_SHA256,
                  "source_helper_sha256": file_digest(HERE / "dev59_source.py"),
                  "r6_sha256": recovery.R6_SHA, "native_archive_sha256": natives,
                  "prior_archive_sha256": [prior.D15, prior.D24J],
                  "supplement_count": len(supplements),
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
    parser.add_argument("--r6", type=Path, required=True)
    parser.add_argument("--native", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    raise SystemExit(run(parser.parse_args()))
