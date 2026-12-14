"""Observe the eleven outstanding host identities without changing their tests.

Run only on disposable research hosts. The ten UID/namespace cases need a root
Linux coordinator; the cgroup case is a *negative* admission test on a separate
ordinary restricted host/container. This runner never changes kernel policy,
delegates cgroups, adds capabilities, or imports real observations/credentials.

``--measure`` returns success only for a complete, source-bound observation
ledger; failed/skipped test outcomes remain failed/skipped in that ledger.
``--qualify`` additionally requires every selected identity to pass. Neither
mode grants independent host qualification or release authorization.
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import ctypes.util
import hashlib
from importlib import metadata
import json
import os
from pathlib import Path
import platform
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT / "runtime/source"
LEGACY = ROOT / "runtime/regression/legacy/fixtures"
PROTOCOL = HERE.parent / "fixtures/dev58/N29_PROTOCOL_FROZEN_BEFORE_CHALLENGE.json"
SCHEMA = "FFBBP_DEV58_HOST_OBSERVATIONS_V1"
PROTOCOL_SHA = "2aeec600d7cb2cb24b3814644391874c2357e196532f1582573617f56f7aee1e"
OBSERVATIONS_SHA = "35cf3fe2f10bdfccae9629a7d38439377fafc35302cde65e782adfa29237533d"
OBSERVATIONS_REL = "evidence/n29/N29_OBSERVATIONS_ONLY.json"
TEST_PINS = {
    "tests/test_n32_local_boundary.py": "2896e583414ebb8d4b7750b5d1da790121a2c6242256de32c8d8524bbd57ee21",
    "tests/test_n33_namespace_broker.py": "0af48bfc63b50f288ade2409018ebd4e33f98770a9cb8d5673b942e2ca433fe2",
    "tests/test_n34_atomic_commit.py": "7b77ddb4fd93722051193e119884d8a3fa1a502b69355f6e952c17cde618ba81",
    "tests/test_p1_n29_owner_integration.py": "1a07989b425deb7f798560f3c6caa491bdff2272a658ba730953d1836c17af2d",
}
LEGACY_PINS = {
    "r93/tests/test_r92_process.py": "860c74949f075bcece6e78c55bb21eb5e2d47e42d10542cbfc959b30d753c8d3",
    "r93/tests/test_r92.py": "2ba145427f8740e462e94345d34afd5051cc50ef91216025e6d9ed9a93ad7855",
    "r90/external/r83/fixtures/R83_SYNTHETIC_JOINT_LAW.json": "6d718479be001922d1c735861f060ce2903f24b500442dbeb6ad1fbf98610309",
    "r90/external/r88/fixtures/R88_FROZEN_PROTOCOL.json": "6211ffbabc14822d4d72392acbbf7a58f46cff4b280d376b7bffd4785cb43449",
}
PUBLIC_IDENTITIES = (
    "tests.test_n32_local_boundary::test_real_unprivileged_uid_and_no_new_privileges",
    "tests.test_n32_local_boundary::test_kernel_rejects_access_to_root_secret_and_journal",
    "tests.test_n32_local_boundary::test_killed_worker_wall_budget",
    "tests.test_n32_local_boundary::test_kernel_address_space_enforcement",
    "tests.test_n32_local_boundary::test_kernel_cpu_limit_enforcement",
    "tests.test_n32_local_boundary::test_kernel_fsize_limit_enforcement",
    "tests.test_n33_namespace_broker::test_fail_closed_unavailable_namespace_launcher",
    "tests.test_n33_namespace_broker::test_actual_network_namespace_seccomp_and_protected_key",
    "tests.test_n34_atomic_commit::test_actual_n33_namespaced_worker_to_n34_atomic_commit",
    "tests.test_p1_n29_owner_integration::test_real_N33_worker_to_N34_commit_under_P1_contract",
)
LEGACY_IDENTITY = "r92.tests.test_r92_process.Process::test_09_actual_kernel_cgroup_refuses_non_delegated_host"
ALL_IDENTITIES = PUBLIC_IDENTITIES + (LEGACY_IDENTITY,)
GROUPS = {"public": PUBLIC_IDENTITIES, "legacy": (LEGACY_IDENTITY,), "all": ALL_IDENTITIES}
FLAGS = {
    "host_qualified": False,
    "positive_cgroup_enforcement_qualified": False,
    "independent_host_administration": False,
    "independent_acceptance": False,
    "release_authorized": False,
    "historical_receipts_modified": False,
    "host_policy_changed": False,
    "evaluator_truth_persisted": False,
}


def require(value, message):
    if not value:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def file_sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inventory(root):
    found = {}
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        if "__pycache__" in rel.parts or ".pytest_cache" in rel.parts:
            continue
        require(not path.is_symlink(), "linked source input: " + str(rel))
        if path.is_file():
            found[rel.as_posix()] = file_sha(path)
        else:
            require(path.is_dir(), "special source input: " + str(rel))
    require(found, "empty source tree")
    return found


def validate_inputs():
    require(file_sha(PROTOCOL) == PROTOCOL_SHA, "changed frozen N29 protocol")
    for rel, expected in TEST_PINS.items():
        require(file_sha(SOURCE / rel) == expected, "historical test changed: " + rel)
    for rel, expected in LEGACY_PINS.items():
        require(file_sha(LEGACY / rel) == expected, "legacy input changed: " + rel)
    ledger = ROOT / "verification/evidence/DEV54_SWEEP_IDENTITIES.csv"
    with ledger.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    required = {row["historical_identity"]: row["frozen_identity_sha256"] for row in rows
                if row["historical_identity"] in ALL_IDENTITIES}
    require(required == {name: sha(name.encode()) for name in ALL_IDENTITIES},
            "historical host identity mismatch")
    require({row["historical_identity"] for row in rows if row["reason_key"] == "HOST_QUALIFICATION"}
            == set(PUBLIC_IDENTITIES), "historical host selection changed")


def environment(extra=None):
    """Never inherit authentication, runner tokens, Git configuration or fixtures."""
    env = {"PATH": os.defpath, "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8",
           "HOME": "/nonexistent", "PYTHONDONTWRITEBYTECODE": "1",
           "PYTHONNOUSERSITE": "1", "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
           "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"}
    env.update(extra or {})
    return env


def read_optional(path):
    try:
        return Path(path).read_text().strip()
    except OSError as exc:
        return {"unavailable": type(exc).__name__}


def host_inventory():
    status = read_optional("/proc/self/status")
    fields = {}
    if isinstance(status, str):
        for line in status.splitlines():
            key, _, value = line.partition(":")
            if key in {"Uid", "Gid", "CapEff", "NoNewPrivs", "Seccomp", "Seccomp_filters"}:
                fields[key] = value.strip()
    mountinfo = read_optional("/proc/self/mountinfo")
    mounts = ([line for line in mountinfo.splitlines() if " - cgroup2 " in line]
              if isinstance(mountinfo, str) else [])
    packages = {}
    for name in ("pytest", "numpy", "scipy", "cryptography", "psutil"):
        try:
            packages[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            packages[name] = None
    return {
        "platform": sys.platform, "machine": platform.machine(), "kernel": platform.release(),
        "python": platform.python_version(), "libc": list(platform.libc_ver()),
        "euid": os.geteuid(), "egid": os.getegid(), "process_status": fields,
        "os_release": read_optional("/etc/os-release"), "packages": packages,
        "runner_image": {k: os.environ.get(k) for k in ("ImageOS", "ImageVersion")},
        "unshare_present": Path("/usr/bin/unshare").is_file(),
        "libseccomp": ctypes.util.find_library("seccomp"),
        "cgroup2_mounts": mounts,
        "cgroup_controllers": read_optional("/sys/fs/cgroup/cgroup.controllers"),
        "cgroup_subtree_control": read_optional("/sys/fs/cgroup/cgroup.subtree_control"),
        "kernel_policy": {path: read_optional(path) for path in (
            "/proc/sys/kernel/unprivileged_userns_clone", "/proc/sys/user/max_user_namespaces",
            "/proc/sys/kernel/apparmor_restrict_unprivileged_userns")},
    }


FIXTURE_PROGRAM = r'''
import hashlib, importlib.util, json, sys
from pathlib import Path
source, protocol_path, target = map(Path, sys.argv[1:])
protocol = json.loads(protocol_path.read_bytes())
expected = dict(protocol['source_sha256'])
expected.update({
 'ffbbp_research_reference/__init__.py': 'e09360e8f8cc5f91d6af728ffbfd951b19543aababfaf3bed19aff1323d34dc0',
 'ffbbp_research_reference/w3_independent_oracle.py': 'b313295b4f2865bdb00318247a148c85a529d1bcad7bf1b259cf83c3749001e6',
})
def dig(path): return hashlib.sha256(path.read_bytes()).hexdigest()
assert all(dig(source / name) == value for name, value in expected.items())
assert protocol['schema'] == 'FFBBP_N29_FROZEN_VARIABLE_INTEGRATION_PROTOCOL_V1'
assert len(protocol['cases']) == 18
sys.path.insert(0, str(source))
from ffbbp_research_reference.n29_independent_generator import generate
spec = importlib.util.spec_from_file_location('dev58_original_encoder', source / 'scripts/run_n29_variable_campaign.py')
module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
cases = []
for row in protocol['cases']:
    observation, evaluator_truth = generate(row['index'], row['seed'])
    cases.append(observation)
    del evaluator_truth
raw = module.jd({'schema': 'FFBBP_N29_SYNTHETIC_OBSERVATIONS_ONLY_V1', 'cases': cases}).encode()
assert hashlib.sha256(raw).hexdigest() == '35cf3fe2f10bdfccae9629a7d38439377fafc35302cde65e782adfa29237533d'
assert len(raw) == 29174
assert all(dig(source / name) == value for name, value in expected.items())
for name, imported in tuple(sys.modules.items()):
    if name == 'ffbbp' or name.startswith(('ffbbp.', 'ffbbp_research_reference')):
        assert Path(imported.__file__).resolve().is_relative_to(source.resolve())
target.parent.mkdir(parents=True, exist_ok=True)
with target.open('xb') as stream: stream.write(raw)
print(json.dumps({'cases': len(cases), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
                  'truth_persisted': False}, sort_keys=True))
'''


PLUGIN = r'''
import json, os, sys
from pathlib import Path
from _pytest.junitxml import mangle_test_address

def pytest_collection_finish(session):
    rows = []
    for item in session.items:
        parts = mangle_test_address(item.nodeid)
        rows.append({'nodeid': item.nodeid, 'identity': '.'.join(parts[:-1]) + '::' + parts[-1]})
    Path(os.environ['DEV58_COLLECTION']).write_text(json.dumps({
        'collected': rows, 'collection_errors': session.testsfailed}, sort_keys=True) + '\n')

def pytest_sessionfinish(session, exitstatus):
    source = Path(os.environ['DEV58_SOURCE']).resolve()
    paths = {}
    for name, module in tuple(sys.modules.items()):
        if name == 'ffbbp' or name.startswith(('ffbbp.', 'ffbbp_research_reference')):
            path = Path(module.__file__).resolve()
            paths[name] = str(path.relative_to(source)) if path.is_relative_to(source) else None
    Path(os.environ['DEV58_IMPORTS']).write_text(json.dumps({
        'paths': paths, 'all_from_source': bool(paths) and all(paths.values())}, sort_keys=True) + '\n')
'''


def run_process(argv, *, cwd, env, log, timeout):
    """Bound the parent and clean only observed descendants with matching birth times."""
    import psutil
    observed = {}
    started = time.monotonic()
    timed_out = False
    leaked = []
    with log.open("xb") as stream:
        proc = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                                stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
        parent = psutil.Process(proc.pid)
        while proc.poll() is None:
            try:
                for child in parent.children(recursive=True):
                    observed[(child.pid, child.create_time())] = child
            except psutil.NoSuchProcess:
                pass
            if time.monotonic() - started > timeout:
                timed_out = True
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                break
            time.sleep(.05)
        code = proc.wait(timeout=10)
        for (pid, born), child in observed.items():
            try:
                if child.is_running() and child.create_time() == born and child.status() != psutil.STATUS_ZOMBIE:
                    leaked.append(pid)
                    child.kill()
            except psutil.NoSuchProcess:
                pass
        _, alive = psutil.wait_procs(list(observed.values()), timeout=3)
        cleanup_ok = all(not p.is_running() or p.status() == psutil.STATUS_ZOMBIE for p in alive)
    return {"returncode": code, "timed_out": timed_out,
            "elapsed_seconds": round(time.monotonic() - started, 6),
            "observed_descendants": len(observed), "lingering_descendants_killed": len(leaked),
            "descendant_cleanup_complete": cleanup_ok}


def parse_junit(raw):
    require(b"<!DOCTYPE" not in raw and b"<!ENTITY" not in raw, "unsafe JUnit declarations")
    root = ET.fromstring(raw)
    require(root.tag == "testsuites" and len(root) == 1 and root[0].tag == "testsuite",
            "expected one JUnit suite")
    suite = root[0]
    cases = list(suite.findall("testcase"))
    require(len(cases) == 1 and len(list(root.iter("testcase"))) == 1,
            "expected exactly one JUnit identity")
    case = cases[0]
    marks = [c for c in case if c.tag not in {"properties", "system-out", "system-err"}]
    require(len(marks) <= 1 and all(c.tag in {"failure", "error", "skipped"} for c in marks),
            "ambiguous test outcome")
    outcome = "passed" if not marks else {"failure": "failed", "error": "error", "skipped": "skipped"}[marks[0].tag]
    for key, expected in (("tests", 1), ("failures", int(outcome == "failed")),
                          ("errors", int(outcome == "error")), ("skipped", int(outcome == "skipped"))):
        require(int(suite.attrib[key]) == expected, "JUnit count mismatch: " + key)
    return {"identity": case.attrib["classname"] + "::" + case.attrib["name"],
            "outcome": outcome,
            "detail": "" if not marks else " ".join(marks[0].get("message", "").split())[:1000]}


def nodeid(identity):
    module, function = identity.split("::")
    if identity == LEGACY_IDENTITY:
        return "r92/tests/test_r92_process.py::Process::" + function
    return module.replace(".", "/") + ".py::" + function


def execute_case(identity, index, source, legacy, helper, temporary, out):
    key = f"case-{index:02}"
    base = out / key
    base.mkdir()
    cwd = legacy if identity == LEGACY_IDENTITY else source
    env = environment({"PYTHONPATH": os.pathsep.join((str(source), str(helper))),
                       "DEV58_SOURCE": str(source), "DEV58_COLLECTION": str(base / "collection.json"),
                       "DEV58_IMPORTS": str(base / "imports.json"),
                       "FFBBP_R92_PARENT_WORK_ROOT": str(legacy)})
    argv = [sys.executable, "-B", "-m", "pytest", "-p", "no:cacheprovider", "-p", "dev58_host_plugin",
            "--rootdir=.", "--basetemp=" + str(temporary / key), "--tb=short", "-q", "-W", "error",
            "--junitxml=" + str(base / "tests.xml"), nodeid(identity)]
    measured = run_process(argv, cwd=cwd, env=env, log=base / "process.log", timeout=240)
    raw_files = {p.name: file_sha(p) for p in sorted(base.iterdir())}
    complete = False
    observation = {"identity": identity, "outcome": "unobserved", "detail": "Incomplete process evidence"}
    try:
        collection = json.loads((base / "collection.json").read_bytes())
        imports = json.loads((base / "imports.json").read_bytes())
        observation = parse_junit((base / "tests.xml").read_bytes())
        require(collection == {"collection_errors": 0, "collected": [
            {"identity": identity, "nodeid": nodeid(identity)}]}, "collection does not match exact selected identity")
        require(imports["all_from_source"] is True and imports["paths"]
                and all(imports["paths"].values()), "wrong import provenance")
        require(observation["identity"] == identity, "JUnit identity differs from collection")
        require(measured["returncode"] == int(observation["outcome"] in {"failed", "error"})
                and not measured["timed_out"] and measured["descendant_cleanup_complete"]
                and measured["lingering_descendants_killed"] == 0, "inconsistent or incomplete subprocess")
        complete = True
    except (OSError, ValueError, KeyError, TypeError, ET.ParseError) as exc:
        observation["evidence_error"] = str(exc)
    return {**observation, "historical_identity_sha256": sha(identity.encode()),
            "collection_complete": complete, "execution": measured, "artifact_directory": key,
            "artifacts": raw_files}


def make_stage(source, legacy, original):
    shutil.copytree(SOURCE, source, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache", "*.pyc"))
    require(inventory(source) == original, "source changed while copying")
    for rel in LEGACY_PINS:
        renamed = rel.replace("r93/", "r92/", 1) if rel.startswith("r93/") else rel
        target = legacy / renamed
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(LEGACY / rel, target)
    (legacy / "r92/source").symlink_to(source, target_is_directory=True)
    # Only public code and public synthetic fixtures are traversable by UID65534.
    # Test-created keys, databases and pytest temporary directories are separate.
    for directory in (source, *[p for p in source.rglob("*") if p.is_dir()]):
        directory.chmod(0o755)
    for path in source.rglob("*"):
        if path.is_file():
            path.chmod(0o644)


def measure(group, out):
    require(sys.platform == "linux", "this host campaign requires Linux")
    validate_inputs()
    out = out.absolute()
    require(not out.exists() and not out.resolve().is_relative_to(ROOT), "new output outside checkout required")
    require(all(not p.is_symlink() for p in (out, *out.parents)), "linked output ancestor")
    out.mkdir(parents=True, mode=0o700)
    original = inventory(SOURCE)
    (out / "source-manifest.json").write_bytes(canonical(original))
    (out / "host.json").write_bytes(canonical(host_inventory()))
    helper_sha = file_sha(Path(__file__))
    selected = GROUPS[group]
    with tempfile.TemporaryDirectory(prefix="ffbbp-dev58-host-") as temp:
        stage = Path(temp)
        stage.chmod(0o755)
        source, legacy = stage / "source", stage / "legacy"
        make_stage(source, legacy, original)
        temporary = stage / "private-tests"
        temporary.mkdir(mode=0o700)
        helper = stage / "helpers"
        helper.mkdir(mode=0o700)
        (helper / "dev58_host_plugin.py").write_text(PLUGIN)
        fixture_path = source / OBSERVATIONS_REL
        fixture = run_process([sys.executable, "-I", "-B", "-c", FIXTURE_PROGRAM,
                               str(source), str(PROTOCOL), str(fixture_path)],
                              cwd=stage, env=environment(), log=out / "fixture.log", timeout=60)
        require(fixture["returncode"] == 0 and not fixture["timed_out"] and fixture["descendant_cleanup_complete"],
                "observations fixture reproduction failed")
        require(file_sha(fixture_path) == OBSERVATIONS_SHA, "wrong reproduced observations")
        fixture_path.parent.chmod(0o755)
        fixture_path.chmod(0o644)
        shutil.copyfile(fixture_path, out / "N29_OBSERVATIONS_ONLY.json")
        expected = original | {OBSERVATIONS_REL: OBSERVATIONS_SHA}
        require(inventory(source) == expected, "unexpected staged source/fixture change")
        rows = []
        for index, identity in enumerate(selected):
            rows.append(execute_case(identity, index, source, legacy, helper, temporary, out))
            print(json.dumps({"identity": identity, "outcome": rows[-1]["outcome"],
                              "collection_complete": rows[-1]["collection_complete"]}), flush=True)
        unchanged = inventory(source) == expected
        legacy_unchanged = all(file_sha(legacy / (rel.replace("r93/", "r92/", 1) if rel.startswith("r93/") else rel))
                               == value for rel, value in LEGACY_PINS.items())
    live_unchanged = inventory(SOURCE) == original and file_sha(Path(__file__)) == helper_sha
    validate_inputs()
    complete = unchanged and legacy_unchanged and live_unchanged and all(r["collection_complete"] for r in rows)
    record = {"schema": SCHEMA, "group": group, "selected_identities": list(selected),
              "source_sha256": sha(canonical(original)), "source_files": len(original),
              "runner_sha256": helper_sha, "protocol_sha256": PROTOCOL_SHA,
              "fixture_sha256": OBSERVATIONS_SHA, "fixture_reproduction": fixture,
              "fixture_log_sha256": file_sha(out / "fixture.log"),
              "test_source_pins": TEST_PINS, "legacy_input_pins": LEGACY_PINS,
              "host_sha256": file_sha(out / "host.json"),
              "source_unchanged_observed": unchanged and legacy_unchanged and live_unchanged,
              "complete_observation_ledger": complete,
              "all_selected_passed": complete and all(r["outcome"] == "passed" for r in rows),
              "counts": dict(sorted(Counter(r["outcome"] for r in rows).items())), "cases": rows,
              "measurement_scope": "UNCHANGED_SELECTED_HISTORICAL_TEST_BODIES_ON_CURRENT_SOURCE",
              "non_skipped_nonmock_observations": sum(r["outcome"] != "skipped" and r["collection_complete"]
                                                      and r["identity"] != PUBLIC_IDENTITIES[6] for r in rows),
              "mocked_launcher_identity": PUBLIC_IDENTITIES[6],
              **FLAGS}
    (out / "report.json").write_bytes(canonical(record))
    require(complete, "incomplete host evidence; inspect report.json")
    return record


def validate_report(path):
    """Re-read raw files and reconstruct the result; never reinterpret nonpasses."""
    path = path.resolve(strict=True)
    report = json.loads(path.read_bytes())
    require(report["schema"] == SCHEMA and report["group"] in GROUPS, "host report schema")
    selected = GROUPS[report["group"]]
    require(report["selected_identities"] == list(selected), "changed selected host set")
    require({key: report[key] for key in FLAGS} == FLAGS, "unsupported host claim promotion")
    require(report["runner_sha256"] == file_sha(Path(__file__)), "different host runner")
    require(report["protocol_sha256"] == PROTOCOL_SHA and report["fixture_sha256"] == OBSERVATIONS_SHA,
            "wrong fixture lineage")
    require(report["test_source_pins"] == TEST_PINS and report["legacy_input_pins"] == LEGACY_PINS,
            "changed historical test inputs")
    source = json.loads((path.parent / "source-manifest.json").read_bytes())
    require(report["source_sha256"] == sha(canonical(source)) and report["source_files"] == len(source),
            "source manifest binding")
    require(source == inventory(SOURCE), "host report belongs to different current source")
    require(file_sha(path.parent / "N29_OBSERVATIONS_ONLY.json") == OBSERVATIONS_SHA,
            "corrupt observations-only artifact")
    require(file_sha(path.parent / "fixture.log") == report["fixture_log_sha256"], "fixture log binding")
    fixture = report["fixture_reproduction"]
    require(fixture["returncode"] == 0 and fixture["timed_out"] is False
            and fixture["descendant_cleanup_complete"] is True
            and fixture["lingering_descendants_killed"] == 0, "fixture reproduction incomplete")
    require(file_sha(path.parent / "host.json") == report["host_sha256"], "host inventory binding")
    require(report["source_unchanged_observed"] is True, "changed host source")
    observed = []
    require(len(report["cases"]) == len(selected), "host case cardinality")
    for index, (identity, row) in enumerate(zip(selected, report["cases"], strict=True)):
        require(row["identity"] == identity and row["historical_identity_sha256"] == sha(identity.encode()),
                "wrong historical identity")
        require(row["artifact_directory"] == f"case-{index:02}", "invalid case artifact directory")
        folder = path.parent / row["artifact_directory"]
        require(set(row["artifacts"]) == {"collection.json", "imports.json", "process.log", "tests.xml"},
                "missing raw case artifact")
        for name, digest in row["artifacts"].items():
            require(file_sha(folder / name) == digest, "changed raw artifact")
        collection = json.loads((folder / "collection.json").read_bytes())
        require(collection == {"collection_errors": 0, "collected": [
            {"identity": identity, "nodeid": nodeid(identity)}]}, "raw collection mismatch")
        imports = json.loads((folder / "imports.json").read_bytes())
        require(imports["all_from_source"] is True and imports["paths"] and all(imports["paths"].values()),
                "raw import provenance mismatch")
        parsed = parse_junit((folder / "tests.xml").read_bytes())
        require(all(row[key] == parsed[key] for key in ("identity", "outcome", "detail")), "raw JUnit mismatch")
        execution = row["execution"]
        require(row["collection_complete"] is True and execution["timed_out"] is False
                and execution["descendant_cleanup_complete"] is True
                and execution["lingering_descendants_killed"] == 0
                and execution["returncode"] == int(row["outcome"] in {"failed", "error"}), "raw process mismatch")
        observed.append(row["outcome"])
    require(report["complete_observation_ledger"] is True, "incomplete host report")
    require(report["counts"] == dict(Counter(observed)), "host summary count mismatch")
    require(report["all_selected_passed"] is all(value == "passed" for value in observed), "host pass promotion")
    require(report["mocked_launcher_identity"] == PUBLIC_IDENTITIES[6]
            and report["non_skipped_nonmock_observations"] == sum(
                row["outcome"] != "skipped" and row["identity"] != PUBLIC_IDENTITIES[6]
                for row in report["cases"]), "host observation scope mismatch")
    return report


def combine(paths, require_pass):
    reports = [validate_report(path) for path in paths]
    identities = [row["identity"] for report in reports for row in report["cases"]]
    require(len(identities) == len(set(identities)), "duplicate host identity across reports")
    require(set(identities) == set(ALL_IDENTITIES), "not all eleven host identities observed")
    require(len({report["source_sha256"] for report in reports}) == 1, "mixed host source versions")
    results = {row["identity"]: row["outcome"] for report in reports for row in report["cases"]}
    passed = all(value == "passed" for value in results.values())
    result = {"schema": "FFBBP_DEV58_HOST_RECONCILIATION_V1", "identities": results,
              "source_sha256": reports[0]["source_sha256"], "complete_observation_ledger": True,
              "all_eleven_passed": passed, "counts": dict(Counter(results.values())),
              "reports": [{"group": r["group"], "sha256": file_sha(p)} for p, r in zip(paths, reports)], **FLAGS}
    print(json.dumps(result, indent=2, sort_keys=True))
    return int(require_pass and not passed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--measure", choices=tuple(GROUPS))
    action.add_argument("--qualify", choices=tuple(GROUPS))
    action.add_argument("--check-reports", nargs="+", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--require-all-passed", action="store_true")
    args = parser.parse_args()
    if args.check_reports:
        return combine(args.check_reports, args.require_all_passed)
    require(args.out is not None, "--out is required for measurement")
    report = measure(args.measure or args.qualify, args.out)
    print(json.dumps({key: report[key] for key in ("group", "counts", "complete_observation_ledger", "all_selected_passed")}))
    return int(bool(args.qualify) and not report["all_selected_passed"])


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, KeyError, OSError, TypeError, ET.ParseError) as exc:
        raise SystemExit("Host observation refused: " + str(exc))
