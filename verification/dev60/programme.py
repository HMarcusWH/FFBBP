"""Reconcile the 74 original decisions with versioned engineering evidence."""
from collections import defaultdict
from hashlib import sha256
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "programme.json"
LAW = ROOT / "runtime/records/programme.json"
PRIOR = ROOT / "verification/register/DEV59_PROGRAMME_ASSESSMENT.json"
LEDGER = ROOT / "verification/evidence/DEV59_REGRESSION.json"
# A row identifies the scope of a new engineering observation, never qualification.
WORK = {
    "owner_reconstruction": ("B001 B064 F001 F003 F005 F006",
        ("baseline/receipt.json", "baseline/owner-maps.json", "baseline/captures.json",
         "baseline/owner-replay.json", "baseline/d18-skylakex.json", "baseline/d18-haswell.json"),
        "Exact PR 63 observations and owner comparisons. A retained mismatch stays visible."),
    "finite_H_reference": ("B010 B011 B012 B013 B014 B015 B018 B020",
        ("p2/recovery.json", "p2/replay.py"),
        "Two separate synthetic H reference suites, with no transfer of original census credit."),
    "joint_envelopes": ("B015 B016 B018 B020 B028 B063",
        ("runtime/ffbbp/dev60_joint.py", "tests/test_joint.py", "tests/test_gaussian.py",
         "gaussian/alternate_scalar.py", "gaussian/common.py",
         "../diagnostics/Dev60Joint.lean.in", "../evidence/DEV60_JOINT_KERNEL.json"),
        "Finite labelled histories, supplied nonnegative boxes and positive evidence. "
        "Source-model enclosures, general continuous transport and end-to-end equivalence remain open."),
    "hgco_replay": ("B004 B005 B006 B007 B009 B016 B018 B020 B050 B058 F002",
        ("runtime/ffbbp/dev60_hgco.py", "tests/test_hgco.py"),
        "N29 two-epoch functionals, censored count and support checks, ancestry and N30 durable replay. External anchors and other laws remain separate."),
    "native_components": ("B002 B003 B025 B026 B035 B036 B037 B038 B040 B041 B042 B043 B067",
        ("native/archive_pins.json", "native/native_observations.json", "native/native_replay.py"),
        "Only named source components and recorded synthetic runs. No new checkpoint or dataset rights."),
    "moments_and_cost": ("B016 B026 B027 B028 B048 B051 B052 B058 B063 B064",
        ("runtime/ffbbp/dev60_performance.py", "performance/DEV60_PERFORMANCE.json"),
        "Exact compact polynomial moments and paired synthetic solver requests. No hard latency guarantee."),
    "observation_design": ("B021 B024 B030 B031 B033 B034 B052 B053 B054 B055 B056 B057",
        ("science/opportunities.py", "science/synthetic.json", "science/studies.py"),
        "Controlled rival comparisons and protocol preparation. Prospective data, independent review and calibration remain open."),
    "staged_distribution": ("B001 B003 B061 B067 B068 F003 F005",
        ("distribution/source.json", "distribution/evidence/candidate.json",
         "distribution/evidence/profiles.json", "distribution/evidence/sbom.cdx.json"),
        "Candidate package built from a separate stage. Deployment, rights and independent cold reproduction remain open."),
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def check(ok, detail):
    if not ok:
        raise ValueError(detail)


def render():
    source, prior = read(LAW), read(PRIOR)
    contract = {row["id"]: row for row in source["tasks"]}
    old = {row["id"]: row for row in prior["tasks"]}
    census = read(LEDGER)["identities"]
    expected = {f"B{i:03}" for i in range(1,69)} | {f"F{i:03}" for i in range(1,7)}
    check(len(contract) == len(source["tasks"]) == len(old) == 74 and
          set(contract) == set(old) == expected, "changed requirement identities")
    check(len({row["original_identity_sha256"] for row in census}) == len(census) == 8028,
          "historical identity drift")
    by_module = defaultdict(list)
    for row in census:
        by_module[row["source_module"]].append(row["original_identity_sha256"])
    packages, rows = {}, []
    for name, (ids, paths, scope) in WORK.items():
        check(set(ids.split()) <= expected, name)
        files = [(HERE / path).resolve() for path in paths]
        packages[name] = dict(scope=scope, requirements=ids.split(),
                              files={p.relative_to(ROOT).as_posix():digest(p) for p in files})
    for key in sorted(contract):
        row, previous = contract[key], old[key]
        for field in ("original_exit", "original_dependencies", "additional_dependencies", "title"):
            check(row[field] == previous[field], key + " " + field)
        check(row["math"] == previous["original_math_obligations"] and row["gates"] == previous["original_gates"],
              key + " math/gates")
        check(row["independent_acceptance"] is False and row["status"] == "OPEN_UNQUALIFIED", key)
        related = [name for name, rec in packages.items() if key in rec["requirements"]]
        paths, tests = {}, {}
        for ref in row["evidence_paths"]:
            path = ROOT / "runtime" / ref
            check(path.resolve().is_relative_to(ROOT / "runtime"), "unowned reference")
            paths[ref] = digest(path) if path.is_file() else None
            if ref.startswith("source/") and ref[7:] in by_module:
                tests[ref] = sorted(by_module[ref[7:]])
        rows.append(dict(id=key, title=row["title"], original_exit=row["original_exit"],
                         original_dependencies=row["original_dependencies"],
                         additional_dependencies=row["additional_dependencies"],
                         math=row["math"], gates=row["gates"], authority=row["authority"],
                         historical_status=row["historical_status"],
                         dev59_reference_status=previous["historical_reference_availability"],
                         runtime_reference_sha256=paths, explicit_test_identity_sha256=tests,
                         dev60_evidence=related, independent_acceptance=False, status=row["status"],
                         original_external_inputs=row["external_inputs"],
                         inherited_remaining_for_review=previous["remaining"]))
    check(sum(len(row["subtasks"]) for row in contract.values()) == 370, "subtask count")
    return dict(schema="FFBBP_DEV60_PROGRAMME_V1", baseline="8956cf23ae56b24b894878fe6eea4ec79a6058d7",
                inputs={p.relative_to(ROOT).as_posix():digest(p) for p in (LAW, PRIOR, LEDGER)},
                meaning="Evidence links do not discharge exits. Null hashes are absent exact paths. "
                        "Test IDs refer only to explicitly cited original modules. Full histories are in DEV59_REGRESSION.",
                requirements=len(rows), subtasks=370, mapped=sum(bool(r["dev60_evidence"]) for r in rows),
                independent_acceptances=0, release_authorized=False, packages=packages, tasks=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    report = render()
    raw = (json.dumps(report, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode()
    if args.write:
        OUT.write_bytes(raw)
    check(OUT.read_bytes() == raw, "DEV60 programme differs from source reconstruction")
    print(report["mapped"], "requirements linked to DEV60 evidence, 74 open, zero independent acceptances")
