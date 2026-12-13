#!/usr/bin/env python3
"""Check or reproduce the public FFBBP research subset on Python 3.11+."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import unittest

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "source"
RECORDS = ROOT / "records"
MANIFEST = ROOT / "PUBLIC_MANIFEST.json"
SCOPE = "public research subset"
STAGES = ("hermite", "precision", "runtime_demo", "bounds", "science_receipt",
          "dynamic", "privacy_audit", "conformance")
# The journal and bounds contain source identities. Keep the dev52 files
# intact for the pinned replay in verification/diagnostics/replay_dev52.py.
VERSIONED_RECORDS = {"runtime_demo": "dev53/runtime_demo", "bounds": "dev53/bounds"}
# Fixed selection. Dropping a module or finding fewer tests must fail visibly.
TESTS = {
    "adaptive": 8, "batch": 4, "boundary_repairs": 5, "bounds": 23,
    "conformance": 9, "contention": 8, "distribution": 4, "dynamic": 19,
    "dynamic_memory": 4, "hermite": 6, "incremental": 8, "numerical_portability": 3,
    "precision": 7, "privacy": 22, "runtime_journal": 14, "runtime_repair": 10,
    "science": 17, "selection": 11, "service_retries": 10,
}


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def read(name):
    return json.loads((RECORDS / f"{name}.json").read_bytes(), object_pairs_hook=unique)


def inventory(root):
    """Match regular files only, including hidden files. Never follow links."""
    files = {}

    def visit(directory):
        for path in directory.iterdir():
            rel = path.relative_to(root)
            mode = path.lstat().st_mode
            if stat.S_ISDIR(mode):
                visit(path)
            elif not stat.S_ISREG(mode):
                raise ValueError(f"link or special file in runtime tree: {rel}")
            elif (rel.as_posix() != "PUBLIC_MANIFEST.json"
                  and not (rel.parent.name == "__pycache__" and rel.suffix == ".pyc")
                  and ".pytest_cache" not in rel.parts):
                with path.open("rb") as stream:
                    files[rel.as_posix()] = hashlib.file_digest(stream, "sha256").hexdigest()

    visit(root)
    return files


def check():
    if not stat.S_ISREG(MANIFEST.lstat().st_mode):
        raise ValueError("the public manifest must be a regular file")
    raw = MANIFEST.read_bytes()
    manifest = json.loads(raw, object_pairs_hook=unique)
    if (not isinstance(manifest, dict) or set(manifest) != {"schema", "files"}
            or manifest["schema"] != "FFBBP_PUBLIC_RUNTIME_SHA256_V1"):
        raise ValueError("unexpected public manifest schema")
    expected = manifest["files"]
    if not isinstance(expected, dict) or not expected or "ffbbp_build.py" not in expected:
        raise ValueError("missing public file inventory")
    found = inventory(ROOT)
    if found != expected:
        changed = sorted(name for name in found.keys() | expected.keys()
                         if name not in found or name not in expected or found[name] != expected[name])
        raise ValueError(f"{len(changed)} missing, changed or unexpected files: {changed[:8]}")
    return dict(scope=SCOPE, package_files=len(found), manifest_sha256=hashlib.sha256(raw).hexdigest(),
                release_authorized=False)


def status():
    plan = read("programme")
    tasks = plan["tasks"]
    remaining = plan["remaining"]
    required = {f"B{i:03}" for i in range(1, 69)} | {f"F{i:03}" for i in range(1, 7)}
    open_gate = {"status": "OPEN_UNQUALIFIED", "evidence": []}
    if (plan["schema"] != "FFBBP_RESEARCH_EXIT_REVIEW_1"
            or plan["policy"] != "PRIVATE / SOFT_ONLY / DENY_FULL_RELEASE"
            or type(plan["task_count"]) is not int or plan["task_count"] != len(required)
            or type(tasks) is not list or len(tasks) != len(required)
            or {t["id"] for t in tasks} != required
            or type(remaining) is not list or len(remaining) != len(required)
            or set(remaining) != required
            or type(plan["independent_acceptances"]) is not int
            or plan["independent_acceptances"] != 0
            or plan["gates"] != {f"E{i}": open_gate for i in range(10)}
            or plan["math"] != {f"M{i:02}": open_gate for i in range(1, 15)}
            or any(t["status"] != "OPEN_UNQUALIFIED" or t["independent_acceptance"] is not False
                   for t in tasks)):
        raise ValueError("unexpected programme disposition")
    if (type(plan["subtask_count"]) is not int or plan["subtask_count"] != 5 * len(required)
            or any(type(t["subtasks"]) is not list or len(t["subtasks"]) != 5
                   or any(type(s["sequence"]) is not int or s["sequence"] != i
                          or s["id"] != f"{t['id']}.{i}"
                          for i, s in enumerate(t["subtasks"], 1)) for t in tasks)):
        raise ValueError("unexpected programme subtask inventory")
    return dict(historical_policy=plan["policy"], open_requirements=len(tasks),
                independent_acceptances=0, public_test_count=sum(TESTS.values()),
                replay_stages=STAGES, full_private_build_verified=False)


def review_packet():
    """Summarize the published requirements without issuing any acceptance."""
    from ffbbp import advance_privacy_r97 as intake

    contract = (RECORDS / "privacy_r97_requirements.json").read_bytes()
    requirements = intake.requirements(contract)
    tracks = {
        group: dict(signers=list(intake.ROLE_MAP[group]), role=row["role"],
                    exclusions=row["cannot_substitute"],
                    slots=[dict(id=f"{group}.{i:02}", requirement=text, attachment_sha256=None)
                           for i, text in enumerate(row["required_return"], 1)])
        for group, row in requirements.items()
    }
    tasks = [dict(id=t["id"], title=t["title"], status=t["status"], disposition=None)
             for t in read("programme")["tasks"]]
    return dict(schema="FFBBP_PUBLIC_REVIEW_CHECKLIST_1", **status(), tracks=tracks, tasks=tasks,
                intake_status=intake.empty_report(contract), release_authorized=False)


def run_tests(modules):
    sys.path.insert(0, str(ROOT / "tests"))
    suite = unittest.TestSuite()
    for module in modules:
        tests = unittest.defaultTestLoader.loadTestsFromName("test_" + module)
        if unittest.defaultTestLoader.errors:
            raise ImportError(unittest.defaultTestLoader.errors[-1])
        if tests.countTestCases() != TESTS[module]:
            raise ValueError(f"unexpected test count for {module}")
        suite.addTests(tests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if (not result.wasSuccessful() or result.skipped or result.expectedFailures
            or result.testsRun != sum(TESTS[m] for m in modules)):
        raise ValueError("selected tests did not all pass")
    return dict(modules=list(modules), passed=result.testsRun)


def calculate(name):
    if name == "runtime_demo":
        from scripts.advance_runtime import demo
        return demo()
    if name == "hermite":
        from scripts.advance_hermite import run
    elif name == "precision":
        from scripts.advance_precision import run
    elif name == "bounds":
        from scripts.advance_bounds import run
    elif name == "science_receipt":
        from ffbbp.advance_science_design import run, serialized
        return json.loads(serialized(run()))
    elif name == "dynamic":
        from scripts.advance_dynamic_study import run
    elif name == "privacy_audit":
        from scripts.advance_privacy import audit
        return audit((RECORDS / "privacy_r97_requirements.json").read_bytes(), SOURCE)
    elif name == "conformance":
        from ffbbp.advance_conformance import run
    else:
        raise ValueError(f"unknown stage {name}")
    return run()


def replay(stages):
    from ffbbp.common import canonical

    matched = {}
    for name in stages:
        print("Recomputing", name, file=sys.stderr, flush=True)
        actual = canonical(calculate(name))
        expected = canonical(read(VERSIONED_RECORDS.get(name, name)))
        if actual != expected:
            raise ValueError(f"{name} differs from its record, including environment fields "
                             f"(expected {hashlib.sha256(expected).hexdigest()}, "
                             f"observed {hashlib.sha256(actual).hexdigest()})")
        matched[name] = hashlib.sha256(actual).hexdigest()
    return dict(recomputed=list(stages), canonical_sha256=matched, programme_rebuilt_in_memory=False,
                record_paths={s: f"records/{VERSIONED_RECORDS.get(s, s)}.json" for s in stages})


def privacy_on_host():
    """Report a host-specific audit separately from exact historical replay."""
    from ffbbp.common import canonical

    actual = calculate("privacy_audit")
    expected = read("privacy_audit")
    observed = actual["preflight"]["local_mount"]
    recorded = expected["preflight"]["local_mount"]
    states = {"NO_VERIFIED_CGROUP2_MOUNT", "READ_ONLY", "RW_MOUNT_ONLY_UNTESTED"}
    if observed not in states or recorded not in states:
        raise ValueError("unrecognized cgroup mount status")
    current = dict(expected, preflight=dict(expected["preflight"], local_mount=observed))
    if canonical(actual) != canonical(current):
        raise ValueError("privacy audit changed outside the host mount field")
    return dict(observed_mount=observed, recorded_mount=recorded,
                exact_privacy_replay=canonical(actual) == canonical(expected),
                audit_sha256=hashlib.sha256(canonical(actual)).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="op", required=True)
    for name in ("check", "status", "privacy-host", "demo", "review-packet", "require-release"):
        commands.add_parser(name)
    commands.add_parser("test").add_argument("--only", choices=TESTS, nargs="+")
    commands.add_parser("replay").add_argument("--only", choices=STAGES, nargs="+")
    args = parser.parse_args()
    report = check()
    if args.op == "require-release":
        print("DENY_FULL_RELEASE. Research results cannot grant production approval.", file=sys.stderr)
        return 2
    if args.op == "status":
        report.update(status())
    elif args.op != "check":
        os.chdir(ROOT)
        sys.dont_write_bytecode = True
        os.environ.update(PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1",
                          PYTHONPATH=str(SOURCE), OPENBLAS_NUM_THREADS="1",
                          OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
        sys.path.insert(0, str(SOURCE))
        if args.op == "demo":
            report["demo"] = calculate("runtime_demo")
        elif args.op == "privacy-host":
            report.update(privacy_on_host())
        elif args.op == "review-packet":
            report.update(review_packet())
        elif args.op == "test":
            report.update(run_tests(dict.fromkeys(args.only or TESTS)))
        else:
            report.update(replay(dict.fromkeys(args.only or STAGES)))
        if check()["manifest_sha256"] != report["manifest_sha256"]:
            raise ValueError("public manifest changed during execution")
    print(json.dumps(report, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, TypeError, KeyError, ImportError) as error:
        print(f"Check refused: {error}", file=sys.stderr)
        raise SystemExit(1)
