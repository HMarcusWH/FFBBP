"""Recount the DEV59 freeze and optionally replay its private GitHub ZIPs.

A DEV60 checkout never receives pass credit from this historical receipt.
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dev59_artifacts as archive
from dev55_recovery import digest, file_digest, parse, require

ROOT = HERE.parents[1]
OUT = HERE.parent / "dev60/baseline"
DATA = HERE.parent / "evidence"
HEAD = "a4d74879e57edbc520d44f97030385e61daa489f"
MERGE = "8956cf23ae56b24b894878fe6eea4ec79a6058d7"
TREE = "105f83e3b4e830520443be5209f6515646b59921"
SOURCE = "a9169892186d49c8b33961d545a91a01411db3f0ffc982aacf96d97403cad5c6"
PINS = {
    "DEV54_SWEEP_IDENTITIES.csv": "016a17a390f8e492ac3dfc02740ab8a2124d020eb076a4823f43d14471995f18",
    "DEV59_CAMPAIGNS.json": "a013245570dd23ca99ada7fd80c472131e21734761a4d36538008b0d235fe54e",
    "DEV59_CAMPAIGNS.zip": "3dba689c1fbb6a9c10f2536ee1c7acab4995e645d112b60f7315a1701aca0519",
    "DEV59_SOURCE.json": SOURCE,
}
INDEX = "91b27f6dc33ccb6cb838ac29718057862334ec32f1fccce491f0a8747b0776bb"
JOIN = "026ae9e5ecddbd820430958261b9b2c0f7a0f772b885caa756f8a904328d81ac"
COUNTS = dict(passed=7419, failed=231, error=191, skipped=12, unobserved=26,
              historical_overlay_inputs_required=149)
SCOPES = {"linux_host": 11, "gp_profile": 23, "numerical_guests": 18}


def canonical(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def saved():
    for name, pin in PINS.items():
        require(file_digest(DATA / name) == pin, "historical input differs: " + name)
    receipt = parse((DATA / "DEV59_CAMPAIGNS.json").read_bytes())
    with ZipFile(DATA / "DEV59_CAMPAIGNS.zip") as z:
        records = {name: parse(z.read(name)) for name in receipt["members"]}
    with (DATA / "DEV54_SWEEP_IDENTITIES.csv").open(newline="", encoding="utf-8") as stream:
        census = {row["frozen_identity_sha256"]: row for row in csv.DictReader(stream)}
    require(len(census) == 8028 and receipt["source_sha256"] == SOURCE, "census or source")
    return census, records, receipt["reconciliation"]


def compact(sweep, guests, gp, before):
    """Keep only digests of original names and the ten changed sweep outcomes."""
    current = sweep["current_test_outcomes"]
    require(before.keys() == current.keys(), "hosted identity set changed")
    host = {name: row["outcome"] for name, row in sweep["host_observations"].items()}
    contexts = {"linux_host": host, "gp_profile": gp, "numerical_guests": guests}
    for scope, outcomes in contexts.items():
        require(len(outcomes) == SCOPES[scope] and set(outcomes.values()) == {"passed"},
                "incomplete scope: " + scope)
    return {
        "sweep_delta": {k: v for k, v in current.items() if v != before[k]},
        "passing_identity_sha256": {k: sorted(digest(s.encode()) for s in v) for k, v in contexts.items()},
        "source_sha256": sweep["source_sha256"], "sweep_report_sha256": sweep["sweep_report_sha256"],
        "combined_v2_sha256": digest(canonical(sweep)),
    }


def recount(census, records, prior, observation):
    """Rebuild the distinct union using sets, independent of the V2 summation."""
    saved_public = records["public.json"]["current_test_outcomes"]
    restored = records["restored.json"]
    saved_observations = {
        "public_sweep": saved_public,
        "restored_modules": {digest(k.encode()): v for m in restored["process_records"].values()
                             for k, v in m["outcomes"].items()},
        "custody": records["custody.json"]["outcomes"],
        "legacy_individual": restored["legacy"]["outcomes"],
        "native_original_dependencies": {k: v for m in records["native.json"]["campaigns"]["original"].values()
                                         for k, v in m["outcomes"].items()},
    }
    by_id, first = {}, {}
    for context, outcomes in saved_observations.items():
        for key, value in outcomes.items():
            if key in census:
                by_id.setdefault(key, {})[context] = value
                if value == "passed":
                    first.setdefault(key, context)
    require(len(first) == 7958 and Counter(first.values()) == prior["disjoint_contributions"],
            "saved campaign union differs")
    require(observation["source_sha256"] == SOURCE and observation["combined_v2_sha256"] == JOIN,
            "wrong source or join")
    assigned = observation["passing_identity_sha256"]
    pending = prior["remaining_identity_sha256"]
    require(assigned.keys() == SCOPES.keys(), "missing or extra context")
    for scope, keys in assigned.items():
        expected = set(pending[scope])
        if scope == "gp_profile":
            expected = {k for k, row in census.items() if row["source_module"] == "tests/test_u06_gp_graph_contract.py"}
        require(len(keys) == len(set(keys)) == SCOPES[scope] and set(keys) == expected and
                set(keys) - first.keys() == set(pending[scope]), "wrong identities in " + scope)
        for key in keys:
            by_id.setdefault(key, {})[scope] = "passed"
            first.setdefault(key, scope)
    remaining = set(census) - first.keys()
    require(len(remaining) == 39 and remaining == set(pending["common_owner"] + pending["other_owner"]),
            "owner identity substitution")
    delta = observation["sweep_delta"]
    require(set(delta) <= set(assigned["linux_host"]) and Counter(delta.values()) == {"passed": 6, "failed": 4}
            and all(saved_public[k] == "skipped" for k in delta), "unexplained hosted transition")
    hosted = saved_public | delta
    rows = {}
    counts = Counter()
    for key, identity in sorted(census.items()):
        status = hosted.get(key, "unobserved" if identity["source_module"] else "historical_overlay_inputs_required")
        require(status != "passed" or key in first, "uncounted hosted pass")
        counts[status] += 1
        rows[key] = {"reason_key": identity["reason_key"], "hosted_sweep": status,
                     "observations": by_id.get(key, {}), "first_pass": first.get(key)}
    require(counts == COUNTS, "raw sweep dispositions changed")
    return rows


def summary(index, rows):
    first = Counter(row["first_pass"] for row in rows.values() if row["first_pass"])
    pending = {key: row["reason_key"] for key, row in rows.items() if not row["first_pass"]}
    nonpasses = Counter((row["reason_key"], row["hosted_sweep"]) for row in rows.values()
                        if row["hosted_sweep"] in {"failed", "error"})
    return {
        "schema": "FFBBP_DEV60_DEV59_FREEZE_V1", "tested_head": HEAD, "merged_head": MERGE, "tree": TREE,
        "source_sha256": SOURCE, "combined_v2_sha256": JOIN, "evidence_index_sha256": digest(canonical(index)),
        "original_identity_ledger_sha256": digest(canonical(rows)),
        "identities": len(rows), "observed_distinct_passes": sum(first.values()),
        "first_pass_contributions": dict(first), "pending": pending,
        "hosted_dispositions": dict(Counter(r["hosted_sweep"] for r in rows.values())),
        "hosted_unsuccessful_by_reason": [
            {"reason_key": key, "outcome": status, "count": n} for (key, status), n in sorted(nonpasses.items())],
        "all_source_tests_passed": False, "independent_acceptance": False, "release_authorized": False,
        "passes_transferred_to_dev60": 0, "historical_fixtures_published": False,
    }


def check():
    raw = (OUT / "captures.json").read_bytes()
    require(digest(raw) == INDEX, "capture index differs")
    index = parse(raw)
    rows = recount(*saved(), index["observations"])
    result = summary(index, rows)
    require(canonical(result) == (OUT / "receipt.json").read_bytes(), "joined receipt differs")
    return index, result


def verify_captures(folder, entries, destination):
    """Check all six runs. Only stage the PR inputs read by the frozen checkers."""
    selected = {"dev54-source-sweep", "dev58-host-public", "dev58-host-legacy", "dev58-host-reconciliation",
                "a", "b", "c", "dev59-reconciled", "dev54-native-backends"}
    for record in entries:
        path = folder / (str(record["id"]) + ".zip")
        require(path.is_file() and not path.is_symlink() and path.stat().st_size == record["bytes"]
                and file_digest(path) == record["sha256"], "capture differs: " + path.name)
        with ZipFile(path) as z:
            require(z.testzip() is None, "corrupt ZIP")
            name = record["name"]
            if record["head"] != HEAD or name not in selected:
                continue
            base = (destination / "guests" if len(name) == 1 else destination) / name
            for info in archive.members(z):
                target = base / info.filename
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open("xb") as stream:
                    stream.write(z.read(info))


def replay(folder, index):
    """Execute the original scripts from the exact merged commit, even in a later checkout."""
    with tempfile.TemporaryDirectory(prefix="ffbbp-freeze-") as tmp:
        base = Path(tmp)
        verify_captures(folder, index["artifacts"], base)
        checkout = base / "owner"
        git = ["git", "-C", str(ROOT), "--no-replace-objects"]
        for commit in (HEAD, MERGE):
            require(subprocess.check_output([*git, "rev-parse", commit + "^{tree}"], text=True).strip() == TREE,
                    "historical Git tree mismatch")
        subprocess.run([*git, "worktree", "add", "--detach", "--quiet", str(checkout), MERGE], check=True)
        try:
            def call(script, *args):
                runner = checkout / "verification/diagnostics" / script
                return parse(subprocess.check_output([sys.executable, "-I", "-B", str(runner), *args],
                                                     cwd=checkout, timeout=300))

            hosts = [base / ("dev58-host-" + n) / "report.json" for n in ("public", "legacy")]
            host = call("dev58_host.py", "--require-all-passed", "--check-reports", *hosts)
            require(host == parse((base / "dev58-host-reconciliation/reconciliation.json").read_bytes()),
                    "raw hosts disagree with summary")
            guest = call("dev59_reconcile.py", "--guests", base / "guests")
            require(guest == parse((base / "dev59-reconciled/dev59.json").read_bytes()),
                    "raw guests disagree with summary")
            sweep = base / "dev54-source-sweep"
            joined = sweep / "dev59-hosted-accounting.json"
            original = joined.read_bytes()
            args = ["--out", sweep, "--hosts", *hosts]
            call("dev59_hosted_regression.py", *args)
            require(joined.read_bytes() == original, "host-only V2 record differs")
            gp = base / "dev54-native-backends/u06"
            call("dev59_hosted_regression.py", *args, "--guests", base / "guests", "--u06", gp)
            require(file_digest(joined) == JOIN, "combined V2 record differs")
            keys = {}
            for group in "abc":
                part = parse((base / "guests" / group / "result.json").read_bytes())["outcomes"]
                require(not keys.keys() & part.keys(), "overlapping guest groups")
                keys.update(part)
            u06 = parse((gp / "receipt.json").read_bytes())["execution"]["outcomes"]
            observed = compact(parse(joined.read_bytes()), keys, {k: v["outcome"] for k, v in u06.items()},
                               saved()[1]["public.json"]["current_test_outcomes"])
            require(observed == index["observations"], "raw contexts disagree with compact evidence")
        finally:
            subprocess.run([*git, "worktree", "remove", "--force", str(checkout)], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", required=True, help="recount the sanitized record")
    parser.add_argument("--captures", type=Path, help="also verify the 31 external GitHub ZIPs via the original runners")
    opts = parser.parse_args()
    evidence, result = check()
    if opts.captures:
        replay(opts.captures, evidence)
    print(json.dumps({"frozen_dev59_distinct_passes": result["observed_distinct_passes"],
                      "remaining": len(result["pending"]), "raw_replay": bool(opts.captures),
                      "release_authorized": False}))
