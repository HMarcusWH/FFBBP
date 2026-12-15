"""Export and reconcile fresh DEV59 campaigns, retaining every unavailable scope.

Only process identities, outcomes and hashes are public. Original fixtures,
custody journals, keys and raw private logs remain at their execution owner.
Checking this export reconstructs its accounting; it is not a new experiment.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dev54_custody as custody_runner
import dev54_regression as sweep
import dev57_reconcile as exports
import dev59_full_regression as full
import dev59_native as native
import dev59_reconcile as ledger
import dev59_replay as restored
import dev59_source as source
from dev55_recovery import require, parse, file_digest

RECEIPT = HERE.parent / "evidence/DEV59_CAMPAIGNS.json"
ARCHIVE = HERE.parent / "evidence/DEV59_CAMPAIGNS.zip"
CORE = {"public.json", "restored.json", "custody.json", "native.json"}
OPTIONAL = {"u06.json", "host_guest.json"}


def validate_context(record, context, full_context=True):
    required = set(context) if full_context else {
        "source_files", "source_sha256", "independent_acceptance", "release_authorized"}
    require(required <= record.keys() and
            all(type(record[key]) is type(value) and record[key] == value
                for key, value in context.items() if key in record),
            "campaign source, parent or authority context changed")


def validate_custody(record, expected, context):
    """Reconstruct custody pass conditions before awarding identity credit."""
    require(record["schema"] == "FFBBP_DEV54_CURRENT_SOURCE_CUSTODY40_V1" and
            record["runner_sha256"] == custody_runner.RUNNER_SHA256 and
            record["runner_helper_sha256"] == sweep.RUNNER_SHA256 and
            record["source_sha256"] == context["source_sha256"] and
            type(record["source_files"]) is int and record["source_files"] == context["source_files"],
            "custody source or runner changed")
    require(record["test_path"] == custody_runner.TEST and
            record["test_sha256"] == custody_runner.PINS[custody_runner.TEST] and
            record["fixture_sha256"] == {path: digest for path, digest in custody_runner.PINS.items()
                                          if path != custody_runner.TEST} and
            record["r8_identities_sha256"] == file_digest(source.ROOT / "runtime/evidence/r8/identities.csv"),
            "custody original test/fixture identity changed")
    require(all(type(record[key]) is int and record[key] == value for key, value in
                (("exit_code", 0), ("collected", 40), ("executed", 40),
                 ("timeout_seconds", custody_runner.TIMEOUT_SECONDS))) and
            record["warnings"] == "error" and record["source_unchanged_after_tests"] is True and
            record["disposable_test_tree_removed"] is True,
            "custody process or collection incomplete")
    require(record["command"] == [
                "<current-python>", "-B", "-m", "pytest", "-p", "no:cacheprovider",
                "-p", "dev54_collection_plugin", "--rootdir=.", "--tb=short", "-q",
                "--junitxml=<evidence>/tests.xml", "--basetemp=<disposable-stage>/pytest-temp",
                "r93_overlay/tests/test_r93_custody.py", "-W", "error"],
            "custody recorded command differs")
    require(all(record[key] is False for key in (
                "source_sweep_overlay_count_changed", "original_8028_requalification",
                "strict_guest_receipt", "host_qualification", "independent_acceptance", "release_authorized")),
            "custody authority or observation scope changed")
    require(record["receipt_valid"] is True and record["status"] == "PASS_CURRENT_SOURCE_ONLY" and
            record["outcomes"].keys() == expected and len(expected) == 40 and
            set(record["outcomes"].values()) == {"passed"} and record["counts"] == {"passed": 40},
            "custody campaign incomplete")
    exports.artifact_hashes(record["evidence_sha256"])
    require(set(record["evidence_sha256"]) == {
                "source-manifest.json", "collection.json", "tests.xml", "pytest.log", "identities.json"} and
            record["evidence_sha256"]["source-manifest.json"] == context["source_sha256"] and
            isinstance(record["raw_report_sha256"], str) and exports.HEX.fullmatch(record["raw_report_sha256"]),
            "custody raw evidence binding incomplete")
    return record["outcomes"]


def validate_gp(record, expected, context, reference):
    """Bind optional U06 credit to its admitted profile and valid process."""
    validate_context(record, context)
    profile = reference["profile"]
    wheels = parse((HERE.parent / "evidence/DEV54_NATIVE_WHEELS.json").read_bytes())["distributions"]
    require(profile["requirements_sha256"] == file_digest(source.ROOT / "runtime/requirements-native-dev54.txt") and
            profile["wheels_sha256"] == file_digest(HERE.parent / "evidence/DEV54_NATIVE_WHEELS.json") and
            profile["distributions"] == {row["name"]: row["version"] for row in wheels},
            "U06 reference profile differs from current pinned requirements")
    require(sweep.canonical(record.get("profile")) == sweep.canonical(profile) and
            sweep.canonical(record.get("original_admission_comparison")) ==
            sweep.canonical(reference["original_admission_comparison"]),
            "U06 profile or original native admission comparison changed")
    require(record["schema"] == "FFBBP_DEV59_U06_V1" and
            record["runner_sha256"] == file_digest(HERE / "dev59_source.py") and
            record["source_unchanged_observed"] is record["warnings_as_errors"] is True and
            record["execution"]["module"] == "tests/test_u06_gp_graph_contract.py",
            "U06 source or execution context changed")
    # validate_module recomputes receipt validity from collection, return code,
    # unchanged source and timeout observations. Requiring all 23 pass outcomes
    # therefore also requires exit zero, a complete receipt and no timeout.
    outcomes = exports.validate_module(record["execution"])
    require(outcomes.keys() == expected and len(expected) == 23 and
            set(outcomes.values()) == {"passed"}, "incomplete U06 campaign")
    return outcomes


def reconcile(members):
    context = source.check_current()
    rows_list, _, frozen = ledger.frozen()
    rows = {r["frozen_identity_sha256"]: r for r in rows_list}
    require(CORE <= members.keys() <= CORE | OPTIONAL, "unexpected campaign member census")
    public, replay, custody, native_report = (
        members["public.json"], members["restored.json"], members["custody.json"], members["native.json"])
    for record in (public, replay):
        validate_context(record, context)
    validate_context(custody, context, full_context=False)
    available = sorted(p for p in source.current_inventory() if p.startswith(("tests/", "tests_subset/"))
                       and Path(p).name.startswith("test_") and p.endswith(".py"))
    require(public["schema"] == "FFBBP_DEV59_FULL_SOURCE_ACCOUNTING_V1" and
            public["sweep_runner_sha256"] == sweep.RUNNER_SHA256 and
            public["accounting_checker_sha256"] == file_digest(HERE / "dev59_full_regression.py") and
            public["environment"]["matches_public_replay_profile"] is True and
            public["raw_logs_published"] is False and
            public["complete_module_selection"] is True and public["modules_attempted"] == 244 and
            set(public["process_records"]) == set(available) and len(available) == 244,
            "incomplete public campaign")
    public_outcomes, public_runs, invalid = {}, {}, []
    prior = frozen["public.json"]
    for record in (public, replay, custody):
        full.public_environment(record["environment"], prior["environment"])
    for name in available:
        record = public["process_records"][name]
        require(record["module"] == name, "public module substitution")
        require(record["timed_out"] is False and record["source_unchanged"] is True,
                "public source changed or process timed out")
        observed = exports.validate_module(record)
        if record["receipt_valid"]:
            require(observed.keys() & rows.keys() == {k for k, r in rows.items() if r["source_module"] == name},
                    "public original identity census changed")
            lost, changed = full.compare_outcomes(name, prior["modules"][name]["outcomes"], record["outcomes"])
            require(not lost and not changed, "public dispositions regressed")
        else:
            invalid.append(name)
            old = prior["modules"][name]
            require(not old["receipt_valid"] and record["collection_errors"] == old["collection_errors"]
                    and record["returncode"] == old["returncode"] and record["collected"] == old["collected"],
                    "changed incomplete collection")
        require(not public_outcomes.keys() & observed.keys(), "duplicate public observation")
        public_outcomes.update(observed)
        public_runs[name] = {"receipt_valid": record["receipt_valid"],
                            "outcomes": {key: {"outcome": value, "detail": ""}
                                         for key, value in record["outcomes"].items()}}
    covered, _ = sweep.coverage(sweep.historical(), public_runs)
    historical_counts = dict(Counter(r["current_outcome"] for r in covered))
    complete = not invalid
    all_passed = complete and all(value == "passed" for value in public_outcomes.values())
    require(invalid == ["tests/test_u01_branch_integration.py"] and
            public["preserved_incomplete_collections"] == invalid and
            public["previous_passes_lost"] == public["unexplained_new_nonpasses"] == [] and
            public["current_test_outcomes"] == public_outcomes and
            public["historical_counts"] == historical_counts and
            public["complete_selected_collection"] is complete and public["all_source_tests_passed"] is all_passed and
            public["accounting_gate_passed"] is True, "public summary differs from process observations")

    expected_recovered = {r["source_module"] for r in rows.values()
                          if r["classification"] == "MISSING_ORIGINAL_INPUTS"
                          and r["reason_key"] not in restored.prior.EXTERNAL | {restored.prior.LEGACY}}
    old_replay = frozen["restored.json"]
    require(replay["schema"] == "FFBBP_DEV59_RESTORED_REPLAY_V1" and
            set(replay["modules"]) == set(replay["process_records"]) == expected_recovered and
            len(expected_recovered) == 31 and replay["runner_sha256"] == file_digest(HERE / "dev59_replay.py") and
            replay["source_helper_sha256"] == file_digest(HERE / "dev59_source.py") and
            replay["sweep_runner_sha256"] == sweep.RUNNER_SHA256 and
            replay["r6_sha256"] == restored.recovery.R6_SHA and
            replay["supplement_count"] == old_replay["supplement_count"] and
            replay["supplement_sha256"] == old_replay["supplement_sha256"] and
            replay["staged_files_unchanged_observed"] is True and
            replay["historical_receipts_modified"] is False and
            replay["private_raw_artifacts_required_for_independent_replay"] is True and
            replay["environment"]["matches_public_replay_profile"] is True and
            replay["independent_acceptance"] is replay["release_authorized"] is replay["host_qualified"] is False,
            "restored campaign context changed")
    recovered = {}
    for name, record in replay["process_records"].items():
        actual = exports.validate_module(record)
        observed = replay["modules"][name]
        require(record["module"] == name and actual.keys() == {k for k, r in rows.items() if r["source_module"] == name}
                and actual == observed["outcomes"] and record["receipt_valid"] is True
                and record["returncode"] == observed["observed_returncode"]
                and record["source_unchanged"] is observed["source_unchanged_observed"]
                and record["timed_out"] is observed["timed_out_observed"]
                and record["raw_artifact_sha256"] == observed["raw_artifact_sha256"], "restored export mismatch")
        require(not recovered.keys() & actual.keys(), "duplicate restored identity")
        recovered.update(actual)
    legacy = replay["legacy"]
    expected_legacy = {k for k, r in rows.items() if r["reason_key"] == restored.prior.LEGACY}
    require(legacy["outcomes"].keys() == expected_legacy and len(expected_legacy) == 109 and
            legacy["status"] == "FAIL" and legacy["returncode"] == 1 and
            legacy["owner_differences"] == old_replay["legacy"]["owner_differences"], "legacy owner accounting changed")
    for name, outcomes in (("restored", recovered), ("legacy", legacy["outcomes"])):
        old = ({key: value for module in old_replay["modules"].values() for key, value in module["outcomes"].items()}
               if name == "restored" else old_replay["legacy"]["outcomes"])
        lost, changed = full.compare_outcomes(name, old, outcomes)
        require(not lost and not changed, "restored or legacy dispositions regressed")

    expected_custody = {k for k, r in rows.items() if r["reason_key"] == "CUSTODY40_SEPARATE_CONTEXT"}
    custody_outcomes = validate_custody(custody, expected_custody, context)
    native_summary = native.validate(native_report)
    native_outcomes = {key: value for record in native_report["campaigns"]["original"].values()
                       for key, value in record["outcomes"].items()}
    observations = {"public_sweep": {k: v for k, v in public_outcomes.items() if k in rows},
                    "restored_modules": recovered, "custody": custody_outcomes,
                    "legacy_individual": legacy["outcomes"], "native_original_dependencies": native_outcomes}
    expected_gp = {k for k, r in rows.items() if r["source_module"] == "tests/test_u06_gp_graph_contract.py"}
    gp_present = "u06.json" in members
    if gp_present:
        gp = members["u06.json"]
        observations["gp"] = validate_gp(gp, expected_gp, context, frozen["u06.json"])
    strict = sweep.strict_identities()
    import dev58_host
    host_ids = {sweep.sha(name.encode()) for name in dev58_host.ALL_IDENTITIES}
    guests_present = hosts_present = False
    if "host_guest.json" in members:
        scoped = members["host_guest.json"]
        validate_context(scoped, context)
        require(type(scoped["historical_passes_promoted_to_current"]) is int and
                scoped["historical_passes_promoted_to_current"] == 0, "host/guest source or authority changed")
        if scoped["current_guest_status"] != "NOT_SUPPLIED":
            guest = scoped["current_guests"]
            compact = json.dumps(source.current_inventory(), sort_keys=True, separators=(",", ":")).encode()
            require(guest["passed"] is True and guest["counts"] == {"passed": 18} and guest["identities"] == 18
                    and guest["source_sha256"] == sweep.sha(compact) and
                    guest["release_authorized"] is guest["acceptance_changed"] is False, "guest export changed")
            observations["numerical_guests"] = dict.fromkeys(strict, "passed")
            guests_present = True
        if scoped["current_host_status"] != "NOT_SUPPLIED":
            host = scoped["current_hosts"]
            require(set(host) == set(dev58_host.ALL_IDENTITIES) and len(host) == 11 and
                    set(host.values()) == {"passed"}, "host export changed")
            observations["host"] = {sweep.sha(k.encode()): v for k, v in host.items()}
            hosts_present = True
    groups, remaining = exports.reconciliation_groups(rows, observations)
    pending = {name: [] for name in ("common_owner", "other_owner", "gp_profile", "linux_host", "numerical_guests")}
    common = {k for k, r in rows.items() if r["reason_key"] in {"ORIGINAL_COMMON_OWNER", "N17_ORIGINAL_ABI"}}
    for key in sorted(remaining):
        category = ("common_owner" if key in common else "gp_profile" if key in expected_gp else
                    "linux_host" if key in host_ids else "numerical_guests" if key in strict else "other_owner")
        pending[category].append(key)
    # Twenty-one of the twenty-three U06 identities already pass in the public
    # environment. Only its two native calculations await the separate profile.
    expected = {"common_owner": 35, "other_owner": 4, "gp_profile": 0 if gp_present else 2,
                "linux_host": 0 if hosts_present else 11, "numerical_guests": 0 if guests_present else 18}
    actual_pending = {k: len(v) for k, v in pending.items()}
    require(actual_pending == expected, "lost original passes or unexplained current identities: " +
            json.dumps({"actual": actual_pending, "expected": expected}, sort_keys=True))
    total = sum(map(len, groups.values()))
    require(total + len(remaining) == 8028, "current identity census incomplete")
    return {"frozen_identities": 8028, "current_distinct_original_passes": total,
            "disjoint_contributions": {k: len(v) for k, v in groups.items()},
            "remaining_counts": expected, "remaining_identity_sha256": pending,
            "public_modules_attempted": 244, "public_historical_counts": historical_counts,
            "public_source_all_passed": all_passed, "preserved_incomplete_collections": invalid,
            "restored_modules": 31, "restored_counts": dict(Counter(recovered.values())),
            "legacy_counts": dict(Counter(legacy["outcomes"].values())), "legacy_suite_passed": False,
            "native": native_summary, "fresh_gp_profile_supplied": gp_present,
            "fresh_guests_supplied": guests_present, "fresh_host_supplied": hosts_present,
            "historical_passes_promoted_to_current": 0, "new_tests_counted_as_original_passes": 0,
            "all_original_suites_passed": False, "independent_acceptance": False, "release_authorized": False}


def pack(args):
    public = full.verify(args.public)
    replay = parse((args.restored / "receipt.json").read_bytes())
    replay["raw_receipt_sha256"] = file_digest(args.restored / "receipt.json")
    replay["process_records"] = {name: exports.module_record(
        parse((args.restored / (Path(name).stem + ".json")).read_bytes()), args.restored)
        for name in replay["modules"]}
    legacy_raw = (args.restored / "legacy.json").read_bytes()
    require(sweep.sha(legacy_raw) == replay["legacy"]["receipt_sha256"], "legacy raw receipt changed")
    legacy = parse(legacy_raw)
    require(legacy["variant"] == "CURRENT_CANDIDATE" and legacy["all_identities_accounted_for"] is True and
            legacy["expected"] == legacy["run"] == 109 and
            legacy["status"] == replay["legacy"]["status"] and
            legacy["r93_differences_before"] == legacy["r93_differences_after"] and
            len(legacy["r93_differences_before"]) == replay["legacy"]["owner_differences"] and
            {sweep.sha(("r92.tests." + k).encode()): v["outcome"] for k, v in legacy["identities"].items()}
            == replay["legacy"]["outcomes"], "legacy raw execution differs")
    custody = parse((args.custody / "report.json").read_bytes())
    for name, digest in custody["evidence_sha256"].items():
        require(file_digest(args.custody / name) == digest, "custody raw evidence changed")
    require(parse((args.custody / "source-manifest.json").read_bytes()) == source.current_inventory(), "custody source changed")
    outcomes = sweep.junit((args.custody / "tests.xml").read_bytes())
    collection = parse((args.custody / "collection.json").read_bytes())
    names = [row["identity"] for row in collection["collected"]]
    require(collection["collection_errors"] == 0 and len(names) == len(set(names)) == len(outcomes) and
            set(names) == set(outcomes), "custody collection mismatch")
    identities = parse((args.custody / "identities.json").read_bytes())
    require(type(identities) is list and len(identities) == len(outcomes) and
            {row["identity"] for row in identities} == set(outcomes) and
            all(row["frozen_identity_sha256"] == sweep.sha(row["identity"].encode()) and
                row["outcome"] == outcomes[row["identity"]]["outcome"] for row in identities),
            "custody raw identity ledger differs")
    custody.update(outcomes={sweep.sha(k.encode()): v["outcome"] for k, v in outcomes.items()},
                   raw_report_sha256=file_digest(args.custody / "report.json"))
    native_report = parse(native.SAVED.read_bytes())
    members = {"public.json": public, "restored.json": replay, "custody.json": custody, "native.json": native_report}
    if args.u06:
        gp = parse((args.u06 / "receipt.json").read_bytes())
        gp["execution"] = exports.module_record(gp["execution"], args.u06)
        gp["raw_receipt_sha256"] = file_digest(args.u06 / "receipt.json")
        members["u06.json"] = gp
    if args.guests or args.hosts:
        scoped = ledger.current(args.guests, args.hosts)
        scoped["raw_report_sha256"] = {f"host_{i}": file_digest(path) for i, path in enumerate(args.hosts or [])}
        if args.guests:
            scoped["raw_guest_files_sha256"] = sweep.inventory(args.guests)
        members["host_guest.json"] = scoped
    result = reconcile(members)
    with ZipFile(ARCHIVE, "w", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for name, value in sorted(members.items()):
            info = ZipInfo(name, (2000, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, sweep.canonical(value))
    receipt = {"schema": "FFBBP_DEV59_CAMPAIGNS_EXPORT_V1", **source.check_current(),
               "exporter_sha256": file_digest(Path(__file__)), "archive_sha256": file_digest(ARCHIVE),
               "members": {k: sweep.sha(sweep.canonical(v)) for k, v in members.items()},
               "raw_logs_published": False, "fixtures_published": False,
               "observation_basis": "Fresh recorded processes; readback checks identities and hashes, not independent execution.",
               "reconciliation": result}
    RECEIPT.write_bytes(sweep.canonical(receipt))
    return result


def check():
    receipt = parse(RECEIPT.read_bytes())
    validate_context(receipt, source.check_current())
    require(receipt["schema"] == "FFBBP_DEV59_CAMPAIGNS_EXPORT_V1" and
            receipt["exporter_sha256"] == file_digest(Path(__file__)) and
            receipt["archive_sha256"] == file_digest(ARCHIVE) and
            receipt["raw_logs_published"] is receipt["fixtures_published"] is False, "campaign export context changed")
    with ZipFile(ARCHIVE) as archive:
        entries = archive.infolist()
        require(len(entries) == len({e.filename for e in entries}) and
                CORE <= {e.filename for e in entries} <= CORE | OPTIONAL and
                sum(e.file_size for e in entries) <= 16 * 1024 * 1024, "unsafe or incomplete campaign archive")
        raw = {e.filename: archive.read(e) for e in entries}
    require(receipt["members"] == {k: sweep.sha(v) for k, v in raw.items()}, "campaign member hash changed")
    members = {k: parse(v) for k, v in raw.items()}
    require(all(raw[k] == sweep.canonical(v) for k, v in members.items()), "noncanonical campaign export")
    result = reconcile(members)
    require(result == receipt["reconciliation"], "current identity accounting changed")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    for name in ("public", "restored", "custody", "u06", "guests"):
        parser.add_argument("--" + name, type=Path)
    parser.add_argument("--hosts", type=Path, nargs="+")
    args = parser.parse_args()
    if args.check:
        result = check()
    else:
        require(all(getattr(args, name) is not None for name in ("public", "restored", "custody")),
                "completed public, restored and custody directories required")
        result = pack(args)
    print(json.dumps({k: v for k, v in result.items() if k != "remaining_identity_sha256"}, sort_keys=True))


if __name__ == "__main__":
    main()
