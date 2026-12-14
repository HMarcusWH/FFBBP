"""Per-identity historical union and separate current DEV59 observation accounting.

A historical pass is never relabelled as a new candidate execution. Source
encodings, profile scopes, negative controls and unresolved owner checks remain
explicit. The optional current inputs must be raw, reconstructable records.
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dev59_source as source
import dev59_artifacts as captures
import dev57_reconcile as previous
import dev54_regression as sweep
from dev55_recovery import require, parse

EVIDENCE = HERE.parent / "evidence"
SAVED = EVIDENCE / "DEV59_REGRESSION.json"
LEDGER = EVIDENCE / "DEV54_SWEEP_IDENTITIES.csv"
PINS = {
    "DEV54_SWEEP_IDENTITIES.csv": "016a17a390f8e492ac3dfc02740ab8a2124d020eb076a4823f43d14471995f18",
    "DEV57_REGRESSION.json": "94720ab918eca3ff16dea183a6bf05fc16ef9e6d049033a522d8dd3612f930fe",
    "DEV57_REGRESSION.zip": "401847b5940fbd489b33d02c4635ee6f42828cba9f86719dc2847ed1b274672e",
    "DEV57_NATIVE.json": "15a17771ab91c69d111dc19a9b1ff1bcf193e9f9018d2fd7f4d7d6efe9d1ed4b",
}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def frozen():
    for name, digest in PINS.items():
        require(sha((EVIDENCE / name).read_bytes()) == digest, "changed historical evidence: " + name)
    with LEDGER.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    require(len(rows) == 8028 and len({r["frozen_identity_sha256"] for r in rows}) == 8028,
            "historical identity census changed")
    # Parameter displays were intentionally redacted in the published census.
    # The frozen digest identifies the original test; hashing a public display
    # such as [case-001] would invent a different identity.
    require({r["frozen_identity_sha256"] for r in rows} ==
            {r["frozen_identity_sha256"] for r in sweep.historical()},
            "historical identity digest census mismatch")
    receipt = parse((EVIDENCE / "DEV57_REGRESSION.json").read_bytes())
    with ZipFile(EVIDENCE / "DEV57_REGRESSION.zip") as z:
        require(set(z.namelist()) == previous.MEMBERS and len(z.namelist()) == 4, "historical export members")
        members = {name: z.read(name) for name in z.namelist()}
    require({k: sha(v) for k, v in members.items()} == receipt["members"], "historical member hashes")
    return rows, receipt, {k: parse(v) for k, v in members.items()}


def observed(members):
    """Reconstruct original process validity before assigning any pass credit."""
    public = {}
    for row in members["public.json"]["modules"].values():
        found = previous.validate_module(row)
        require(not public.keys() & found.keys(), "duplicate public observation")
        public.update(found)
    restored = {}
    for row in members["restored.json"]["process_records"].values():
        found = previous.validate_module(row)
        require(not restored.keys() & found.keys(), "duplicate restored observation")
        restored.update(found)
    native = parse((EVIDENCE / "DEV57_NATIVE.json").read_bytes())
    return {
        "DEV57_public_sweep": public,
        "DEV57_restored_modules": restored,
        "DEV57_custody": members["custody.json"]["outcomes"],
        "DEV57_legacy_individual": members["restored.json"]["legacy"]["outcomes"],
        "DEV57_gp": previous.validate_module(members["u06.json"]["execution"]),
        "DEV57_native_original_dependencies": {
            key: value for module in native["campaigns"]["historical_dependencies"].values()
            for key, value in module["outcomes"].items()},
    }


def baseline_join():
    """Run the unmodified DEV58 checkers against their own source revision."""
    records = captures.check()
    with tempfile.TemporaryDirectory(prefix="ffbbp-dev59-captures-") as temp, source.historical_checkout() as checkout:
        folder = Path(temp)
        hosts = [captures.extract(a, folder / name, records) / "report.json" for a, name in
                 ((16723614735, "public"), (16721622724, "legacy"))]
        for a, name in ((16730065604, "a"), (16728067084, "b"), (16725687180, "c")):
            captures.extract(a, folder / "guests" / name, records)
        command = [sys.executable, "-I", "-B", str(checkout / "verification/diagnostics/dev58_reconcile.py"),
                   "--guests", str(folder / "guests"), "--hosts", *map(str, hosts)]
        process = subprocess.run(command, cwd=checkout, env=source.sanitized_environment(),
                                 capture_output=True, check=True, timeout=300)
        result = parse(process.stdout)
    require(result["source_sha256"] == source.BASE_MAP_SHA and result["current_host"]["counts"] == {"passed": 11}
            and result["current_guests"]["counts"] == {"passed": 18}, "baseline capture reconstruction failed")
    return result


def baseline():
    rows, receipt, members = frozen()
    rowmap = {r["frozen_identity_sha256"]: r for r in rows}
    observations = observed(members)
    observations = {name: {k: v for k, v in values.items() if k in rowmap}
                    for name, values in observations.items()}
    groups, remaining = previous.reconciliation_groups(rowmap, observations)
    require(sum(map(len, groups.values())) == 7960, "DEV57 observed-pass reconstruction changed")
    joined = baseline_join()
    observations["DEV58_strict_guests"] = dict.fromkeys(sweep.strict_identities(), "passed")
    observations["DEV58_host_observations"] = {
        sha(name.encode()): value for name, value in joined["current_host"]["identities"].items()}
    groups, remaining = previous.reconciliation_groups(rowmap, observations)
    require(sum(map(len, groups.values())) == 7989 and len(remaining) == 39, "cumulative identity coverage changed")
    display_categories = {name: category for category, names in receipt["reconciliation"]["remaining"].items()
                          for name in names}
    categories = {key: display_categories[rowmap[key]["historical_identity"]] for key in remaining}
    require(Counter(categories[key] for key in remaining) == {"common_owner": 35, "other_owner": 4},
            "historical owner-discrepancy accounting changed")
    ledgers = []
    for key in sorted(rowmap):
        row = rowmap[key]
        seen = []
        for name, values in observations.items():
            if key not in values:
                continue
            item = {"campaign": name, "outcome": values[key],
                    "source_sha256": source.BASE_MAP_SHA if name.startswith("DEV58") else receipt["source_sha256"],
                    "source_hash_encoding": "sha256(json-sort-keys-indent2-newline)"}
            if name == "DEV58_strict_guests":
                item.update(original_receipt_source_sha256=joined["current_guests"]["source_sha256"],
                            original_receipt_source_hash_encoding="sha256(json-sort-keys-compact-no-newline)")
            seen.append(item)
        credit = next((name for name, keys in groups.items() if key in keys), None)
        ledgers.append({"identity_display": row["historical_identity"], "original_identity_sha256": key,
                        "historical_classification": row["classification"], "reason_key": row["reason_key"],
                        "source_module": row["source_module"], "observations": seen,
                        "first_pass_contribution": credit,
                        "historical_union_status": "OBSERVED_PASS" if credit else "UNRESOLVED_OWNER_COMPARISON",
                        "remaining_category": categories[key] if key in remaining else None,
                        "executed_on_dev59_by_this_ledger": False})
    return {"schema": "FFBBP_DEV59_REGRESSION_LEDGER_V1", "baseline_commit": source.BASE_COMMIT,
            "baseline_tree": source.BASE_TREE, "historical_input_sha256": PINS,
            "baseline_capture_manifest_sha256": sha(captures.RECORD.read_bytes()),
            "baseline_raw_checkers_reexecuted": True, "historical_tests_reexecuted": False,
            "baseline_join": joined, "identities": ledgers,
            "counts": {"frozen_identities": 8028, "cumulative_distinct_passes": 7989,
                       "remaining_common_owner": 35, "remaining_other_owner": 4,
                       "new_derived_tests_counted_as_original_passes": 0},
            "disjoint_contributions": {k: len(v) for k, v in groups.items()},
            "source_hash_encodings": {"historical_and_host": "sha256(json-sort-keys-indent2-newline)",
                                      "strict_guest": "sha256(json-sort-keys-compact-no-newline)"},
            "full_dev59_suite_executed": False, "full_original_suite_passed": False,
            "independent_acceptances": 0, "release_authorized": False}


def current(guests=None, hosts=None, sweep_path=None):
    context = source.check_current()
    result = {"schema": "FFBBP_DEV59_CURRENT_OBSERVATIONS_V1", **context,
              "historical_ledger_sha256": sha(SAVED.read_bytes()), "current_guest_status": "NOT_SUPPLIED",
              "current_host_status": "NOT_SUPPLIED", "current_sweep_status": "NOT_SUPPLIED",
              "historical_passes_promoted_to_current": 0, "full_original_suite_passed": False}
    if guests:
        spec = importlib.util.spec_from_file_location("dev59_guests", source.ROOT / "ci18/verify.py")
        checker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(checker)
        guest = checker.aggregate(guests, source.SOURCE)
        require(guest["passed"] and guest["identities"] == 18, "current guest receipts incomplete")
        result.update(current_guest_status="18_ORIGINAL_IDENTITIES_PASSED", current_guests=guest)
    if hosts:
        import dev58_host
        reports = [dev58_host.validate_report(p) for p in hosts]
        observed_rows = [r for report in reports for r in report["cases"]]
        require(len(observed_rows) == len({r["identity"] for r in observed_rows}) == 11 and
                {r["identity"] for r in observed_rows} == set(dev58_host.ALL_IDENTITIES) and
                all(r["outcome"] == "passed" for r in observed_rows), "current host receipts incomplete")
        result.update(current_host_status="11_ORIGINAL_IDENTITIES_PASSED",
                      current_hosts={r["identity"]: r["outcome"] for r in observed_rows})
    if sweep_path:
        import dev59_full_regression
        require(sweep_path.name == "report.json", "expected the original sweep report")
        body = dev59_full_regression.verify(sweep_path.parent)
        result.update(current_sweep_status="COMPLETED_WITH_RETAINED_DISPOSITIONS",
                      current_sweep_sha256=body["sweep_report_sha256"], current_sweep_modules=body["process_records"],
                      historical_counts=body["historical_counts"], selected_all_passed=body["all_source_tests_passed"])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--guests", type=Path)
    parser.add_argument("--hosts", type=Path, nargs="+")
    parser.add_argument("--sweep", type=Path)
    args = parser.parse_args()
    if args.write or args.check:
        body = baseline()
        raw = sweep.canonical(body)
        if args.write:
            SAVED.write_bytes(raw)
        else:
            require(SAVED.read_bytes() == raw, "saved historical ledger differs")
        print(json.dumps(body["counts"], sort_keys=True))
    else:
        print(json.dumps(current(args.guests, args.hosts, args.sweep), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
