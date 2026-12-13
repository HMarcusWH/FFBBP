"""Run and reconcile a public source sweep without changing the historical R8 ledger.

Every module gets an isolated source copy. A pytest plugin records collection
before execution, so interruption, skipped tests and collection errors cannot
be reported as a complete pass. All 8,028 historical identities remain in the
coverage report, including absent overlays and separately qualified strict cases.
This is a current-source development receipt, never independent acceptance.
"""
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
import hashlib
import importlib.util
from importlib import metadata
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT / "runtime/source"
R8 = ROOT / "runtime/evidence/r8"
SCHEMA = "FFBBP_DEV54_PUBLIC_SOURCE_SWEEP_V1"
RUNNER_SHA256 = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
# Source tests sometimes display their process environment in failure messages.
# Retain only execution settings and explicitly inspected fixture locations.
# No token, authentication, proxy or unrelated service variable is inherited.
EXECUTION_ENVIRONMENT = frozenset({
    "PATH", "HOME", "USERPROFILE", "SYSTEMROOT", "SystemRoot", "WINDIR",
    "COMSPEC", "PATHEXT", "TMPDIR", "TMP", "TEMP", "LANG", "LC_ALL", "LC_CTYPE", "TZ",
    "OPENBLAS_CORETYPE", "OPENBLAS_NUM_THREADS", "NPY_DISABLE_CPU_FEATURES",
    "OMP_NUM_THREADS", "MKL_NUM_THREADS", "MKL_CBWR", "NUMEXPR_NUM_THREADS", "CUDA_VISIBLE_DEVICES",
})
FIXTURE_ENVIRONMENT = frozenset({
    "FFBBP_N24_INPUT_DIR", "N21_INDEXED_ARCHIVE", "N22_INDEXED_ARCHIVE",
    "R02_NATIVE_ROOT", "R02_CHECKPOINT", "R02_IMAGE_ROOT",
    "U08_STONESOUP_ROOT", "U08_TRACKEVAL_ROOT", "FFBBP_U08_TRACKEVAL_ARCHIVE",
    "U08C_RUNTIME_ARCHIVE", "FFBBP_P0_N33_DB",
})


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def inventory(source):
    entries = {}
    for path in sorted(source.rglob("*")):
        rel = path.relative_to(source)
        if "__pycache__" in rel.parts or ".pytest_cache" in rel.parts:
            continue
        if path.is_symlink():
            raise ValueError("linked source input: " + rel.as_posix())
        if path.is_file():
            entries[rel.as_posix()] = sha(path.read_bytes())
        elif not path.is_dir():
            raise ValueError("special source input: " + rel.as_posix())
    if not entries:
        raise ValueError("empty source")
    return entries


def historical():
    spec = importlib.util.spec_from_file_location("r8_snapshot_check", R8 / "check.py")
    checker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(checker)
    checker.verify((R8 / "summary.json").read_bytes(), (R8 / "identities.csv").read_bytes())
    with (R8 / "identities.csv").open(newline="") as stream:
        return list(csv.DictReader(stream))


def strict_identities():
    spec = importlib.util.spec_from_file_location("ci18_verifier", ROOT / "ci18/verify.py")
    verifier = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(verifier)
    return {sha(key.encode()) for key in verifier.check_plan()}


def environment():
    packages = {}
    for dist in metadata.distributions():
        name = dist.metadata.get("Name")
        if name:
            if name in packages:
                raise ValueError("duplicate installed distribution: " + name)
            packages[name] = dist.version
    effective = child_environment("<snapshot>", "<helper>", "<collection>")
    profile = subprocess.run([sys.executable, "-I", "-B", str(HERE / "public_profile.py")],
                             capture_output=True, text=True, env=effective)
    try:
        numerical = json.loads(profile.stdout)
    except (ValueError, TypeError):
        numerical = None
    return {"python": platform.python_version(), "platform": sys.platform,
            "machine": platform.machine(), "libc": list(platform.libc_ver()),
            "packages": dict(sorted(packages.items())),
            "numerical_profile": numerical,
            "matches_public_replay_profile": profile.returncode == 0,
            "dispatch_environment": {key: effective.get(key) for key in
                ("OPENBLAS_CORETYPE", "OPENBLAS_NUM_THREADS", "NPY_DISABLE_CPU_FEATURES",
                 "OMP_NUM_THREADS", "MKL_NUM_THREADS", "MKL_CBWR")}}


def module_path(identity):
    """Only the original 7,879 source IDs have directly runnable source modules."""
    prefix = identity.split("::", 1)[0].split(".")
    if len(prefix) == 2 and prefix[0] in {"tests", "tests_subset"}:
        if prefix[1].isidentifier() and prefix[1].startswith("test_"):
            return "/".join(prefix) + ".py"
    return None


def junit(raw):
    if b"<!DOCTYPE" in raw or b"<!ENTITY" in raw:
        raise ValueError("unsupported JUnit declaration")
    root = ET.fromstring(raw)
    suites = list(root) if root.tag == "testsuites" else [root]
    if len(suites) != 1 or suites[0].tag != "testsuite":
        raise ValueError("expected one JUnit suite")
    suite = suites[0]
    found = {}
    for case in suite:
        if case.tag in {"properties", "system-out", "system-err"}:
            continue
        if case.tag != "testcase":
            raise ValueError("unexpected JUnit entry")
        key = case.attrib["classname"] + "::" + case.attrib["name"]
        if key in found:
            raise ValueError("duplicate JUnit identity: " + key)
        marks = [c for c in case if c.tag not in {"properties", "system-out", "system-err"}]
        if len(marks) > 1 or any(c.tag not in {"failure", "error", "skipped"} for c in marks):
            raise ValueError("ambiguous JUnit verdict")
        result = "passed" if not marks else {"failure": "failed", "error": "error", "skipped": "skipped"}[marks[0].tag]
        detail = "" if not marks else " ".join(marks[0].get("message", "").split())[:500]
        found[key] = {"outcome": result, "detail": detail}
    if len(found) != len(list(root.iter("testcase"))):
        raise ValueError("nested JUnit testcase")
    counts = Counter(row["outcome"] for row in found.values())
    for field, value in (("tests", len(found)), ("failures", counts["failed"]),
                         ("errors", counts["error"]), ("skipped", counts["skipped"])):
        if int(suite.attrib[field]) != value:
            raise ValueError("inconsistent JUnit " + field)
    return found


# Pytest's own address normalizer is used, and every name is checked against
# JUnit after execution. This helper is written outside the candidate source.
PLUGIN = '''import json, os
from pathlib import Path
from _pytest.junitxml import mangle_test_address

def pytest_collection_finish(session):
    rows = []
    for item in session.items:
        parts = mangle_test_address(item.nodeid)
        rows.append({"nodeid": item.nodeid, "identity": ".".join(parts[:-1]) + "::" + parts[-1]})
    Path(os.environ["FFBBP_SWEEP_COLLECTION"]).write_text(json.dumps({
        "collected": rows, "collection_errors": session.testsfailed}, sort_keys=True) + "\\n")
'''


def child_environment(stage, helper, collection_path):
    inherited = {key: value for key, value in os.environ.items()
                 if key in EXECUTION_ENVIRONMENT | FIXTURE_ENVIRONMENT}
    inherited.update(PYTHONPATH=os.pathsep.join((str(stage), str(helper))),
                     PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1", PYTEST_DISABLE_PLUGIN_AUTOLOAD="1",
                     FFBBP_SWEEP_COLLECTION=str(collection_path), HF_HUB_OFFLINE="1",
                     OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1",
                     NUMEXPR_NUM_THREADS="1", D24BT_PHASE2_SOURCE_ROOT=str(stage))
    return inherited


def run_module(module, source, source_map, out, timeout, warnings_error):
    tag = module.removesuffix(".py").replace("/", ".")
    log_path, xml_path, collection_path = [out / (tag + suffix) for suffix in (".log", ".xml", ".collection.json")]
    start = time.monotonic()
    row = {"module": module, "returncode": None, "timed_out": False, "outcomes": {},
           "collected": [], "collection_errors": None, "source_unchanged": False}
    with tempfile.TemporaryDirectory(prefix="ffbbp-module-") as temp:
        stage = Path(temp) / "source"
        shutil.copytree(source, stage, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"))
        plugin = Path(temp) / "dev54_collection_plugin.py"
        plugin.write_text(PLUGIN)
        env = child_environment(stage, temp, collection_path)
        argv = [sys.executable, "-B", "-m", "pytest", "-p", "no:cacheprovider", "-p", "dev54_collection_plugin",
                "--rootdir=.", "--continue-on-collection-errors", "--tb=short", "-q",
                "--junitxml=" + str(xml_path), module]
        if warnings_error:
            argv += ["-W", "error"]
        with log_path.open("xb") as stream:
            process = subprocess.Popen(argv, cwd=stage, env=env, stdout=stream, stderr=subprocess.STDOUT,
                                       start_new_session=(os.name == "posix"))
            try:
                row["returncode"] = process.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                row["timed_out"] = True
                if os.name == "posix":
                    import signal
                    os.killpg(process.pid, signal.SIGKILL)
                else:
                    process.kill()
                row["returncode"] = process.wait()
        row["source_unchanged"] = inventory(stage) == source_map
    row["seconds"] = round(time.monotonic() - start, 3)
    if collection_path.exists():
        collected = json.loads(collection_path.read_bytes())
        row["collected"] = collected["collected"]
        row["collection_errors"] = collected["collection_errors"]
        keys = [r["identity"] for r in row["collected"]]
        if len(keys) != len(set(keys)):
            raise ValueError("duplicate collection identity in " + module)
    if xml_path.exists():
        row["outcomes"] = junit(xml_path.read_bytes())
    row["files"] = {p.name: sha(p.read_bytes()) for p in (log_path, xml_path, collection_path) if p.exists()}
    expected = {r["identity"] for r in row["collected"]}
    failures = sum(r["outcome"] in {"failed", "error"} for r in row["outcomes"].values())
    row["receipt_valid"] = (row["returncode"] == int(bool(failures))
                            and row["source_unchanged"] and not row["timed_out"]
                            and row["collection_errors"] == 0
                            and bool(expected) and expected == row["outcomes"].keys())
    row["complete"] = row["receipt_valid"]
    row["all_passed"] = row["complete"] and row["returncode"] == 0 and all(r["outcome"] == "passed" for r in row["outcomes"].values())
    return row


def coverage(rows, runs):
    current = {}
    strict = strict_identities()
    for module, run in sorted(runs.items()):
        for identity, outcome in run["outcomes"].items():
            digest = sha(identity.encode())
            if digest in current:
                raise ValueError("duplicate observed identity across modules")
            current[digest] = {"identity": identity, "module": module, "receipt_valid": run.get("receipt_valid", False), **outcome}
    result = []
    frozen = {row["frozen_identity_sha256"] for row in rows}
    for row in rows:
        digest = row["frozen_identity_sha256"]
        observed = current.get(digest)
        module = module_path(row["test_identity"])
        disposition = (observed["outcome"] if observed["receipt_valid"] else "unqualified_observation") if observed else ("historical_overlay_inputs_required" if module is None else "unobserved")
        result.append({"historical_identity": row["test_identity"], "frozen_identity_sha256": digest,
                       "historical_selection": row["selection"], "current_outcome": disposition,
                       "observed_identity": observed["identity"] if observed else None,
                       "observed_outcome": observed["outcome"] if observed else None,
                       "detail": observed["detail"] if observed else "",
                       "strict_guest_qualification_required": digest in strict})
    return result, [current[key] for key in sorted(current.keys() - frozen)]


def report(rows, source_map, modules, runs, finished=False, profile=None):
    covered, extra = coverage(rows, runs)
    complete = finished and set(runs) == set(modules) and all(r["complete"] for r in runs.values())
    return {"schema": SCHEMA, "source_sha256": sha(canonical(source_map)), "source_files": len(source_map),
            "runner_sha256": RUNNER_SHA256, "environment": profile,
            "inherited_environment_names": sorted(EXECUTION_ENVIRONMENT | FIXTURE_ENVIRONMENT),
            "strict_plan_sha256": sha((ROOT / "ci18/plan.json").read_bytes()),
            "r8_identities_sha256": sha((R8 / "identities.csv").read_bytes()),
            "python": sys.version.split()[0], "planned_modules": modules, "completed_modules": len(runs),
            "finished": finished, "complete_selected_collection": complete,
            "selected_all_passed": complete and all(r["all_passed"] for r in runs.values()),
            "historical_counts": dict(Counter(r["current_outcome"] for r in covered)),
            "historical_identities": covered, "new_or_unmatched_observations": extra,
            "runs": runs, "independent_acceptance": False, "release_authorized": False,
            "full_8028_requalification": False}


def write_report(out, body):
    temp = out / "report.tmp"
    temp.write_bytes(canonical(body))
    temp.replace(out / "report.json")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", help="execute selected current modules")
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--out", type=Path, help="new output directory outside the source checkout")
    parser.add_argument("--module", action="append", default=[], help="exact source test path; repeatable")
    parser.add_argument("--jobs", type=int, choices=range(1, 9), default=2)
    parser.add_argument("--timeout", type=int, default=600, help="seconds per module; timeout remains incomplete")
    parser.add_argument("--allow-warnings", action="store_true")
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error("timeout must be positive")
    source = args.source.resolve(strict=True)
    rows = historical()
    source_map = inventory(source)
    available = sorted(p for p in source_map if p.startswith(("tests/", "tests_subset/")) and Path(p).name.startswith("test_") and p.endswith(".py"))
    modules = args.module or available
    if len(set(modules)) != len(modules) or any(m not in available for m in modules):
        parser.error("test modules must be unique existing test files")
    summary = {"schema": SCHEMA, "historical_identities": len(rows), "source_sha256": sha(canonical(source_map)),
               "source_files": len(source_map), "available_modules": len(available), "selected_modules": modules,
               "historical_source_ids": sum(module_path(r["test_identity"]) in source_map for r in rows),
               "historical_overlay_ids": sum(module_path(r["test_identity"]) is None for r in rows),
               "independent_acceptance": False, "release_authorized": False}
    if not args.run:
        print(json.dumps(summary, sort_keys=True, indent=2))
        return 0
    if args.out is None:
        parser.error("--run requires --out")
    out = args.out.resolve()
    if out.exists() or out.is_relative_to(source) or out.is_relative_to(ROOT):
        parser.error("use a new output directory outside the repository and source")
    out.mkdir(parents=True, mode=0o700)
    (out / "source-manifest.json").write_bytes(canonical(source_map))
    (out / "plan.json").write_bytes(canonical(summary))
    runs = {}
    profile = environment()
    # Freeze once before any worker starts. Edits in the working tree cannot
    # change the source used by later modules in a long sweep.
    with tempfile.TemporaryDirectory(prefix="ffbbp-sweep-") as temp:
        snapshot = Path(temp) / "source"
        shutil.copytree(source, snapshot, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache"))
        if inventory(snapshot) != source_map:
            raise ValueError("source changed while creating snapshot")
        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            futures = {pool.submit(run_module, module, snapshot, source_map, out, args.timeout,
                                   not args.allow_warnings): module for module in modules}
            for future in as_completed(futures):
                module = futures[future]
                try:
                    runs[module] = future.result()
                except Exception as exc:
                    runs[module] = {"module": module, "outcomes": {}, "complete": False,
                                    "all_passed": False, "runner_error": str(exc)}
                write_report(out, report(rows, source_map, modules, runs, profile=profile))
                print(json.dumps({"module": module, "done": len(runs), "of": len(modules),
                                  "all_passed": runs[module]["all_passed"],
                                  "outcomes": dict(Counter(r["outcome"] for r in runs[module]["outcomes"].values()))}), flush=True)
    body = report(rows, source_map, modules, runs, finished=True, profile=profile)
    write_report(out, body)
    print(json.dumps({k: body[k] for k in ("complete_selected_collection", "selected_all_passed", "historical_counts", "source_sha256")}))
    return 0 if body["selected_all_passed"] else (1 if body["complete_selected_collection"] else 2)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, KeyError, OSError, TypeError, ET.ParseError) as exc:
        raise SystemExit("Source sweep refused: " + str(exc))
