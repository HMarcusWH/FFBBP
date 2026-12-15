"""Reconstruct the programme register and compare dated references to both source editions."""
from __future__ import annotations

import argparse
from collections import Counter
from graphlib import TopologicalSorter
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PRIOR = HERE.parent / "dev60"
sys.path[:0] = [str(HERE), str(PRIOR)]
import programme
import edition

IDS = {f"B{i:03}" for i in range(1, 69)} | {f"F{i:03}" for i in range(1, 7)}
OPEN = "OPEN_UNQUALIFIED"
PINS = {
    "runtime/records/programme.json": "0d6169dc92f51481373779907d8b2a2f13e56f2229312c3be8f3e05d3f6f8620",
    "verification/dev60/programme.py": "25e1f45ca2fe1a9aacea7713bdb3af912564483b0db42920e37670534cef390b",
    "verification/dev60/programme.json": "31ff3b111fb1c9e859353d9479848c2f874c2aadf36dbc40001d7eb24bf3fcbc",
}

# Links locate executable work on a requirement. A passing test and an
# independent decision carry separate meanings throughout this report.
LINKS = {
    "archive_comparisons": ("B001 F001 F003",
        "archives/replay.py archives/test_replay.py",
        "Original and current owner comparisons have separate dispositions."),
    "certificates": ("B001 B017 B028 F003",
        "certificates/replay.py certificates/test_replay.py",
        "Numerical certificates and exact rejection controls for seven finite modules."),
    "count_tails": ("B005 B007 B021 B028 F002",
        "tails.py runtime/ffbbp/dev61_count.py tests/test_tails.py",
        "Censored Poisson factors, oracle comparison and journal refusals."),
    "joint_posterior": ("B005 B006 B007 B009 B015 B018 B020 B023 B028 B050 F002",
        "runtime/ffbbp/dev61_posterior.py tests/test_posterior.py",
        "Pinned N29 two-epoch reconstruction, origin sensitivity and conditional Gaussian mixture."),
    "association_bounds": ("B004 B009 B010 B013 B015 B016 B018 B020 B021 B028 B063",
        "runtime/ffbbp/dev61_bounds.py tests/test_bounds.py BOUNDS.md",
        "Finite histories with supplied population transitions and a discrete joint clock."),
    "p2_reference": ("B011 B013 B018 B020 B028",
        "p2/edition.py p2/evidence.py p2/controls.py p2/replay.py",
        "Synthetic R4 reference evidence displays and the original P2 suites."),
    "native_controls": ("B003 B026 B035 B040 F003",
        "native/admission.py native/replay.py native/test_native.py native/requirements-pypi.txt "
        "native/requirements-torch.txt",
        "Worker prerequisites, exact refusal controls and a separate private host procedure."),
    "package": ("B001 B003 B061 B067 F003",
        "edition.py source.json ffbbp_backend.py distribution.py",
        "Source-bound research package, build comparison and installation checks."),
    "programme": ("B001 B068 F005",
        "audit.py test_audit.py lineage.py",
        "Historical decision integrity, references and dependency graph only."),
}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode()


def graph(plan):
    """Check original prerequisites and the full graph including F-requirements."""
    tasks = {r["id"]: r for r in plan["tasks"]}
    check(set(tasks) == IDS and len(plan["tasks"]) == plan["task_count"] == 74, "task census")
    check(plan["remaining"] == sorted(IDS) and plan["independent_acceptances"] == 0
          and plan["policy"] == "PRIVATE / SOFT_ONLY / DENY_FULL_RELEASE", "programme policy")
    for section, codes in (("math", {f"M{i:02}" for i in range(1, 15)}),
                           ("gates", {f"E{i}" for i in range(10)})):
        check(plan[section] == {k: {"evidence": [], "status": OPEN} for k in codes}, section)
        check({k for t in tasks.values() for k in t[section]} == codes, section + " links")
    check(len(plan["profiles"]) == 13 and all(
        p == {"status": "NOT_YET_QUALIFIED", "claim": "SOFT_ONLY",
              "scope_decision": "REQUIRED_OR_EXPLICITLY_PENDING"}
        for p in plan["profiles"].values()), "optional profile decision changed")
    original, combined = {}, {}
    for key, row in tasks.items():
        check(row["status"] == OPEN and row["independent_acceptance"] is False, key + " decision")
        check(len(row["subtasks"]) == 5 and all(
            item["id"] == f"{key}.{i}" and item["sequence"] == i and item["action"].strip()
            for i, item in enumerate(row["subtasks"], 1)), key + " subtasks")
        check(set(row["evidence_paths"]) <= plan["references_sha256"].keys(), key + " references")
        original[key] = row["original_dependencies"]
        deps = original[key] + row["additional_dependencies"]
        check(len(set(deps)) == len(deps) and set(deps) <= IDS, key + " dependencies")
        combined[key] = deps
    check(sum(len(t["subtasks"]) for t in tasks.values()) == plan["subtask_count"] == 370,
          "subtask census")
    TopologicalSorter(original).prepare()
    ancestors = {}
    for key in TopologicalSorter(combined).static_order():
        deps = combined[key]
        ancestors[key] = set(deps).union(*(ancestors[k] for k in deps))
        check(len(ancestors[key]) == tasks[key]["incomplete_ancestors"], key + " ancestor count")
        check(all(tasks[d]["topological_index"] < tasks[key]["topological_index"] for d in deps),
              key + " topological order")
    check({t["topological_index"] for t in tasks.values()} == set(range(1, 75)), "ordering")
    return {"original_edges": sum(map(len, original.values())),
            "combined_edges": sum(map(len, combined.values())),
            "unblocked_by_dependencies": sorted(k for k in combined if not combined[k]),
            "topological_order": sorted(tasks, key=lambda k: tasks[k]["topological_index"])}


def inventory(table, stage):
    """Only runtime/source changes in the candidate. Keep unmatched paths visible."""
    observations = {}
    for name, old in table.items():
        path = ROOT / "runtime" / name
        check(path.resolve().is_relative_to(ROOT / "runtime") and not path.is_symlink(),
              "invalid runtime reference")
        candidate = stage / name[7:] if name.startswith("source/") else path
        row = {"original_sha256": old}
        for label, file in (("checkout", path), ("edition", candidate)):
            digest = programme.digest(file) if file.is_file() else None
            row[label + "_sha256"] = digest
            row[label] = "absent" if digest is None else "match" if digest == old else "changed"
        observations[name] = row
    return observations


def render():
    check(all(programme.digest(ROOT / p) == h for p, h in PINS.items()), "historical pin mismatch")
    prior = programme.render()
    check(encode(prior) == programme.OUT.read_bytes(), "DEV60 programme reconstruction differs")
    plan = programme.read(programme.LAW)
    dag = graph(plan)
    with tempfile.TemporaryDirectory() as work:
        stage = Path(work) / "edition"
        lock = edition.materialize(stage)
        check(lock["release_authorized"] is False and lock["independent_acceptance"] is False,
              "candidate decision")
        refs = inventory(plan["references_sha256"], stage)
        parents = inventory(plan["parent_inputs"], stage)
    packages = {}
    for name, (codes, paths, scope) in LINKS.items():
        ids = codes.split()
        check(len(ids) == len(set(ids)) and set(ids) <= IDS, name + " IDs")
        files = {}
        for path in paths.split():
            file = HERE / path
            check(file.is_file() and not file.is_symlink() and file.resolve().is_relative_to(HERE),
                  name + " evidence path")
            files[file.relative_to(ROOT).as_posix()] = programme.digest(file)
        packages[name] = {"scope": scope, "requirements": ids, "files": files}
    old = {r["id"]: r for r in prior["tasks"]}
    tasks = []
    for row in plan["tasks"]:
        key = row["id"]
        check(old[key]["runtime_reference_sha256"] ==
              {f: refs[f]["checkout_sha256"] for f in row["evidence_paths"]}, key + " reference drift")
        tasks.append({**row, "dev60_evidence": old[key]["dev60_evidence"],
                      "dev61_evidence": [n for n, pkg in packages.items() if key in pkg["requirements"]]})
    summary = {"requirements": len(tasks), "subtasks": plan["subtask_count"],
               "open": sum(r["status"] == OPEN for r in tasks),
               "with_dev61_links": sum(bool(r["dev61_evidence"]) for r in tasks),
               "with_dev60_or_dev61_links": sum(bool(r["dev60_evidence"] or r["dev61_evidence"])
                                                for r in tasks),
               "references": {p: dict(Counter(r[p] for r in refs.values())) for p in ("checkout", "edition")},
               "independent_acceptances": 0, "release_authorized": False}
    return {"schema": "FFBBP_DEV61_PROGRAMME_AUDIT_V1", "summary": summary,
            "historical_inputs": PINS, "edition_source_sha256": lock["source_sha256"],
            "meaning": "Links locate code and checks. No test receipt or qualification follows from a link. "
                       "Reference comparisons use the archived register and the same relative paths.",
            "policy": plan["policy"], "profiles": plan["profiles"], "math": plan["math"],
            "gates": plan["gates"], "dependencies": dag, "parent_inputs": parents, "references": refs,
            "packages": packages, "tasks": tasks}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="write the full audit to a new external JSON file")
    args = parser.parse_args()
    report = render()
    raw = encode(report)
    if args.out:
        check(not args.out.resolve().is_relative_to(ROOT), "external output required")
        with args.out.open("xb") as stream:
            stream.write(raw)
        check(args.out.read_bytes() == raw, "report readback")
    print(json.dumps({**report["summary"], "audit_sha256": sha256(raw).hexdigest()}, sort_keys=True))
