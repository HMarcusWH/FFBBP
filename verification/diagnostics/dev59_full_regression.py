"""Run the comprehensive census and fail on lost passes or unexplained outcomes.

The original source suite intentionally retains unavailable-context and owner
comparisons. A successful accounting gate is not an all-tests-pass assertion.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dev54_regression as sweep
import dev57_reconcile as exports
import dev59_source as source
from dev55_recovery import require, parse


def public_environment(observed, expected):
    require(observed["matches_public_replay_profile"] is True and
            all(observed[key] == expected[key] for key in
                ("python", "platform", "machine", "libc", "numerical_profile", "dispatch_environment")) and
            all(observed["packages"][key] == expected["packages"][key] for key in ("numpy", "scipy", "pytest")),
            "public arithmetic environment contradicts its admission flag")


def checked_totals(report, historical_rows):
    """Rebuild all summary claims from raw-validated module observations."""
    runs = report["runs"]
    for name, row in runs.items():
        complete = row["receipt_valid"]
        passed = complete and row["returncode"] == 0 and all(
            value["outcome"] == "passed" for value in row["outcomes"].values())
        require(row["complete"] is complete and row["all_passed"] is passed,
                "changed module summary: " + name)
    covered, extra = sweep.coverage(historical_rows, runs)
    counts = dict(Counter(row["current_outcome"] for row in covered))
    complete = (report["finished"] is True and set(runs) == set(report["planned_modules"])
                and all(row["receipt_valid"] for row in runs.values()))
    passed = complete and all(row["all_passed"] for row in runs.values())
    require(report["complete_selected_collection"] is complete and report["selected_all_passed"] is passed,
            "changed comprehensive completion/pass summary")
    require(report["historical_counts"] == counts and report["historical_identities"] == covered
            and report["new_or_unmatched_observations"] == extra, "changed comprehensive identity summary")
    return counts, complete, passed


def compare_outcomes(name, old, current):
    require(set(old) <= set(current), "lost historical source identity: " + name)
    lost, changed = [], []
    for identity, value in old.items():
        observed = current[identity]
        if value == "passed" and observed != "passed":
            lost.append({"module": name, "identity_sha256": sweep.sha(identity.encode()), "observed": observed})
        elif value != "passed" and observed not in {value, "passed"}:
            changed.append({"module": name, "identity_sha256": sweep.sha(identity.encode()),
                            "previous": value, "observed": observed})
    for identity, value in current.items():
        if identity not in old and value != "passed":
            changed.append({"module": name, "identity_sha256": sweep.sha(identity.encode()),
                            "previous": "absent", "observed": value})
    return lost, changed


def verify(folder):
    context = source.check_current()
    report = parse((folder / "report.json").read_bytes())
    actual = source.current_inventory()
    require(parse((folder / "source-manifest.json").read_bytes()) == actual and
            report["source_sha256"] == context["source_sha256"], "stale source sweep")
    available = sorted(p for p in actual if p.startswith(("tests/", "tests_subset/"))
                       and Path(p).name.startswith("test_") and p.endswith(".py"))
    require(report["finished"] is True and report["planned_modules"] == available and len(available) == 244
            and report["completed_modules"] == 244 and set(report["runs"]) == set(available),
            "comprehensive source selection incomplete")
    require(report["runner_sha256"] == sweep.RUNNER_SHA256 and
            report["environment"]["matches_public_replay_profile"] is True,
            "unreviewed comprehensive runner or dependency profile")
    # Pin both the parent archive and every exported member before treating a
    # prior pass as the regression baseline.
    from dev59_reconcile import frozen
    frozen_rows, _, members = frozen()
    prior = members["public.json"]
    public_environment(report["environment"], prior["environment"])
    # A missing original U01 collection is kept as an explicit incomplete
    # historical module. New collection failures and timeouts are blocking.
    expected_invalid = {name for name, row in prior["modules"].items() if not row["receipt_valid"]}
    require(expected_invalid == {"tests/test_u01_branch_integration.py"}, "changed inherited collection exception")
    process_records, lost, unexpected, outcomes = {}, [], [], {}
    allowed_unresolved = {r["frozen_identity_sha256"] for r in frozen_rows}
    for name in available:
        row = report["runs"][name]
        require(not row["timed_out"] and row["source_unchanged"], "timeout or changed sweep source: " + name)
        exported = exports.module_record(row, folder)
        process_records[name] = exported
        old = prior["modules"][name]
        if not exported["receipt_valid"]:
            require(name in expected_invalid and exported["collection_errors"] == old["collection_errors"]
                    and exported["returncode"] == old["returncode"] and exported["collected"] == old["collected"],
                    "new or changed incomplete collection: " + name)
            continue
        current_outcomes = exported["outcomes"]
        old_outcomes = old["outcomes"]
        module_lost, module_changed = compare_outcomes(name, old_outcomes, current_outcomes)
        lost.extend(module_lost)
        unexpected.extend(module_changed)
        for identity, value in current_outcomes.items():
            key = sweep.sha(identity.encode())
            require(key not in outcomes, "duplicate current identity")
            outcomes[key] = value
    counts, complete, passed = checked_totals(report, sweep.historical())
    require(not lost, "previously passing source identities regressed: " + json.dumps(lost))
    require(not unexpected, "unexplained new nonpasses: " + json.dumps(unexpected))
    require(source.current_inventory() == actual, "live source changed during evidence verification")
    result = {"schema": "FFBBP_DEV59_FULL_SOURCE_ACCOUNTING_V1", **context,
              "sweep_report_sha256": sweep.sha((folder / "report.json").read_bytes()),
              "sweep_runner_sha256": sweep.RUNNER_SHA256, "accounting_checker_sha256": sweep.sha(Path(__file__).read_bytes()),
              "environment": report["environment"],
              "complete_module_selection": True, "modules_attempted": 244,
              "historical_identity_count": len(allowed_unresolved),
              "previous_passes_lost": lost, "unexplained_new_nonpasses": unexpected,
              "preserved_incomplete_collections": sorted(expected_invalid),
              "historical_counts": counts,
              "complete_selected_collection": complete, "all_source_tests_passed": passed,
              "accounting_gate_passed": True, "process_records": process_records,
              "current_test_outcomes": outcomes, "raw_logs_published": False}
    (folder / "dev59-accounting.json").write_bytes(sweep.canonical(result))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--out", type=Path, required=True)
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
    result = verify(args.out)
    print(json.dumps({key: result[key] for key in ("modules_attempted", "historical_identity_count", "previous_passes_lost",
          "unexplained_new_nonpasses", "preserved_incomplete_collections", "historical_counts", "all_source_tests_passed",
          "accounting_gate_passed", "source_sha256", "release_authorized")}, sort_keys=True))


if __name__ == "__main__":
    main()
