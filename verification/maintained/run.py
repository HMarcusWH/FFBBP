"""Execute one isolated shard and publish checked identities, including exclusions."""
import argparse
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
import traceback

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import plan
import owners
from owners import maintenance, require, sweep
import cert
import history
import study
import native_cases

PASS = [[phase, "passed", False] for phase in ("setup", "call", "teardown")]


def verify(rows, events, junit, code):
    names = events["collected"]
    require(names.keys() == rows.keys() and all(plan.fingerprint(v) == k for k, v in names.items()),
            "wrong collection")
    active = {names[k] for k, r in rows.items() if not r["external"]}
    require(code == 0 and not events["problems"] and junit.keys() == active, "execution or JUnit mismatch")
    require(len(events["phases"]) == len(active) and all(v == PASS for v in events["phases"].values()),
            "missing or unsuccessful phase, skip or xfail")
    require(all(v["outcome"] == "passed" for v in junit.values()), "unsuccessful verdict")
    return {k: {"identity": names[k], "status": "external" if r["external"] else "passed"} for k, r in rows.items()}


def prepare(module, source, work):
    stage = work / "source"
    if module == owners.LEGACY:
        return work / "r92/source", work, owners.prepare_legacy(source, work)
    shutil.copytree(source, stage)
    if module == owners.CUSTODY:
        return stage, work, owners.prepare_custody(work)
    if module == plan.EXTENT:
        shutil.copyfile(HERE / module, work / module)
        return stage, work, {}
    env = {}
    if module == owners.U01:
        owners.prepare_u01(stage, source)
    else:
        routes = [m for m in (cert, history, study, native_cases) if module in m.MODULES]
        require(len(routes) <= 1, "ambiguous preparation")
        if routes:
            env = routes[0].prepare(stage, module) or {}
    if "D24BT_PHASE2_SOURCE_ROOT" in env:
        require(env.pop("D24BT_PHASE2_SOURCE_ROOT") == str(stage), "foreign phase root")
    require(env.keys() <= sweep.FIXTURE_ENVIRONMENT, "unexpected fixture variable")
    return stage, stage, env


def run_module(module, rows, source, pristine):
    start = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="maintained-") as tmp:
        work = Path(tmp).resolve()
        helper = work / "helper"
        helper.mkdir(mode=0o700)
        if module in study.HOST:
            work.chmod(0o711)
        stage, cwd, fixtures = prepare(module, source, work)
        before = sweep.inventory(stage)
        pins = history.runtime_pins() if module in (history.MODULES - history.WITNESSES) | {owners.U01} else {}
        for key in before.keys() | pristine.keys():
            if key.startswith(("ffbbp/", "ffbbp_research_reference/")):
                if key in pristine and before.get(key) == pins.get(key, pristine[key]):
                    continue
                require(module in cert.MODULES and key in pristine and key in before and
                        cert.allowed_rebinding(module, key, (source / key).read_bytes(), (stage / key).read_bytes()),
                        "runtime changed: " + key)
        env = sweep.child_environment(stage, helper, helper / "unused")
        for key in sweep.FIXTURE_ENVIRONMENT:
            env.pop(key, None)
        env.update(fixtures)
        shutil.copyfile(HERE / "probe.py", helper / "maintained_probe.py")
        (helper / "plan.json").write_bytes(sweep.canonical(dict(
            source=str(stage), expected=sorted(rows), external=sorted(k for k, r in rows.items() if r["external"]))))
        command = [sys.executable, "-B", "-m", "pytest", "-p", "no:cacheprovider", "-p", "maintained_probe",
                   "--rootdir=.", "--tb=short", "-q", "--junitxml=" + str(helper / "suite.xml"), module]
        job = subprocess.run(command, cwd=cwd, env=env, stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, timeout=1800)
        if job.returncode:
            print(job.stdout.decode(errors="replace")[-3500:], flush=True)
        events = json.loads((helper / "events.json").read_bytes())
        junit = sweep.junit((helper / "suite.xml").read_bytes())
        results = verify(rows, events, junit, job.returncode)
        after = sweep.inventory(stage)
        changed = sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))
        require(not changed, "source changed during tests " + str(changed[:5]))
        return dict(results=results, seconds=round(time.monotonic() - start, 3),
                    prepared_sha256=sweep.sha(sweep.canonical(before)))


def execute(profile, out, commit):
    rows = plan.selection(plan.manifest(), profile)
    packages = ("pytest", "numpy", "scipy", "torch", "gpytorch", "torch-geometric")
    versions = {d.name.lower(): d.version for d in metadata.distributions() if d.name.lower() in packages}
    report = dict(profile=profile, commit=commit, source=plan.SOURCE, counts=plan.counts(rows),
                  python=platform.python_version(), platform=platform.platform(), packages=versions,
                  blas=os.environ["OPENBLAS_CORETYPE"], disabled=os.getenv("NPY_DISABLE_CPU_FEATURES", ""),
                  modules={}, errors=[])
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "source"
        require(maintenance.materialize(source)["source_sha256"] == plan.SOURCE, "incorrect source")
        pristine = sweep.inventory(source)
        expected = {p for p in pristine if p.startswith(("tests/test_", "tests_subset/test_")) and p.endswith(".py")}
        require(expected == {r["module"] for r in plan.manifest().values()} -
                {owners.LEGACY, owners.CUSTODY, plan.EXTENT}, "unmapped test module")
        for module in sorted({r["module"] for r in rows.values()}):
            try:
                subset = {k: r for k, r in rows.items() if r["module"] == module}
                run = run_module(module, subset, source, pristine)
                print(module, len(subset), run["seconds"], flush=True)
                report["modules"][module] = run
            except Exception:
                print("ERROR", module, flush=True)
                traceback.print_exc()
                report["errors"].append(module)
        require(sweep.inventory(source) == pristine, "base changed")
    out.mkdir(parents=True, exist_ok=True)
    (out / (profile + ".json")).write_bytes(sweep.canonical(report))
    require(not report["errors"], str(report["errors"]))
    print(profile, report["counts"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", required=True, choices=plan.PROFILES)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--commit", default="local")
    args = parser.parse_args()
    os.environ.update(OPENBLAS_CORETYPE="Haswell", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1",
                      OMP_NUM_THREADS="1", NUMEXPR_NUM_THREADS="1", PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")
    if args.profile in plan.PUBLIC:
        os.environ["NPY_DISABLE_CPU_FEATURES"] = cert.cert_profiles.DISABLE
    execute(args.profile, args.out, args.commit)
