"""Reconcile fresh DEV57 observations without promoting renewed counterparts.

The compact public archive contains exported process records. Raw logs and
restricted fixture material stay in the private campaign directory. Checking
an export verifies accounting and bindings; it is not a fresh execution.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dev57_source as current
import dev57_replay as restored
import dev57_native as native
import dev57_certificates as certificates
import dev54_custody as custody_runner
from dev55_recovery import require, parse, file_digest

sweep = restored.sweep
EVIDENCE = HERE.parent / "evidence"
ARCHIVE = EVIDENCE / "DEV57_REGRESSION.zip"
RECEIPT = EVIDENCE / "DEV57_REGRESSION.json"
HEX = re.compile(r"[0-9a-f]{64}\Z")
MEMBERS = {"public.json", "restored.json", "custody.json", "u06.json"}


def artifact_hashes(files):
    require(isinstance(files, dict) and files and all(
        isinstance(k, str) and k not in {"", ".", ".."} and "/" not in k and "\\" not in k and
        isinstance(v, str) and HEX.fullmatch(v) for k, v in files.items()), "invalid raw artifact bindings")


def module_record(row, folder):
    """Export only identities/outcomes after comparing to real raw observations."""
    artifact_hashes(row["files"])
    for name, expected in row["files"].items():
        require(file_digest(folder / name) == expected, "raw module artifact changed")
    module = row["module"]
    tag = module.removesuffix(".py").replace("/", ".")
    collection_name, xml_name = tag + ".collection.json", tag + ".xml"
    require(collection_name in row["files"] and xml_name in row["files"], "incomplete raw module export")
    collection = parse((folder / collection_name).read_bytes())
    outcomes = sweep.junit((folder / xml_name).read_bytes())
    require(collection["collected"] == row["collected"] and
            collection["collection_errors"] == row["collection_errors"] and outcomes == row["outcomes"],
            "raw observations differ from process report")
    result = {key: row[key] for key in ("module", "returncode", "timed_out", "source_unchanged",
                                      "collection_errors", "receipt_valid")}
    result.update(collected=[r["identity"] for r in collection["collected"]],
                  outcomes={key: value["outcome"] for key, value in outcomes.items()},
                  raw_artifact_sha256=dict(row["files"]))
    validate_module(result)
    return result


def validate_module(row):
    artifact_hashes(row["raw_artifact_sha256"])
    require(type(row["returncode"]) is int and type(row["timed_out"]) is bool and
            type(row["source_unchanged"]) is bool and type(row["receipt_valid"]) is bool and
            type(row["collection_errors"]) is int, "invalid process observation types")
    collection, outcomes = row["collected"], row["outcomes"]
    require(isinstance(row["module"], str) and row["module"].endswith(".py") and
            isinstance(collection, list) and all(isinstance(name, str) for name in collection) and
            isinstance(outcomes, dict) and all(isinstance(name, str) for name in outcomes),
            "invalid module/identity types")
    tag = row["module"].removesuffix(".py").replace("/", ".")
    require(set(row["raw_artifact_sha256"]) <= {tag + suffix for suffix in (".log", ".xml", ".collection.json")},
            "unknown module artifact")
    require(len(collection) == len(set(collection)) and
            set(outcomes.values()) <= {"passed", "failed", "error", "skipped"}, "ambiguous test identities/outcomes")
    valid = (row["returncode"] == int(any(v in {"failed", "error"} for v in outcomes.values()))
             and row["source_unchanged"] and not row["timed_out"] and row["collection_errors"] == 0
             and bool(collection) and set(collection) == set(outcomes))
    require(row["receipt_valid"] is valid, "process validity changed")
    if valid:
        require(set(row["raw_artifact_sha256"]) == {tag + suffix for suffix in (".log", ".xml", ".collection.json")},
                "complete process receipt lacks raw artifacts")
        prefix = tag + "::"
        require(all(name.startswith(prefix) for name in outcomes), "wrong module identity")
    return {sweep.sha(key.encode()): value for key, value in outcomes.items()} if valid else {}


def pack(root):
    """Make a reviewable export from completed current-source campaigns."""
    context = current.check_current()
    rows = restored.ledger()
    public_dir = root / "public-sweep"
    public = parse((public_dir / "report.json").read_bytes())
    require(public["finished"] is True and public["completed_modules"] == len(public["planned_modules"]) == 244,
            "public sweep unfinished")
    require(public["source_sha256"] == context["source_sha256"] and
            parse((public_dir / "source-manifest.json").read_bytes()) == current.current_inventory(),
            "public sweep used another source")
    public_export = {key: public[key] for key in ("source_sha256", "runner_sha256", "environment",
                      "finished", "completed_modules", "planned_modules", "complete_selected_collection", "selected_all_passed")}
    public_export["additional_observations"] = [
        {key: row[key] for key in ("identity", "module", "outcome", "receipt_valid")}
        for row in public["new_or_unmatched_observations"]]
    public_export["raw_report_sha256"] = file_digest(public_dir / "report.json")
    public_export["modules"] = {key: module_record(row, public_dir) for key, row in public["runs"].items()}

    replay_dir = root / "restored-final"
    replay = parse((replay_dir / "receipt.json").read_bytes())
    require(replay["source_sha256"] == context["source_sha256"] and
            replay["runner_sha256"] == file_digest(HERE / "dev57_replay.py") and
            replay["source_helper_sha256"] == file_digest(HERE / "dev57_source.py"), "restored runner/source drift")
    replay_export = dict(replay, raw_receipt_sha256=file_digest(replay_dir / "receipt.json"))
    replay_export["process_records"] = {}
    for name, row in replay["modules"].items():
        raw = parse((replay_dir / (Path(name).stem + ".json")).read_bytes())
        record = module_record(raw, replay_dir)
        require(validate_module(record) == row["outcomes"] and
                record["returncode"] == row["observed_returncode"] and
                record["source_unchanged"] is row["source_unchanged_observed"] and
                record["timed_out"] is row["timed_out_observed"] and
                record["raw_artifact_sha256"] == row["raw_artifact_sha256"], "restored process export drift")
        replay_export["process_records"][name] = record
    raw_legacy = (replay_dir / "legacy.json").read_bytes()
    require(sweep.sha(raw_legacy) == replay["legacy"]["receipt_sha256"], "legacy raw receipt changed")
    legacy = parse(raw_legacy)
    require(legacy["variant"] == "CURRENT_CANDIDATE" and legacy["status"] == replay["legacy"]["status"] and
            legacy["all_identities_accounted_for"] is True and legacy["expected"] == legacy["run"] == 109 and
            legacy["r93_differences_before"] == legacy["r93_differences_after"] and
            len(legacy["r93_differences_before"]) == replay["legacy"]["owner_differences"],
            "legacy process context differs from raw receipt")
    require({sweep.sha(("r92.tests." + key).encode()): value["outcome"]
             for key, value in legacy["identities"].items()} == replay["legacy"]["outcomes"],
            "legacy exact identities differ")

    custody_dir = root / "custody"
    custody = parse((custody_dir / "report.json").read_bytes())
    require(custody["source_sha256"] == context["source_sha256"], "custody source mismatch")
    for name, expected in custody["evidence_sha256"].items():
        require(file_digest(custody_dir / name) == expected, "custody raw evidence changed")
    outcomes = sweep.junit((custody_dir / "tests.xml").read_bytes())
    collection = parse((custody_dir / "collection.json").read_bytes())
    names = [row["identity"] for row in collection["collected"]]
    require(type(collection["collection_errors"]) is int and collection["collection_errors"] == 0 and
            len(names) == len(set(names)) == len(outcomes) and set(names) == set(outcomes) and
            parse((custody_dir / "source-manifest.json").read_bytes()) == current.current_inventory(),
            "custody collection or actual source differs")
    identities = {sweep.sha(key.encode()): row["outcome"] for key, row in outcomes.items()}
    require(set(identities) == {key for key, row in rows.items() if row["reason_key"] == "CUSTODY40_SEPARATE_CONTEXT"},
            "custody identity census changed")
    custody_export = dict(custody, outcomes=identities, raw_report_sha256=file_digest(custody_dir / "report.json"))

    u06_dir = root / "u06-final"
    u06 = parse((u06_dir / "receipt.json").read_bytes())
    require(u06["source_sha256"] == context["source_sha256"] and
            u06["runner_sha256"] == file_digest(HERE / "dev57_source.py"), "U06 runner/source drift")
    u06_export = {key: value for key, value in u06.items() if key != "execution"}
    u06_export["execution"] = module_record(u06["execution"], u06_dir)
    u06_export["raw_receipt_sha256"] = file_digest(u06_dir / "receipt.json")

    members = {"public.json": public_export, "restored.json": replay_export,
               "custody.json": custody_export, "u06.json": u06_export}
    # Validate exactly the exports that will be written, including all 8,028
    # assignments and the separate qualified-profile observations.
    result = reconcile(members)
    with ZipFile(ARCHIVE, "w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for name, value in sorted(members.items()):
            info = ZipInfo(name, (2000, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, sweep.canonical(value))
    receipt = {"schema": "FFBBP_DEV57_REGRESSION_EXPORT_V1", **context,
               "exporter_sha256": file_digest(Path(__file__)), "archive_sha256": file_digest(ARCHIVE),
               "members": {name: sweep.sha(sweep.canonical(value)) for name, value in members.items()},
               "raw_logs_published": False,
               "observation_basis": "Fresh local processes. Public export checks recorded outcomes and identity accounting; it does not rerun tests.",
               "reconciliation": result}
    RECEIPT.write_bytes(sweep.canonical(receipt))
    return result


def reconciliation_groups(rows, observations):
    """Keep disjoint first-pass contributions and retain every failed/absent slot."""
    seen = set()
    groups = {}
    for name, outcomes in observations.items():
        require(isinstance(outcomes, dict) and outcomes.keys() <= rows.keys() and
                set(outcomes.values()) <= {"passed", "failed", "error", "skipped"},
                "unknown identity or outcome in " + name)
        keys = {key for key, value in outcomes.items() if value == "passed"} - seen
        require(not keys & seen, "overlapping contribution")
        groups[name] = keys
        seen.update(keys)
    return groups, set(rows) - seen


def reconcile(members, guests=None):
    context = current.check_current()
    rows = restored.ledger()
    require(set(members) == MEMBERS, "regression member census changed")
    public, replay, custody, u06 = [members[name] for name in ("public.json", "restored.json", "custody.json", "u06.json")]
    require(all(record["source_sha256"] == context["source_sha256"] for record in (public, replay, custody, u06)),
            "substituted campaign source")
    available = sorted(p for p in current.current_inventory()
                       if p.startswith(("tests/", "tests_subset/")) and Path(p).name.startswith("test_") and p.endswith(".py"))
    require(public["finished"] is True and public["planned_modules"] == available and len(available) == 244
            and type(public["completed_modules"]) is int and public["completed_modules"] == 244 and set(public["modules"]) == set(available)
            and public["runner_sha256"] == sweep.RUNNER_SHA256, "incomplete public sweep")
    require(public["environment"]["matches_public_replay_profile"] is True, "public arithmetic profile mismatch")
    public_outcomes = {}
    additional_observations = {}
    for name, record in public["modules"].items():
        require(record["module"] == name, "public module substitution")
        actual = validate_module(record)
        if record["receipt_valid"]:
            require(actual.keys() & rows.keys() == {key for key, row in rows.items() if row["source_module"] == name},
                    "incomplete public module identity census")
        require(not public_outcomes.keys() & actual.keys(), "duplicate public outcome")
        public_outcomes.update(actual)
        for identity, outcome in record["outcomes"].items():
            identity_sha = sweep.sha(identity.encode())
            if identity_sha not in rows:
                require(identity_sha not in additional_observations, "duplicate additional observation")
                additional_observations[identity_sha] = {"identity": identity, "module": name,
                    "outcome": outcome, "receipt_valid": record["receipt_valid"]}
    expected_additional = [additional_observations[key] for key in sorted(additional_observations)]
    require(public["additional_observations"] == expected_additional,
            "additional current-source observation census changed")
    complete = all(record["receipt_valid"] for record in public["modules"].values())
    passed = complete and all(value == "passed" for value in public_outcomes.values())
    require(public["complete_selected_collection"] is complete and public["selected_all_passed"] is passed,
            "public suite status changed")

    expected_recovered = {row["source_module"] for row in rows.values()
                          if row["classification"] == "MISSING_ORIGINAL_INPUTS"
                          and row["reason_key"] not in restored.prior.EXTERNAL | {restored.prior.LEGACY}}
    require(replay["schema"] == "FFBBP_DEV57_RESTORED_REPLAY_V1" and set(replay["modules"]) == set(replay["process_records"]) == expected_recovered
            and len(expected_recovered) == 31 and
            replay["runner_sha256"] == file_digest(HERE / "dev57_replay.py") and
            replay["source_helper_sha256"] == file_digest(HERE / "dev57_source.py") and
            replay["sweep_runner_sha256"] == sweep.RUNNER_SHA256 and
            replay["r6_sha256"] == restored.recovery.R6_SHA and
            replay["staged_files_unchanged_observed"] is True and
            replay["environment"]["matches_public_replay_profile"] is True and
            replay["prior_archive_sha256"] == [restored.prior.D15, restored.prior.D24J] and
            replay["independent_acceptance"] is replay["release_authorized"] is replay["host_qualified"] is False,
            "recovered replay context changed")
    recovered_outcomes = {}
    for name, record in replay["process_records"].items():
        actual = validate_module(record)
        expected = {key for key, row in rows.items() if row["source_module"] == name}
        observed = replay["modules"][name]
        require(type(observed["observed_returncode"]) is int and
                observed["receipt_valid"] is record["receipt_valid"] and
                record["module"] == name and actual.keys() == expected and actual == observed["outcomes"]
                and record["returncode"] == observed["observed_returncode"]
                and record["source_unchanged"] is observed["source_unchanged_observed"]
                and record["timed_out"] is observed["timed_out_observed"]
                and record["raw_artifact_sha256"] == observed["raw_artifact_sha256"], "recovered module mismatch")
        require(not recovered_outcomes.keys() & actual.keys(), "duplicate recovered outcome")
        recovered_outcomes.update(actual)
    legacy = replay["legacy"]
    require(legacy["outcomes"].keys() == {key for key, row in rows.items() if row["reason_key"] == restored.prior.LEGACY}
            and Counter(legacy["outcomes"].values()) == {"passed": 107, "failed": 1, "skipped": 1}
            and legacy["status"] == "FAIL" and type(legacy["returncode"]) is int and legacy["returncode"] == 1
            and type(legacy["owner_differences"]) is int and legacy["owner_differences"] == 38,
            "legacy observation changed or promoted")

    custody_ids = {key for key, row in rows.items() if row["reason_key"] == "CUSTODY40_SEPARATE_CONTEXT"}
    require(custody["schema"] == "FFBBP_DEV54_CURRENT_SOURCE_CUSTODY40_V1" and custody["outcomes"].keys() == custody_ids and set(custody["outcomes"].values()) == {"passed"}
            and custody["counts"] == {"passed": 40} and type(custody["exit_code"]) is int and custody["exit_code"] == 0
            and custody["collected"] == custody["executed"] == 40 and custody["warnings"] == "error"
            and custody["runner_sha256"] == custody_runner.RUNNER_SHA256
            and custody["runner_helper_sha256"] == sweep.RUNNER_SHA256
            and custody["test_path"] == custody_runner.TEST
            and custody["test_sha256"] == custody_runner.PINS[custody_runner.TEST]
            and custody["fixture_sha256"] == {name: value for name, value in custody_runner.PINS.items()
                                             if name != custody_runner.TEST}
            and custody["source_unchanged_after_tests"] is custody["receipt_valid"] is True
            and custody["host_qualification"] is custody["strict_guest_receipt"] is False
            and custody["independent_acceptance"] is custody["release_authorized"] is False,
            "custody receipt changed")
    u06_outcomes = validate_module(u06["execution"])
    require(u06["schema"] == "FFBBP_DEV57_U06_V1" and u06["execution"]["module"] == "tests/test_u06_gp_graph_contract.py"
            and len(u06_outcomes) == 23 and set(u06_outcomes.values()) == {"passed"}
            and u06["runner_sha256"] == file_digest(HERE / "dev57_source.py")
            and u06["warnings_as_errors"] is u06["source_unchanged_observed"] is True
            and u06["independent_acceptance"] is u06["release_authorized"] is False,
            "U06 current profile changed")
    native_report = parse(native.SAVED.read_bytes())
    native_counts = native.validate(native_report)
    strict_native_count = native_counts["compatibility_warnings_error"].get("passed", 0)
    require(type(strict_native_count) is int and strict_native_count == 272,
            "incomplete strict compatibility profile")
    native_outcomes = {key: value for record in native_report["campaigns"]["historical_dependencies"].values()
                       for key, value in record["outcomes"].items()}
    observations = {"public_sweep": {key: value for key, value in public_outcomes.items() if key in rows}, "restored_modules": recovered_outcomes,
                    "custody": custody["outcomes"], "legacy_individual": legacy["outcomes"],
                    "gp": u06_outcomes, "native_original_dependencies": native_outcomes}
    guest_result = None
    if guests is not None:
        sys.path.insert(0, str(current.ROOT))
        from ci18 import verify
        guest_result = verify.aggregate(guests, current.SOURCE)
        expected_guest_source = verify.sha(verify.canonical(verify.sources(current.SOURCE)))
        require(guest_result["passed"] is True and guest_result["counts"] == {"passed": 18}
                and type(guest_result["identities"]) is int and guest_result["identities"] == 18
                and guest_result["source_sha256"] == expected_guest_source
                and guest_result["release_authorized"] is guest_result["acceptance_changed"] is False
                and len(sweep.strict_identities()) == 18, "current-source numerical guests failed")
        observations["numerical_guests"] = dict.fromkeys(sweep.strict_identities(), "passed")
    groups, remaining = reconciliation_groups(rows, observations)
    renewed = certificates.check()
    original_owner = parse((EVIDENCE / "DEV56_OWNER.json").read_bytes())
    caught = {sweep.sha((selector.split(".py::")[0].replace("/", ".") + "::" +
                        selector.split(".py::", 1)[1]).encode()) for selector in
              original_owner["historical_profile"]["current"]["passed_with_owner_refusal_during_call"]}
    require(len(caught) == 50 and caught <= set.union(*groups.values()), "qualified negative-control identities changed")
    pending = {name: set() for name in ("common_owner", "other_owner", "linux_host", "numerical_guests")}
    host_ids = set(native_report["host_prerequisites"]["pending_identities"])
    common = {key for key, row in rows.items() if row["reason_key"] in {"ORIGINAL_COMMON_OWNER", "N17_ORIGINAL_ABI"}}
    strict = sweep.strict_identities()
    for key in remaining:
        category = "common_owner" if key in common else "linux_host" if key in host_ids else \
                   "numerical_guests" if key in strict else "other_owner"
        pending[category].add(key)
    require(len(pending["common_owner"]) == 35 and len(pending["other_owner"]) == 4
            and len(pending["linux_host"]) == 11 and len(pending["numerical_guests"]) == (0 if guests else 18),
            "unexpected unpassed identity or lost current pass")
    require(set.union(*groups.values(), *pending.values()) == rows.keys() and
            sum(map(len, groups.values())) + sum(map(len, pending.values())) == 8028,
            "incomplete or overlapping original census")
    return {"schema": "FFBBP_DEV57_CURRENT_CENSUS_V1", **context, "frozen_identities": 8028,
            "individual_original_campaign_passes": sum(map(len, groups.values())),
            "disjoint_contributions": {key: len(value) for key, value in groups.items()},
            "remaining_counts": {key: len(value) for key, value in pending.items()},
            "remaining": {key: [rows[item]["historical_identity"] for item in sorted(value)]
                          for key, value in pending.items()},
            "additional_current_test_observations": {
                "count": len(expected_additional),
                "qualified_outcomes": dict(Counter(row["outcome"] for row in expected_additional
                                                   if row["receipt_valid"])),
                "unqualified_observations": sum(not row["receipt_valid"] for row in expected_additional)},
            "original_expected_error_passes_with_prior_source_refusal": len(caught),
            "renewed_counterpart_results": renewed,
            "native_compatibility_strict_passes": strict_native_count,
            "native_default_runtime_admission": False,
            "public_sweep_all_passed": public["selected_all_passed"], "legacy_suite": "FAIL",
            "all_original_suites_passed": False, "host_qualified": False,
            "guest_verification": guest_result}


def check(guests=None):
    context = current.check_current()
    receipt = parse(RECEIPT.read_bytes())
    require(receipt["schema"] == "FFBBP_DEV57_REGRESSION_EXPORT_V1"
            and receipt["exporter_sha256"] == file_digest(Path(__file__))
            and receipt["archive_sha256"] == file_digest(ARCHIVE)
            and receipt["raw_logs_published"] is False
            and receipt["release_authorized"] is receipt["independent_acceptance"] is False,
            "regression export context changed")
    require(all(receipt[key] == value for key, value in context.items()) and
            receipt["production_source_unchanged"] is True, "top-level source context changed")
    with ZipFile(ARCHIVE) as archive:
        entries = archive.infolist()
        require(len(entries) == len(MEMBERS) and {e.filename for e in entries} == MEMBERS
                and sum(e.file_size for e in entries) < 16 * 1024 * 1024, "invalid regression archive")
        raw = {name: archive.read(name) for name in MEMBERS}
    require(receipt["members"] == {name: sweep.sha(value) for name, value in raw.items()}, "regression member digest changed")
    members = {name: parse(value) for name, value in raw.items()}
    require(all(raw[name] == sweep.canonical(value) for name, value in members.items()), "noncanonical process export")
    local = reconcile(members)
    require(receipt["reconciliation"] == local, "stored current census changed")
    return reconcile(members, guests) if guests is not None else local


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--pack", type=Path, help="private root containing completed DEV57 campaigns")
    modes.add_argument("--check", action="store_true")
    modes.add_argument("--guests", type=Path)
    args = parser.parse_args()
    result = pack(args.pack) if args.pack else check(args.guests)
    sys.stdout.buffer.write(sweep.canonical(result))
