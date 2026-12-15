"""Versioned hosted source accounting with separate, raw-validated host credit.

The archived V1 checker and its campaign bytes stay immutable. This successor
never changes a sweep outcome, and cannot excuse a lost prior pass.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dev59_full_regression as full
import dev58_host as host
import dev59_reconcile as ledger

sweep, exports, source = full.sweep, full.exports, full.source
require, parse = full.require, full.parse
FIXTURE = "evidence/n29/N29_OBSERVATIONS_ONLY.json"
HOST_CONTEXT_IDENTITIES = (
    "tests.test_n33_namespace_broker::test_actual_network_namespace_seccomp_and_protected_key",
    "tests.test_n33_namespace_broker::test_fail_closed_unavailable_namespace_launcher",
    "tests.test_n34_atomic_commit::test_actual_n33_namespaced_worker_to_n34_atomic_commit",
    "tests.test_p1_n29_owner_integration::test_real_N33_worker_to_N34_commit_under_P1_contract",
)
MISSING_FIXTURE = re.compile(
    r"FileNotFoundError: \[Errno 2\] No such file or directory: "
    r"'/tmp/ffbbp-module-[A-Za-z0-9_]+/source/" + re.escape(FIXTURE) + "'"
)


def digest(path):
    return sweep.sha(path.read_bytes())


def checked_hosts(paths, context):
    """Use the original host validator, not a supplied summary or pass list."""
    host.validate_inputs()
    require(len(paths) == 2, "exactly two raw host reports required")
    records, cases = {}, {}
    for path in paths:
        report = host.validate_report(path)
        group = report["group"]
        require(group in {"public", "legacy"} and group not in records,
                "expected separate public and legacy host observations")
        require(report["source_sha256"] == context["source_sha256"] and
                report["source_files"] == context["source_files"] and
                report["all_selected_passed"] is True, "host source or pass gate differs")
        records[group] = digest(path)
        for row in report["cases"]:
            identity = row["identity"]
            require(identity not in cases and row["outcome"] == "passed", "nonpassing or duplicate host identity")
            cases[identity] = {"outcome": row["outcome"], "host_report_sha256": records[group],
                               "host_junit_sha256": row["artifacts"]["tests.xml"]}
    require(set(records) == {"public", "legacy"} and set(cases) == set(host.ALL_IDENTITIES),
            "incomplete host evidence")
    return records, cases


def explain_change(change, row, frozen_rows, inventory, host_cases):
    """Recognize only the observed four skip-to-missing-fixture transitions."""
    identities = {sweep.sha(name.encode()): name for name in HOST_CONTEXT_IDENTITIES}
    identity = identities.get(change["identity_sha256"])
    if identity is None or change["previous"] != "skipped" or change["observed"] != "failed":
        return None
    module = sweep.module_path(identity)
    historical = frozen_rows.get(change["identity_sha256"], {})
    observed = row["outcomes"].get(identity, {})
    qualified = host_cases.get(identity, {})
    if not (change["module"] == row["module"] == module and row["receipt_valid"] is True
            and historical.get("historical_identity") == identity
            and historical.get("source_module") == module
            and historical.get("reason_key") == "HOST_QUALIFICATION"
            and FIXTURE not in inventory and observed.get("outcome") == "failed"
            and MISSING_FIXTURE.fullmatch(observed.get("detail", ""))
            and qualified.get("outcome") == "passed"):
        return None
    return {**change, "identity": identity, "classification": "MISSING_PINNED_HOST_FIXTURE",
            "missing_fixture": FIXTURE, "sweep_outcome_retained": "failed",
            "sweep_detail_sha256": sweep.sha(observed["detail"].encode()),
            "sweep_junit_sha256": row["files"][module.removesuffix(".py").replace("/", ".") + ".xml"],
            "separate_host_outcome": qualified["outcome"],
            "host_report_sha256": qualified["host_report_sha256"],
            "host_junit_sha256": qualified["host_junit_sha256"]}


def qualified_union(saved, scopes):
    """Count only previously pending identities in the designated contexts."""
    pending = saved["remaining_identity_sha256"]
    expected = {"common_owner": 35, "other_owner": 4, "gp_profile": 2,
                "linux_host": 11, "numerical_guests": 18}
    require(set(pending) == set(expected) and saved["frozen_identities"] == 8028 and
            saved["current_distinct_original_passes"] == 7958 and
            {k: len(v) for k, v in pending.items()} == expected and
            len({item for values in pending.values() for item in values}) == 70,
            "saved current-source union differs")
    all_pending = {item for values in pending.values() for item in values}
    require(set(scopes) <= {"linux_host", "gp_profile", "numerical_guests"}, "unsupported credit context")
    contributions = {}
    for name, outcomes in scopes.items():
        require(set(outcomes.values()) == {"passed"} and
                set(outcomes) & all_pending == set(pending[name]), "scope credit mismatch: " + name)
        contributions[name] = len(pending[name])
    remaining = {name: ([] if name in scopes else values) for name, values in pending.items()}
    total = saved["current_distinct_original_passes"] + sum(contributions.values())
    require(total + sum(map(len, remaining.values())) == 8028, "joined current identity census differs")
    return {"frozen_identities": 8028, "saved_current_source_passes": 7958,
            "additional_distinct_passes_by_context": contributions, "current_distinct_original_passes": total,
            "remaining_counts": {k: len(v) for k, v in remaining.items()}, "remaining_identity_sha256": remaining,
            "historical_passes_promoted_to_current": 0, "new_tests_counted_as_original_passes": 0,
            "all_original_suites_passed": False}


def join_current(context, frozen_rows, members, host_cases, guests=None, u06=None):
    import dev59_campaigns as campaigns
    saved = campaigns.check()
    scopes = {"linux_host": {sweep.sha(k.encode()): v["outcome"] for k, v in host_cases.items()}}
    evidence = {"saved_campaign_sha256": digest(campaigns.RECEIPT)}
    if guests is not None:
        checked = ledger.current(guests=guests)
        require(checked["current_guest_status"] == "18_ORIGINAL_IDENTITIES_PASSED", "guest reconciliation incomplete")
        scopes["numerical_guests"] = dict.fromkeys(sweep.strict_identities(), "passed")
        evidence["guest_artifacts_sha256"] = sweep.inventory(guests)
    if u06 is not None:
        gp = parse((u06 / "receipt.json").read_bytes())
        gp["execution"] = exports.module_record(gp["execution"], u06)
        expected = {r["frozen_identity_sha256"] for r in frozen_rows
                    if r["source_module"] == "tests/test_u06_gp_graph_contract.py"}
        scopes["gp_profile"] = campaigns.validate_gp(gp, expected, context, members["u06.json"])
        evidence["gp_receipt_sha256"] = digest(u06 / "receipt.json")
    return {**qualified_union(saved, scopes), **evidence}


def verify(folder, hosts, guests=None, u06=None):
    context = source.check_current()
    report = parse((folder / "report.json").read_bytes())
    actual = source.current_inventory()
    require(parse((folder / "source-manifest.json").read_bytes()) == actual and
            report["source_sha256"] == context["source_sha256"] and
            report["source_files"] == len(actual), "stale source sweep")
    available = sorted(p for p in actual if p.startswith(("tests/", "tests_subset/"))
                       and Path(p).name.startswith("test_") and p.endswith(".py"))
    require(report["finished"] is True and report["planned_modules"] == available and len(available) == 244
            and report["completed_modules"] == 244 and set(report["runs"]) == set(available),
            "comprehensive source selection incomplete")
    require(report["runner_sha256"] == sweep.RUNNER_SHA256 and
            report["environment"]["matches_public_replay_profile"] is True,
            "unreviewed comprehensive runner or dependency profile")
    frozen_rows, _, members = ledger.frozen()
    rowmap = {r["frozen_identity_sha256"]: r for r in frozen_rows}
    prior = members["public.json"]
    full.public_environment(report["environment"], prior["environment"])
    host_records, host_cases = checked_hosts(hosts, context)
    expected_invalid = {name for name, row in prior["modules"].items() if not row["receipt_valid"]}
    require(expected_invalid == {"tests/test_u01_branch_integration.py"}, "changed inherited collection exception")
    process_records, lost, unexpected, explained, outcomes = {}, [], [], [], {}
    invalid = []
    for name in available:
        row = report["runs"][name]
        require(row["module"] == name and not row["timed_out"] and row["source_unchanged"],
                "timeout, substituted module or changed sweep source: " + name)
        exported = exports.module_record(row, folder)
        process_records[name] = exported
        old = prior["modules"][name]
        if not exported["receipt_valid"]:
            invalid.append(name)
            require(name in expected_invalid and exported["collection_errors"] == old["collection_errors"]
                    and exported["returncode"] == old["returncode"] and exported["collected"] == old["collected"],
                    "new or changed incomplete collection: " + name)
            continue
        current_outcomes = exported["outcomes"]
        module_lost, module_changed = full.compare_outcomes(name, old["outcomes"], current_outcomes)
        lost.extend(module_lost)
        for change in module_changed:
            explanation = explain_change(change, row, rowmap, actual, host_cases)
            if explanation is None:
                unexpected.append(change)
            else:
                explained.append(explanation)
        for identity, value in current_outcomes.items():
            key = sweep.sha(identity.encode())
            require(key not in outcomes, "duplicate current identity")
            outcomes[key] = value
    require(set(invalid) == expected_invalid, "changed incomplete collection disposition")
    counts, complete, passed = full.checked_totals(report, sweep.historical())
    require(not lost, "previously passing source identities regressed: " + json.dumps(lost))
    require(not unexpected, "unexplained new nonpasses: " + json.dumps(unexpected))
    joined = join_current(context, frozen_rows, members, host_cases, guests, u06)
    require(source.current_inventory() == actual, "live source changed during evidence verification")
    result = {"schema": "FFBBP_DEV59_HOSTED_SOURCE_ACCOUNTING_V2", **context,
              "sweep_report_sha256": digest(folder / "report.json"), "sweep_runner_sha256": sweep.RUNNER_SHA256,
              "accounting_checker_sha256": digest(Path(__file__)), "v1_checker_sha256": digest(Path(full.__file__)),
              "environment": report["environment"], "complete_module_selection": True, "modules_attempted": 244,
              "historical_identity_count": len(rowmap), "previous_passes_lost": lost,
              "unexplained_new_nonpasses": unexpected, "explained_context_nonpasses": explained,
              "preserved_incomplete_collections": sorted(expected_invalid), "historical_counts": counts,
              "complete_selected_collection": complete, "all_source_tests_passed": passed,
              "accounting_gate_passed": True, "process_records": process_records, "current_test_outcomes": outcomes,
              "validated_host_reports": host_records, "host_observations": host_cases, "current_source_union": joined,
              "raw_logs_published": False}
    (folder / "dev59-hosted-accounting.json").write_bytes(sweep.canonical(result))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--hosts", type=Path, nargs=2, required=True)
    parser.add_argument("--guests", type=Path)
    parser.add_argument("--u06", type=Path)
    parser.add_argument("--jobs", type=int, choices=range(1, 9), default=2)
    parser.add_argument("--timeout", type=int, default=1200)
    args = parser.parse_args()
    if args.run:
        source.check_current()
        require(not args.out.exists(), "new source sweep destination required")
        result = subprocess.run([sys.executable, "-I", "-B", str(HERE / "dev54_regression.py"),
                                 "--run", "--jobs", str(args.jobs), "--timeout", str(args.timeout),
                                 "--out", str(args.out)], check=False)
        require(result.returncode in (0, 1, 2), "source sweep process aborted")
    result = verify(args.out, args.hosts, args.guests, args.u06)
    print(json.dumps({key: result[key] for key in ("modules_attempted", "historical_identity_count",
          "previous_passes_lost", "unexplained_new_nonpasses", "explained_context_nonpasses",
          "historical_counts", "all_source_tests_passed", "accounting_gate_passed", "source_sha256",
          "release_authorized", "current_source_union")}, sort_keys=True))


if __name__ == "__main__":
    main()
