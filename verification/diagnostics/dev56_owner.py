"""Compare finite B017 numerical paths in two separately owned source trees."""
import argparse
from collections import Counter
import csv
from fractions import Fraction
from hashlib import sha256
from itertools import product
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = HERE.parent / "evidence"
SOURCE = ROOT / "runtime/source"
sys.path.insert(0, str(HERE))
import dev54_math_historical_replay as history

CURRENT_SHA = "cf02ebd5177b86277ca54ad7b6cd33a23d0d3f5b47e87ca74254d92d04da6416"
HISTORICAL_SHA = "c0ec49c155dbb5049e28cb80487401894821adf203fbbced49b69207b9c886a8"
SWEEP_SHA = "016a17a390f8e492ac3dfc02740ab8a2124d020eb076a4823f43d14471995f18"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def trace_tests(output):
    """Observe unmodified pytest runs. Monitor application calls from startup."""
    import pytest
    calls = Counter()
    budgets = []
    raised = set()
    common = str(Path.cwd() / "ffbbp/common.py")
    monitor = sys.monitoring
    tool = monitor.PROFILER_ID
    monitor.use_tool_id(tool, "DEV56 observed calls")

    def enter(code, offset):
        if code.co_filename != common:
            return monitor.DISABLE
        calls[code.co_qualname] += 1
        if code.co_qualname == "Budget.__post_init__":
            frame = sys._getframe(1)
            require(frame.f_code is code, "unobserved budget input")
            caller = frame.f_back.f_back
            budget = frame.f_locals["self"]
            budgets.append((caller.f_globals.get("__name__"), caller.f_code.co_qualname,
                            repr(budget)))

    def refusal(code, offset, exc):
        # An expected-error test can pass by catching an earlier owner refusal.
        if type(exc).__name__ == "Refusal" and "ffbbp/common.py" in str(exc):
            test = os.environ.get("PYTEST_CURRENT_TEST", "")
            if test.endswith(" (call)"):
                raised.add(test.removesuffix(" (call)"))

    monitor.register_callback(tool, monitor.events.PY_START, enter)
    monitor.register_callback(tool, monitor.events.RAISE, refusal)
    monitor.set_events(tool, monitor.events.PY_START | monitor.events.RAISE)
    try:
        status = pytest.main(["-q", "-p", "no:cacheprovider", "--color=no", "--tb=short",
                              "--junitxml=" + str(output / "tests.xml"), *history.MODULES])
    finally:
        monitor.set_events(tool, 0)
        monitor.register_callback(tool, monitor.events.PY_START, None)
        monitor.register_callback(tool, monitor.events.RAISE, None)
        monitor.free_tool_id(tool)
    observed = {"calls": calls, "budgets": budgets, "raised": sorted(raised)}
    (output / "calls.json").write_bytes(history.canonical(observed))
    return status


def numerical_probe():
    """New paired measurements of runtime primitives, never issuing a certificate."""
    from ffbbp import b017_native_exp15 as rates
    from ffbbp import b017_native_transition_n19 as transition
    from ffbbp.b017_native_emission_n20 import overapprox_worlds
    from ffbbp.b017_n23_issued_ideal import validate_model
    from ffbbp.continuous_influence import _base_stub, _beta_logpdf
    from ffbbp.e7_e3g_population_quadrature import beta_quantiles
    from ffbbp.e7_e3g_selected_gaussian import selected_epoch_likelihood
    from ffbbp.interacting_group import _poisson

    transcript = {}

    def record(name, rows, count):
        digest = sha256()
        total = 0
        for row in rows:
            digest.update(history.canonical(row) + b"\n")
            total += 1
        require(total == count, name + " census changed")
        transcript[name] = {"rows": count, "sha256": digest.hexdigest()}

    cases, m, profile = validate_model(Path.cwd())
    base = m.group.base
    first, birth, survivor, _ = rates.w_closure(m)
    record("first_worlds", ((world, p.hex()) for world, p in first), 1058)
    weights = birth | survivor

    def targets():
        for w, field, site, extent, sensor in product(
                sorted(weights), range(2), range(2), range(2), ("A", "B")):
            core = field, 1, ((0, site, w),), ((0,),)
            _, key, value = m.target_rates((core, ((0, extent),)), sensor)[0]
            yield w, field, site, extent, sensor, key, value.hex()

    record("N15_rates", targets(), 320)
    parents = [None] + [((0, 1, ((0, 0, w),), ((0,),)), ((0, 0),)) for w in sorted(birth)]
    entries = []
    for old in parents:
        nodes = beta_quantiles(m, old, 0, 2)
        shape = m.group.influence_shapes(old[0] if old else None, 0)
        for axis, (a, b) in enumerate(shape):
            for x in sorted({w[axis] for w, _ in nodes}):
                entries.append((old, axis, a.hex(), b.hex(), x.hex(), _beta_logpdf(x, a, b).hex()))
    record("N16_N17_quantile_logpdf", entries, 20)
    record("N17_poisson", ((k, _poisson(k, base.birth_rate).hex()) for k in range(3)), 3)
    stubs = sorted({_base_stub(m.group, w[0]) for w, _ in first}, key=repr)
    record("N18_population", ((old, base.population_kernel(old)) for old in [None, *stubs]), 23)
    _, groups, spatial, _, _ = transition.support(m)
    record("N19_groups", ((k, base.group_kernel(*v)) for k, v in sorted(groups.items())), 89)
    record("N19_spatial", ((k, m.group.spatial_kernel(*v)) for k, v in sorted(spatial.items())), 5030)

    def emissions(epoch, support):
        for world in overapprox_worlds(support):
            a = selected_epoch_likelihood(m, world, epoch, profile, "A")
            b = selected_epoch_likelihood(m, world, epoch, profile, "B")
            require(a > 0 and a.hex() == b.hex(), "emission route disagreement")
            yield world, a.hex(), b.hex()

    e0, c06 = cases[0][3]
    same, c08 = cases[1][3]
    require(same.to_dict() == e0.to_dict(), "initial epoch disagreement")
    record("N20_initial", emissions(e0, birth), 546)
    record("N20_C06", emissions(c06, weights), 12962)
    record("N20_C08", emissions(c08, weights), 12962)
    # N23 model validation above plus finite local sensitivity probes. These
    # are deliberately separate from its source-restricted proof production.
    def perturb():
        for w, field, site, extent, sign in product(
                sorted(weights), range(2), range(2), range(2), (-1, 1)):
            moved = (w[0] + sign * 2**-47, w[1] - sign * 2**-47)
            for x, y in zip(w, moved, strict=True):
                require(0 < abs(Fraction(x)-Fraction(y)) <= Fraction(1, 10**14),
                        "N23 diagnostic perturbation outside radius")
            core = field, 1, ((0, site, moved),), ((0,),)
            world = core, ((0, extent),)
            spatial = m.group.spatial_kernel(None, (0,), ((0,),), field, (moved,))
            yield world, spatial, [selected_epoch_likelihood(m, world, ep, profile).hex()
                                   for ep in (e0, c06, c08)]

    record("N23_perturbed_singleton_worlds", perturb(), 320)
    return transcript


def pinned(name, expected):
    raw = (DATA / name).read_bytes()
    require(sha256(raw).hexdigest() == expected, f"{name} changed")
    return raw


def classify(output, expected, historical):
    """Require the complete test order and exact set of preflight refusals."""
    tags = Counter()
    rows = list(ET.parse(output / "tests.xml").iter("testcase"))
    selectors = [r.attrib["classname"].replace(".", "/") + ".py::" + r.attrib["name"]
                 for r in rows]
    require(selectors == expected, "executed pytest selection drift")
    csv_rows = csv.DictReader(pinned("DEV54_SWEEP_IDENTITIES.csv", SWEEP_SHA).decode().splitlines())
    owners = {r["frozen_identity_sha256"] for r in csv_rows
              if r["reason_key"] in {"ORIGINAL_COMMON_OWNER", "N17_ORIGINAL_ABI"}}
    require(len(owners) == 35, "owner selection changed")
    blocked = []
    for row in rows:
        if not len(row):
            tags["passed"] += 1
            continue
        require(len(row) == 1 and row[0].tag in {"error", "failure"}, "unexpected test outcome")
        reason = row[0].attrib["message"]
        require("ffbbp.common.Refusal:" in reason and "ffbbp/common.py" in reason,
                "unexpected refusal reason")
        tags[row[0].tag] += 1
        blocked.append(row.attrib["classname"] + "::" + row.attrib["name"])
    blocked_sha = {sha256(name.encode()).hexdigest() for name in blocked}
    require(blocked_sha == (set() if historical else owners), "refusal identities changed")
    calls = json.loads((output / "calls.json").read_bytes())
    require(calls["calls"].get("<module>") == 1 and calls["calls"].get("digest", 0) > 0,
            "common.py monitor inactive")
    require("normalized" not in calls["calls"], "normalization path exercised")
    passed = {key for key, row in zip(selectors, rows, strict=True) if not len(row)}
    require(set(calls["raised"]) <= set(selectors), "unrecognized refusal selector")
    caught = sorted(passed.intersection(calls["raised"]))
    if not historical:
        require(len(caught) == 50, "owner refusals in passing controls changed")
    return {"outcomes": dict(tags), "observed_common_entries": calls["calls"],
            "passed_with_owner_refusal_during_call": caught,
            "budget_inputs": calls["budgets"], "refused": sorted(blocked)}


def compare(path, python, old, new, original, historical):
    env = os.environ.copy()
    env.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1",
               PYTHONDONTWRITEBYTECODE="1", PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")
    for key in ("PYTHONPATH", "PYTHONHOME", "PYTEST_ADDOPTS"):
        env.pop(key, None)
    if historical:
        env.pop("NPY_DISABLE_CPU_FEATURES", None)
        env["OPENBLAS_CORETYPE"] = "SkylakeX"
        profile = history.PROBE
    else:
        profile = ("import sys, numpy, scipy, json; "
                   "print(json.dumps([sys.version.split()[0], numpy.__version__, scipy.__version__]))")
    measured = json.loads(subprocess.check_output([python, "-I", "-B", "-c", profile],
                                                  env=env, timeout=30))
    if not historical:
        require(measured == ["3.12.16", "2.3.5", "1.17.0"], "public numerical profile changed")
    else:
        require(measured == original["profile"], "historical profile changed")

    def run(source, label):
        out = path / label
        out.mkdir()
        args = [python, "-I", "-B", str(Path(__file__).resolve())]
        probes = subprocess.check_output([*args, "--probe"], env=env, cwd=source, timeout=300)
        if historical:
            with (out / "pytest.log").open("xb") as log:
                result = subprocess.run([*args, "--trace", str(out)], cwd=source,
                                        env=env, timeout=900, stdout=log, stderr=subprocess.STDOUT)
            require(result.returncode == (0 if source == old else 1), "unexpected pytest exit")
            trace = classify(out, original["original_test_identities"], source == old)
        else:
            trace = None
        return json.loads(probes), trace

    lhs, initial = run(old, "prior")
    rhs, current = run(new, "candidate")
    require(history.canonical(lhs) == history.canonical(rhs), "numerical transcripts disagree")
    report = {"profile": measured, "matching_transcripts": lhs}
    if historical:
        require(initial["budget_inputs"] == current["budget_inputs"], "different budget paths")
        budgets = initial["budget_inputs"]
        require(len(budgets) == 10 and all(c == "<module>" and "timeout_seconds=120.0," in b
                                           for _, c, b in budgets), "unexpected budget callers")
        report["identical_import_budgets"] = sorted(module for module, _, _ in budgets)
        report["budget_repr"] = sorted({b for _, _, b in budgets})
        for key, value in (("historical", initial), ("current", current)):
            del value["budget_inputs"]
            report[key] = value
    return report


def audit(historical_python):
    original = json.loads(pinned("DEV54_HISTORICAL_NUMERICS.json", HISTORICAL_SHA))
    candidate = json.loads(pinned("DEV56_SOURCE.json", CURRENT_SHA))
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        with tempfile.TemporaryFile() as archive:
            subprocess.run(["git", "-c", "core.autocrlf=false", "--no-replace-objects",
                            "archive", "--format=tar", history.BASE, "runtime/source"],
                           cwd=ROOT, stdout=archive, check=True)
            archive.seek(0)
            with tarfile.open(fileobj=archive) as stored:
                stored.extractall(work, filter="data")
        old = work / "runtime/source"
        new = shutil.copytree(SOURCE, work / "candidate-source", symlinks=True)
        before = history.inventory(old)
        require(sha256(history.canonical(before)).hexdigest() == original["source_inventory_sha256"],
                "historical source mismatch")
        require(history.inventory(new) == candidate, "current source mismatch")
        require(all(before[k] == candidate[k] == v for k, v in original["modules"].items()),
                "original tests changed")
        report = {"schema": "FFBBP_DEV56_NUMERICAL_OWNER_COMPARISON_V1",
                  "audit_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
                  "baseline": history.BASE, "current_source_manifest_sha256": CURRENT_SHA,
                  "historical_evidence_sha256": HISTORICAL_SHA,
                  "common_sha256": [a["ffbbp/common.py"] for a in (before, candidate)],
                  "new_credit_for_owner_refusals": 0, "historical_assertions_modified": False,
                  "current_owner_certificates_issued": False, "release_authorized": False,
                  "public": compare(work, sys.executable, old, new, original, False)}
        if historical_python:
            other = work / "frozen-profile"
            other.mkdir()
            report["historical_profile"] = compare(other, str(historical_python.absolute()),
                                                   old, new, original, True)
        require(history.inventory(old) == before and history.inventory(new) == candidate,
                "owner changed during comparison")
        return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--historical-python", type=Path, help="Additional pinned CPython 3.13.5")
    parser.add_argument("--check", action="store_true", help="Compare every replayed field to the receipt")
    options = parser.parse_args()
    report = audit(options.historical_python)
    if options.check:
        saved = json.loads((DATA / "DEV56_OWNER.json").read_bytes())
        if not options.historical_python:
            del saved["historical_profile"]
        require(history.canonical(saved) == history.canonical(report), "owner receipt drift")
        print("Matched numerical paths. Historical pytest replay:", bool(options.historical_python))
    else:
        print(json.dumps(report, allow_nan=False, sort_keys=True, indent=2))


if __name__ == "__main__":
    if sys.argv[1:] == ["--probe"]:
        sys.path.insert(0, str(Path.cwd()))
        print(json.dumps(numerical_probe(), allow_nan=False))
    elif sys.argv[1:2] == ["--trace"]:
        sys.path.insert(0, str(Path.cwd()))
        sys.exit(trace_tests(Path(sys.argv[2])))
    else:
        main()
