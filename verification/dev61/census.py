"""Audit private raw reruns. Keep every profile separate and compare only overlapping IDs.

    python -I -B verification/dev61/census.py --baseline BASE --out NEW_DIR
        [--staged-public SWEEP] [--staged-overlay RESTORED] [--staged-custody CUSTODY]

BASE contains public/, restored/ and custody/. Keep each runner's original files together.
A staged public sweep may select modules. A staged restored directory may contain only
per-module artifacts, in which case there is no assertion of an authenticated source
or legacy result. --allow-partial is for progress snapshots during a sweep. A blank
comparison cell means out of scope or still pending. No row substitutes a passing
profile for another's failure. A successful exit confirms accounting only.
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "diagnostics"))
import dev54_custody as custody
import dev59_full_regression as full
import dev59_replay as recovery
import dev60_baseline as baseline
from dev55_recovery import digest, file_digest, parse, require

sweep, raw = recovery.sweep, full.exports
LEGACY = "LEGACY109_ORIGINAL_CONTEXT"
CUSTODY = "CUSTODY40_SEPARATE_CONTEXT"
CONTEXTS = ("public", "restored", "legacy", "custody")
KEY = "frozen_identity_sha256"


def read(path):
    return parse(path.read_bytes())


def identity(name):
    return digest(name.encode())


def cause(status, detail):
    """Use observed diagnostics, never infer a cause from a historical label."""
    if status in {"passed", "historical_overlay_inputs_required"}:
        return ""
    if status == "unobserved":
        errors = [line[2:].strip() for line in detail.splitlines() if line.startswith("E ")]
        detail = errors[-1] if errors else "no matching observation"
    detail = re.sub(r"(?:/[^\s'\"]+)+/source/", "source/", detail)
    detail = " ".join(detail.split())
    return detail[:320] or status


def public(folder, rows, historical, partial, is_base):
    data = (folder / "report.json").read_bytes()
    report, manifest = parse(data), read(folder / "source-manifest.json")
    plan = read(folder / "plan.json")
    modules, runs = report["planned_modules"], report["runs"]
    available = {m for m in manifest if m.startswith(("tests/", "tests_subset/"))
                 and Path(m).name.startswith("test_") and m.endswith(".py")}
    require(report["schema"] == sweep.SCHEMA and report["runner_sha256"] == sweep.RUNNER_SHA256
            and report["source_sha256"] == plan["source_sha256"] == digest(sweep.canonical(manifest))
            and report["source_files"] == len(manifest)
            and report["r8_identities_sha256"] == file_digest(sweep.R8 / "identities.csv"),
            "unexpected sweep runner, manifest or ledger")
    require(modules == plan["selected_modules"] and len(set(modules)) == len(modules)
            and runs.keys() <= set(modules) <= available and report["completed_modules"] == len(runs),
            "module plan mismatch")
    require(partial or (report["finished"] is True and set(modules) == runs.keys()), "unfinished sweep")
    if is_base:
        require(report["source_sha256"] == baseline.SOURCE and set(modules) == available and len(modules) == 244,
                "expected full frozen source sweep")
    for module, run in runs.items():
        require(run["module"] == module and run["source_unchanged"] is True and run["timed_out"] is False,
                "incomplete process " + module)
        raw.module_record(run, folder)
    full.checked_totals(report, historical)
    reasons = {}
    incomplete = {}
    for module, run in runs.items():
        if not run["receipt_valid"]:
            log = module[:-3].replace("/", ".") + ".log"
            require(log in run["files"], "missing collection log")
            reasons[module] = (folder / log).read_text(errors="replace")
            incomplete[module] = cause("unobserved", reasons[module])
    result = {}
    for entry in report["historical_identities"]:
        key, status = entry[KEY], entry["current_outcome"]
        module = rows[key]["source_module"]
        if module and module not in runs:
            continue
        if entry["observed_identity"]:
            require(identity(entry["observed_identity"]) == key, "wrong observed ID")
        result[key] = (status, cause(status, entry["detail"] or reasons.get(module, "")))
    return result, {"source_sha256": report["source_sha256"], "report_sha256": digest(data),
                    "environment_sha256": digest(sweep.canonical(report["environment"])),
                    "finished": report["finished"], "planned": len(modules), "attempted": len(runs),
                    "invalid_collections": incomplete,
                    "unmatched_outside_ledger": len(report["new_or_unmatched_observations"])}


def inherited(folder, rows, binding):
    data = (folder / "legacy.json").read_bytes()
    report = parse(data)
    require(report["variant"] == "CURRENT_CANDIDATE" and report["all_identities_accounted_for"] is True
            and report["expected"] == report["run"] == 109 and report["original_source_hashes_checked_before_and_after"] == 2918
            and report["r93_differences_before"] == report["r93_differences_after"], "wrong legacy execution")
    outcomes = {identity("r92.tests." + k): (v["outcome"], cause(v["outcome"], v.get("reason", "")))
                for k, v in report["identities"].items()}
    require(outcomes.keys() == {k for k, v in rows.items() if v["reason_key"] == LEGACY}
            and Counter(x[0] for x in outcomes.values()) == Counter(passed=report["passed"], failed=report["failed"],
                                                                    error=report["errors"], skipped=report["skipped"]),
            "legacy results differ")
    if binding:
        require(digest(data) == binding["receipt_sha256"] and report["status"] == binding["status"]
                and len(report["r93_differences_before"]) == binding["owner_differences"]
                and {k: v[0] for k, v in outcomes.items()} == binding["outcomes"], "legacy receipt differs")
    return outcomes, digest(data)


def check_sidecars(files):
    """The three verified SQLite inputs each get a shared memory file and an empty log."""
    databases = ("n32/N32_SIGNED_EPOCH_1", "n32/N32_SIGNED_EPOCH_2", "n33/N33_GOVERNED_JOURNAL")
    paths = {f"evidence/{db}.sqlite-{suffix}" for db in databases for suffix in ("shm", "wal")}
    require(files.keys() == paths and all(
        value == digest(b"") if key.endswith("-wal") else
        isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value) and value != digest(b"")
        for key, value in files.items()), "invalid SQLite sidecars")


def check_edition_receipt(record, frozen):
    lock = read(HERE / "source.json")
    check_sidecars(record["sqlite_sidecars"])
    same = ("sweep_runner_sha256", "source_helper_sha256", "prior_archive_sha256",
            "native_archive_sha256", "supplement_count")
    require(record["schema"] == "FFBBP_DEV61_RESTORED_REPLAY_V1"
            and record["runner_sha256"] == file_digest(HERE / "restored.py")
            and record["edition_sha256"] == file_digest(HERE / "source.json")
            and record["source_sha256"] == lock["source_sha256"] and record["source_files"] == lock["source_files"]
            and record["staged_files"] == lock["source_files"] + frozen["supplement_count"] + 6
            and record["modules"].keys() == frozen["process_records"].keys()
            and all(record[k] == frozen[k] for k in same), "wrong restored edition")


def overlay(folder, rows, is_base):
    results, details = {}, {}
    receipt = folder / "receipt.json"
    frozen = baseline.saved()[1]["restored.json"]
    modules = {}
    if receipt.is_file():
        record = read(receipt)
        require(record["staged_files_unchanged_observed"] is True and record["r6_sha256"] == frozen["r6_sha256"]
                and record["supplement_sha256"] == frozen["supplement_sha256"], "bad restored-source receipt")
        modules = record["modules"]
        require(modules and (folder / "legacy.json").is_file(), "missing restored modules or legacy receipt")
        if is_base:
            fields = ("source_sha256", "staged_sha256", "runner_sha256", "sweep_runner_sha256", "source_helper_sha256",
                      "prior_archive_sha256", "native_archive_sha256", "supplement_count")
            require(all(record[k] == frozen[k] for k in fields) and modules.keys() == frozen["process_records"].keys(),
                    "wrong baseline overlay")
        else:
            check_edition_receipt(record, frozen)
        details.update(receipt_sha256=file_digest(receipt), source_sha256=record["source_sha256"])
    else:
        require(not is_base, "missing baseline restored receipt")
        details.update(source_sha256=None, source_binding="per-module artifacts only")
    if (folder / "legacy.json").is_file() or is_base:
        results["legacy"], details["legacy_sha256"] = inherited(folder, rows, record["legacy"] if modules else None)
    pins, outcomes = {}, {}
    for path in sorted(folder.glob("test_*.json")):
        row = read(path)
        module = row["module"]
        require(module in frozen["process_records"] and module not in pins and path.stem == Path(module).stem,
                "unrecognized restored module")
        pins[module] = file_digest(path)
        run = raw.module_record(row, folder)
        require(run["receipt_valid"], "incomplete restored execution " + module)
        observed = raw.validate_module(run)
        require(observed.keys() == {k for k, v in rows.items() if v["source_module"] == module},
                "restored identity mismatch")
        if modules:
            bound = modules[module]
            require(bound["receipt_valid"] is True and bound["outcomes"] == observed
                    and bound["raw_artifact_sha256"] == row["files"] and bound["observed_returncode"] == row["returncode"]
                    and bound["source_unchanged_observed"] is True and bound["timed_out_observed"] is False,
                    "restored receipt mismatch")
        for name, value in row["outcomes"].items():
            status = value["outcome"]
            outcomes[identity(name)] = (status, cause(status, value["detail"]))
    require((pins or "legacy" in results) and (not modules or modules.keys() == pins.keys()), "incomplete overlay")
    if outcomes:
        results["restored"] = outcomes
    details["module_records_sha256"] = digest(sweep.canonical(pins))
    return results, details


def custody_cases(folder, rows, source):
    report = read(folder / "report.json")
    pins = report["evidence_sha256"]
    require(set(pins) == {"tests.xml", "pytest.log", "collection.json", "identities.json", "source-manifest.json"},
            "unexpected custody artifacts")
    for name, pin in pins.items():
        require(file_digest(folder / name) == pin, "artifact hash mismatch " + name)
    require(report["source_sha256"] == pins["source-manifest.json"] and (not source or report["source_sha256"] == source)
            and report["runner_sha256"] == custody.RUNNER_SHA256 and report["runner_helper_sha256"] == sweep.RUNNER_SHA256
            and report["source_unchanged_after_tests"] is True and report["receipt_valid"] is True
            and report["test_sha256"] == custody.PINS[custody.TEST], "wrong custody source or runner")
    xml = sweep.junit((folder / "tests.xml").read_bytes())
    collection = read(folder / "collection.json")
    listed = read(folder / "identities.json")
    result = {identity(name): (r["outcome"], cause(r["outcome"], r["detail"])) for name, r in xml.items()}
    require(collection["collection_errors"] == 0 and len(collection["collected"]) == len(listed) == len(xml) == 40
            and {v["identity"] for v in collection["collected"]} == xml.keys()
            and result.keys() == {k for k, v in rows.items() if v["reason_key"] == CUSTODY}
            and {r[KEY] for r in listed} == result.keys()
            and all(identity(r["identity"]) == r[KEY] and result[r[KEY]][0] == r["outcome"] for r in listed)
            and Counter(v[0] for v in result.values()) == report["counts"], "custody census changed")
    return result, file_digest(folder / "report.json")


def module_name(row):
    return row["source_module"] or row["historical_identity"].split("::")[0]


def comparison(rows, base, staged):
    """Report only like-for-like dispositions. Keep unattempted modules out of transition counts."""
    records, shifts = [], []
    profiles = {}
    for scope in CONTEXTS:
        left, right = base[scope], staged.get(scope, {})
        common = left.keys() & right.keys()
        transitions, losses = Counter(), Counter()
        for key in sorted(common):
            a, b = left[key][0], right[key][0]
            transitions[a + " -> " + b] += 1
            if a == b:
                continue
            row = rows[key]
            module = module_name(row)
            if a == "passed":
                losses[module, b, right[key][1]] += 1
            shifts.append({"context": scope, KEY: key, "module": module, "historical_identity": row["historical_identity"],
                           "baseline": a, "staged": b, "baseline_detail": left[key][1], "staged_detail": right[key][1]})
        profiles[scope] = {"baseline": dict(Counter(v[0] for v in left.values())),
                           "staged": dict(Counter(v[0] for v in right.values())),
                           "compared": len(common), "transitions": dict(transitions),
                           "baseline_only": len(left) - len(common), "staged_only": len(right) - len(common),
                           "new_losses": sum(losses.values()),
                           "new_losses_by_module": [{"module": m, "outcome": b, "cause": detail, "count": n}
                                                    for (m, b, detail), n in sorted(losses.items())]}
    for key, row in sorted(rows.items()):
        record = {KEY: key, "historical_identity": row["historical_identity"], "module": module_name(row),
                  "historical_reason_key": row["reason_key"]}
        for side, evidence in (("baseline", base), ("staged", staged)):
            for scope in CONTEXTS:
                tag = side + "_" + scope
                record[tag], record[tag + "_detail"] = evidence.get(scope, {}).get(key, ("", ""))
        records.append(record)
    return records, shifts, profiles


def write_csv(path, records, fields):
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for row in records:
            writer.writerow({k: "'" + v if v.lstrip().startswith(("=", "+", "-", "@")) else v
                             for k, v in row.items()})


def audit(args):
    rows = recovery.ledger()
    historical = sweep.historical()
    require(len(rows) == len(historical) == 8028 and all(
        rows[r[KEY]]["historical_identity"] == r["test_identity"] for r in historical), "wrong frozen ledger")
    base, staged, sources = {}, {}, {}
    base["public"], sources["baseline_public"] = public(args.baseline / "public", rows, historical,
                                                       args.allow_partial, True)
    recovered, sources["baseline_overlay"] = overlay(args.baseline / "restored", rows, True)
    base.update(recovered)
    base["custody"], sources["baseline_custody_sha256"] = custody_cases(args.baseline / "custody", rows, baseline.SOURCE)
    require(len(base["restored"]) == 970 and len(base["legacy"]) == 109 and len(base["custody"]) == 40
            and (args.allow_partial or base["public"].keys() == rows.keys()), "incomplete baseline")
    source = None
    if args.staged_public:
        staged["public"], info = public(args.staged_public, rows, historical, args.allow_partial, False)
        sources["staged_public"] = info
        source = info["source_sha256"]
        info["matches_edition_lock"] = source == read(HERE / "source.json")["source_sha256"]
        info["same_environment_as_baseline"] = (info["environment_sha256"] ==
                                                sources["baseline_public"]["environment_sha256"])
    if args.staged_overlay:
        recovered, info = overlay(args.staged_overlay, rows, False)
        if source and info["source_sha256"]:
            require(source == info["source_sha256"], "staged overlay and public sweep have different sources")
        sources["staged_overlay"] = info
        staged.update(recovered)
    if args.staged_custody:
        staged["custody"], sources["staged_custody_sha256"] = custody_cases(args.staged_custody, rows, source)
    records, shifts, profiles = comparison(rows, base, staged)
    out = args.out.resolve()
    require(not out.exists() and not out.is_relative_to(sweep.ROOT), "use a new external evidence directory")
    out.mkdir(mode=0o700, parents=True)
    write_csv(out / "identities.csv", records, list(records[0]))
    fields = ["context", KEY, "module", "historical_identity", "baseline", "staged", "baseline_detail", "staged_detail"]
    write_csv(out / "changes.csv", shifts, fields)
    write_csv(out / "losses.csv", [row for row in shifts if row["baseline"] == "passed"], fields)
    summary = {"schema": "FFBBP_DEV61_PRIVATE_CENSUS_V1", "frozen_ids": len(rows),
               "checker_sha256": file_digest(__file__), "frozen_ledger_sha256": recovery.prior.CSV_SHA,
               "evidence": sources, "profiles": profiles,
               "partial_sweep": any(not info["finished"] for key, info in sources.items() if key.endswith("_public")),
               "table_sha256": {p.name: file_digest(p) for p in out.glob("*.csv")},
               "passes_transferred": 0, "release_authorized": False, "independent_acceptance": False}
    (out / "summary.json").write_bytes(sweep.canonical(summary))
    print(json.dumps({"frozen_ids": len(rows), "partial_sweep": summary["partial_sweep"],
                      "profiles": {k: {"baseline": v["baseline"], "staged": v["staged"],
                                       "compared": v["compared"], "new_losses": v["new_losses"]}
                                   for k, v in profiles.items()}}, indent=2, sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--staged-public", type=Path)
    parser.add_argument("--staged-overlay", type=Path)
    parser.add_argument("--staged-custody", type=Path)
    parser.add_argument("--allow-partial", action="store_true", help="snapshot unfinished public sweeps")
    try:
        audit(parser.parse_args())
    except (OSError, KeyError, ValueError, TypeError) as error:
        raise SystemExit("Census refused: " + str(error))
