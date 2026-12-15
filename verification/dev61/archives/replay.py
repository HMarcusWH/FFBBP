"""Reconcile four historical byte-identity checks without changing the source or the ledger."""
from __future__ import annotations

import argparse
from collections import Counter
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "diagnostics"))
import dev59_replay as restored
import dev60_baseline as baseline
import dev60_owners as owners
from dev55_recovery import digest, file_digest, parse, require

MAP_PIN = "d9a90921f95136cc0fb39aa1a11fe53781eaba386ca5d5521df867e011dfa659"
R92_TEST = "regression/legacy/fixtures/r93/tests/test_r92.py"
R92_PIN = "2ba145427f8740e462e94345d34afd5051cc50ef91216025e6d9ed9a93ad7855"
LEGACY = "r92.tests."
HOST = LEGACY + "test_r92_process.Process::test_09_actual_kernel_cgroup_refuses_non_delegated_host"
U01 = "tests.test_u01_branch_integration::"
DISPUTED = {
    U01 + "test_all_2724_mathematical_source_paths_are_unchanged",
    U01 + "test_all_62_product_additions_are_exact_and_conflict_is_explicit",
    U01 + "test_canonical_backlog_acceptance_and_release_guard_are_unchanged",
    LEGACY + "test_r92.R92::test_01_parent_2911_immutable",
}


def fingerprint(data):
    return digest(baseline.canonical(data))


def validate(outcomes, expected, parent):
    """Match identities and dispositions. Counts alone cannot identify a valid run."""
    require(len(expected) == 135 and DISPUTED | {HOST} <= expected, "wrong census")
    require(outcomes.keys() == expected, "missing or extra identity")
    wanted = {k: "failed" if not parent and k in DISPUTED else "passed" for k in expected}
    if outcomes[HOST] == "skipped":
        wanted[HOST] = "skipped"
    require(wanted == outcomes, "unexpected disposition")
    return {"outcomes_sha256": fingerprint(outcomes), "counts": dict(Counter(outcomes.values())),
            "disputed": {digest(k.encode()): outcomes[k] for k in DISPUTED}}


def public_check():
    census, records, prior = baseline.saved()
    maps = (baseline.OUT / "owner-maps.json").read_bytes()
    require(digest(maps) == MAP_PIN, "owner receipt changed")
    reference = parse(maps)
    require(reference["archives_sha256"] == owners.ARCHIVES and
            restored.current.check_current()["source_sha256"] == reference["source_sha256"] == baseline.SOURCE
            and file_digest(baseline.ROOT / "runtime" / R92_TEST) == R92_PIN, "source changed")
    saved = records["restored.json"]
    history = saved["process_records"][owners.U01_TEST]["outcomes"].copy()
    require(len(history) == 26 and len(saved["legacy"]["outcomes"]) == 109, "scope changed")
    for key, value in saved["legacy"]["outcomes"].items():
        name = census[key]["historical_identity"]
        require(name.startswith(LEGACY) and digest(name.encode()) == key, "wrong inherited identity")
        history[name] = value
    # Parameterized CSV display names are redacted. Bind the raw names via their frozen digests.
    expected = set(history)
    require({digest(k.encode()) for k in expected} == {key for key, row in census.items()
            if row["reason_key"] in {"LEGACY109_ORIGINAL_CONTEXT", "U01_ORIGINAL_SOURCE_MAPS"}},
            "unexpected historical identity")
    require({digest(k.encode()) for k in DISPUTED} <= set(prior["remaining_identity_sha256"]["other_owner"]),
            "four original obligations changed")
    differences = {k: [reference[k][field] for field in ("matched", "different", "missing")]
                   for k in ("r84", "product_additions_after_allowed_port", "r91_parent", "r93")}
    require(differences == {"r84": [2709, 14, 1], "product_additions_after_allowed_port": [59, 3, 0],
                            "r91_parent": [2874, 36, 1], "r93": [2880, 37, 1]}
            and saved["legacy"]["owner_differences"] == 38, "historical differences changed")
    return expected, {"source_sha256": baseline.SOURCE, "owner_maps_sha256": MAP_PIN,
                      "archive_sha256": owners.ARCHIVES, "matched_changed_missing": differences,
                      "saved_restored_comparison": validate(history, expected, False),
                      "private_replay_executed": False, "passes_transferred": 0,
                      "host_qualified": False, "release_authorized": False}


def run(root, *args):
    env = restored.current.sanitized_environment()
    env["TMPDIR"] = str(root.parent)
    return subprocess.run([sys.executable, "-I", "-B", *args], env=env, cwd=root,
                          capture_output=True, timeout=1200)


def u01(source, parent):
    xml = source.parent / "u01.xml"
    cmd = "import os,sys,pytest; sys.path.insert(0,os.getcwd()); raise SystemExit(pytest.main(sys.argv[1:]))"
    result = run(source, "-c", cmd, "-q", "--tb=short", "-p", "no:cacheprovider",
                 "--junitxml=" + str(xml), owners.U01_TEST)
    require(result.returncode == (0 if parent else 1), "unexpected U01 exit")
    return {k: v["outcome"] for k, v in restored.sweep.junit(xml.read_bytes()).items()}


def legacy(root, parent):
    result = run(root, "regression/legacy/run.py", *(["--parent"] if parent else []))
    require(result.returncode == (0 if parent else 1), "unexpected inherited exit")
    data = parse(result.stdout)
    before = data["r93_differences_before"]
    require(data["variant"] == ("R93_EXACT_2918" if parent else "CURRENT_CANDIDATE")
            and data["all_identities_accounted_for"] is True and data["run"] == data["expected"] == 109
            and data["original_source_hashes_checked_before_and_after"] == 2918
            and before == data["r93_differences_after"] and len(before) == (0 if parent else 38),
            "inherited replay drift")
    rows = {LEGACY + k: v for k, v in data["identities"].items()}
    if rows[HOST]["outcome"] == "skipped":
        require(rows[HOST]["reason"].startswith("no cgroup2 mount present"), "unexpected skip reason")
    return {k: v["outcome"] for k, v in rows.items()}


def original(paths, expected):
    with tempfile.TemporaryDirectory() as work, ZipFile(paths["u01"]) as archive:
        src = Path(work) / "source"
        frozen = parse(archive.read("CONTRACTS/CANDIDATE_FROZEN_SOURCE_MAP.json"))
        raw = archive.read("CANDIDATE_SOURCE.zip")
        require(digest(raw) == parse((baseline.OUT / "owner-maps.json").read_bytes())["u01_source_zip_sha256"],
                "U01 candidate changed")
        with ZipFile(io.BytesIO(raw)) as z:
            for name, pin in frozen.items():
                restored.prior.write_verified(src, name, z.read(name), pin)
        require(len(frozen) == 2792 and restored.sweep.inventory(src) == frozen, "U01 stage changed")
        observations = u01(src, True)
        require(restored.sweep.inventory(src) == frozen, "U01 owner changed during replay")
    with tempfile.TemporaryDirectory() as work, ZipFile(paths["r6"]) as archive:
        root = Path(work) / "runtime"
        prefix, files = restored.recovery.verify_members(archive, restored.recovery.MANIFEST_SHA)
        for name, pin in files.items():
            if name.startswith(("source/", "parent/", "regression/legacy/")) or name == "records/programme_r93.json":
                if name.startswith("regression/legacy/") and name.endswith(".py"):
                    require(file_digest(baseline.ROOT / "runtime" / name) == pin, "inherited program changed")
                restored.prior.write_verified(root, name, archive.read(prefix + name), pin)
        observations.update(legacy(root, True))
    return validate(observations, expected, True)


def compare(paths, expected):
    with tempfile.TemporaryDirectory() as work:
        root = Path(work) / "runtime"
        restored.stage(root, paths["r6"])
        source = root / "source"
        before = restored.sweep.inventory(source)
        observations = u01(source, False)
        observations.update(legacy(root, False))
        require(restored.sweep.inventory(source) == before, "restored source changed during replay")
        return validate(observations, expected, False)


def replay(paths):
    expected, report = public_check()
    if paths:
        require(paths.keys() == owners.ARCHIVES.keys(), "provide all five archives together")
        require(not Path(tempfile.gettempdir()).resolve().is_relative_to(baseline.ROOT),
                "use an external temporary directory")
        require(fingerprint(owners.inspect(paths)) == MAP_PIN, "owner maps differ")
        frozen = report.copy()
        report["exact_owners"] = original(paths, expected)
        report["restored_current"] = compare(paths, expected)
        require(public_check() == (expected, frozen)
                and all(file_digest(p) == owners.ARCHIVES[k] for k, p in paths.items()), "input drift")
        report["private_replay_executed"] = True
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in owners.ARCHIVES:
        parser.add_argument("--" + key, type=Path)
    supplied = {k: v for k, v in vars(parser.parse_args()).items() if v}
    print(json.dumps(replay(supplied), sort_keys=True, indent=2))
