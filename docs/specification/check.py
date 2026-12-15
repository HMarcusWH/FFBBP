"""Run DEV62 specification witnesses against the installed DEV61 distribution."""
from __future__ import annotations

import argparse
from dataclasses import replace
from fractions import Fraction as F
from hashlib import sha256
from importlib.metadata import distribution
from itertools import product
import json
import math
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EDITION = "2.0.0.post2.dev61+build20261215.1"
PROGRAMME_SHA = "0d6169dc92f51481373779907d8b2a2f13e56f2229312c3be8f3e05d3f6f8620"


def require(condition, label):
    if not condition:
        raise ValueError(f"specification mismatch: {label}")


def installed():
    import ffbbp

    dist = distribution("ffbbp-runtime")
    source = Path(ffbbp.__file__).resolve()
    require(dist.version == ffbbp.__version__ == EDITION, "installed version")
    require(source == dist.locate_file("ffbbp/__init__.py").resolve(), "installation path")
    require(not source.is_relative_to(ROOT / "runtime"), "checkout shadowing")
    require(sys.flags.isolated and __debug__, "use python -I without optimization")
    return dist.version


def crosswalk():
    rows = json.loads((HERE / "MATHEMATICAL_OBLIGATION_CROSSWALK.json").read_bytes())
    require(rows["edition"] == "DEV62" and rows["runtime"] == EDITION, "edition")
    require(rows["baseline"] == "b0f2ea6ef1a1fb8aa620b7c1acfbac518e42a433", "baseline")
    require(rows["independent_acceptance"] is False, "admission")
    require(rows["source"] == "runtime/records/programme.json", "programme path")
    source = (ROOT / rows["source"]).read_bytes()
    require(sha256(source).hexdigest() == rows["source_sha256"] == PROGRAMME_SHA, "programme")
    programme = json.loads(source)
    obligations = rows["obligations"]
    require(obligations.keys() == programme["math"].keys(), "mathematical obligations")
    tags = 0
    for name, row in obligations.items():
        ids = [t["id"] for t in programme["tasks"] if name in t["math"]]
        require(row["tasks"] == ids, f"{name} task membership")
        tags += len(ids)
        require(row["status"] == programme["math"][name]["status"] == "OPEN_UNQUALIFIED", name)
        for key in ("sections", "scope", "open_review", "reading_guide", "evidence_paths"):
            require(row[key], f"{name} missing {key}")
        for path in row["evidence_paths"]:
            item = (ROOT / path).resolve()
            require(item.is_relative_to(ROOT) and item.is_file(), f"{name} missing {path}")
        for ref in row["sections"]:
            filename, fragment = ref.split("#")
            page = (HERE / filename).resolve()
            require(page.parent == HERE and page.suffix == ".md", ref)
            headings = re.findall(r"^## (.+)$", page.read_text(encoding="utf-8"), flags=re.M)
            require(fragment in [h.lower().replace(" ", "-") for h in headings], ref)
    require(tags == 149, "task to obligation links")
    return {"obligations": len(obligations), "task_links": tags}


def close(actual, expected, label):
    require(math.isclose(actual, expected, rel_tol=2e-13, abs_tol=0), label)


def demo():
    from ffbbp import multisensor_group as mg

    model = mg.demo_model()
    prior = model.transitions(None)
    require(len(prior) == 26 and min(prior.values()) > 0, "initial support")
    close(math.fsum(prior.values()), 1, "initial mass")
    together = model.group_kernel((), (0, 1))[((0, 1),)]
    close(together, 1 / (1 + math.exp(0.8)), "two births at different sites")
    # Check every transition row. For one recorded zero, either clutter alone
    # or exactly one live slot supplies the mark. Compute without either solver.
    n = 0
    for world in prior:
        close(math.fsum(model.transitions(world).values()), 1, "transition row")
        field, sites, _ = world
        for sensor in model.sensors:
            live = [(i, s) for i, s in enumerate(sites) if s >= 0]
            miss = [1 - sensor.detection_by_state[s] for _, s in live]
            empty = math.prod(miss) * math.exp(-sensor.clutter_rate)
            one = empty * sensor.clutter_rate * sensor.clutter_mix[0]
            for j, (i, site) in enumerate(live):
                response = math.fsum(a * b for a, b in zip(
                    model.response_weights[i], model.field_values[field], strict=True))
                p = sensor.mark_one_by_state[site]
                mark_zero = (1 - p) / (1 - p + p * math.exp(sensor.field_gain * response))
                one += empty / miss[j] * sensor.detection_by_state[site] * mark_zero
            for fn in (mg.likelihood_A, mg.likelihood_B):
                close(fn(model, world, sensor, ()), empty, "active empty")
                close(fn(model, world, sensor, (0,)), one, "single mark")
                n += 2
    return {"states": len(prior), "emission_comparisons": n,
            "two_birth_group_probability": round(together, 12)}


def identification():
    from ffbbp import e7_s7_automaton as engine
    from ffbbp.e7_s7_causal_counterexample import construct_worlds
    from ffbbp.finite_quotient import check_quotient

    base = engine.equivalence_exact(*construct_worlds())
    require(base["status"] == "EXACT_EQUALITY" and base["all_finite_horizons"], "alias")
    a, b = construct_worlds(include_independent_probes=True)
    mask = (True,) * 4
    word = ((None, None, 0, 0),)
    gap = engine.probability_forward(a, word) - engine.probability_forward(b, word)
    tv = engine.exact_one_epoch_tv(a, b, mask)
    require(gap == F(1, 16) and tv == F(3, 16), "probe experiment")
    states = ("A", "B", "C")
    mapping = {"A": 0, "B": 0, "C": 1}
    kernel = {s: {t: int(s == t) for t in states} for s in states}
    obs = {s: {"y": 1, "z": 0} for s in states}
    changed = {**kernel, "B": kernel["C"]}
    result = check_quotient(states, kernel, obs, mapping, interventions={"move": changed})
    require(result["baseline"]["passes"], "baseline quotient")
    require(not result["interventions"]["move"]["passes"], "transition intervention")
    changed_obs = {**obs, "B": {"y": 0, "z": 1}}
    require(not check_quotient(states, kernel, changed_obs, mapping)["baseline"]["passes"],
            "observation intervention")
    return {"original": base["status"], "probe_gap": str(gap), "full_mask_tv": str(tv)}


def variation():
    from ffbbp import dev54_finite_bounds as tv

    a, b = [F(1, 2), 0, 0, F(1, 2)], [0, F(1, 2), F(1, 2), 0]
    for i in (0, 1):
        for law in (a, b):
            require(sum(w for x, w in zip(product((0, 1), repeat=2), law, strict=True)
                        if x[i]) == F(1, 2), "fair marginals")
    require(tv.total_variation(a, b) == 1, "disjoint path laws")
    posterior = tv.normalize([99, 9900])
    require(posterior[1] == F(100, 101), "future evidence")
    event = tv.normalized_event_interval([2, 1], [4, 3], [True, False])
    require(event == (F(2, 5), F(4, 5)), "complementary endpoints")
    require(tv.posterior_box([2, 1], [4, 3], [F(1, 2)] * 2)["tv_upper"] == F(3, 10),
            "free rectangle TV")
    k = [["4/5", "1/5"], ["1/5", "4/5"]]
    require(tv.transition_bound(1, [1, 0], k, k)["tv_upper"] == F(3, 5), "row diameter")
    try:
        tv.likelihood_bound(1, [1, 0], [1, 0], [1, 1], [1, 1])
    except tv.UnresolvedEvidence as exc:
        require("not separated" in str(exc), "target floor refusal")
    else:
        raise ValueError("missing target floor accepted")
    return {"trajectory_tv": 1, "smoothed_omission": str(posterior[1]),
            "unresolved_floor_refused": True}


def repeated_marks():
    from ffbbp.dev61_bounds import association_smoothing

    states = [{"label": "only", "cardinality": 1}]
    emitter = {"objects": [{"id": "object", "detection": 1, "mark": [1]}],
               "clutter_mark": [1], "clutter_count": [0, 1]}
    request = {
        "schema": "FFBBP_DEV61_ASSOCIATION_HISTORY_V1",
        "history": {
            "schema": "FFBBP_DEV59_FINITE_HISTORY_V1",
            "target": {"model": "one-emitter", "history": "one-scan"},
            "states": states, "precision_bits": 80,
            "initial": {"target_lower": [1], "target_upper": [1], "approximate_weights": [1]},
            "epochs": [{"name": "same", "transition": None, "events": [],
                        "prune": None, "observation": {"kind": "missing"}}],
        },
        "clocks": [{"name": "fixed", "probability": 1, "acquisitions": {"scan": "same"}}],
        "scans": [{"id": "scan", "sensor": "A", "arrival": 1, "marks": [0, 0],
                   "alphabet": 1, "models": {"same": {"only": emitter}}}],
    }
    for k in (1, 2):
        result = association_smoothing(request, association_width=k, beam_width=2)
        require(list(map(F, result["evidence_interval"])) == [1, 1], "permutation factor")
        require(F(result["joint_tv_upper"]) == 1 - F(k, 2), "origin omission")
        paths = result["paths"]
        require(len(paths) == k and all(F(p["approximate_probability"]) == F(1, k)
                                         for p in paths), "origin probabilities")
    origins = {tuple(p["origins"]["scan"]) for p in paths}
    require(origins == {(None, "object"), ("object", None)}, "distinct origins")
    return {"assignments": len(origins), "top_one_tv": "1/2", "top_two_tv": "0"}


def observation_laws():
    """Compare selected and unreported probabilities without numerical quadrature."""
    from ffbbp.u07_count_laws import CountFactor
    from ffbbp.u07_operator_laws import OperatorFactor

    # A Poisson(1) variable conditioned on {0, 1, 2} has masses (2, 2, 1)/5.
    count = CountFactor("C", 0, 0, "C0", law="CELL_POISSON", dispersion=None,
                        selected_upper=2, report_zero=0.25, report_positive=0.75)
    for n, value in enumerate((0.1, 0.3, 0.15)):
        observed = replace(count, lower=n, upper=n)
        close(math.exp(observed.log_likelihood((0,))), value, "selected count")
    missing = replace(count, status="SCHEDULED_MISSING", lower=None, upper=None)
    close(math.exp(missing.log_likelihood((0,))), 0.45, "informative missing count")

    # A standard Cauchy reading conditioned on [-1, 1] has density 2/pi at 0.
    op = OperatorFactor("O", 0, (1,), ((0,),), df=1, selected_lower=-1,
                        selected_upper=1, reporting_probability=0.75)
    close(math.exp(op.log_likelihood((0,))), 1.5 / math.pi, "selected density")
    left = replace(op, reading=None, event="INTERVAL", lower=-1, upper=0)
    close(math.exp(left.log_likelihood((0,))), 0.375, "selected interval")
    return {"selected_count_missing": "9/20", "selected_operator_left_report": "3/8"}


def gaussian():
    """Exercise the cluster void and one-point GP solve against scalar formulas."""
    import numpy as np
    from ffbbp import advance_dynamic as dyn
    from ffbbp.common import digest
    from ffbbp.gaussian_model import gaussian_example
    from ffbbp.gaussian_multireturn_pmbm import GaussianClusterPMBM
    from ffbbp.gaussian_multireturn_reference import PoissonReturnProfile
    from ffbbp.gaussian_multisensor_reference import GaussianPhysicalEpoch, GaussianSensorOpportunity

    model = gaussian_example()
    op = GaussianSensorOpportunity(epoch=0, sensor_id="A", event_id="e",
                                   source_sha256=digest(["synthetic", 0]), event_time=0.5,
                                   marks=())
    epoch = GaussianPhysicalEpoch(0, 0., 1., (op,))
    solver = GaussianClusterPMBM(model, PoissonReturnProfile({"e": 0.8}))
    field = np.zeros((1, 1))
    result = solver.run_epochs((epoch,), field)
    intensity = math.fsum(model.parameters(0, field[0])["beta"])
    missed = math.exp(-0.8)
    close(result["log_evidence"], -model.clutter_rate - intensity * (1 - missed), "PPP void")
    close(solver.summary()["live_ppp_intensity"], intensity * missed, "PPP thinning")

    kernel = dyn.Kernel(variance=2., seconds=1., metres=1.)
    train = (((0., 0., 0.), 3., 1.),)
    mean, cov = dyn._conditional(train, ((1., 0., 0.),), kernel)
    cross = 2 * math.exp(-0.5)
    close(mean[0], cross, "GP mean")
    close(cov[0, 0], 2 - cross * cross / 3, "GP variance")
    return {"empty_scan_log_evidence": round(result["log_evidence"], 12),
            "GP_one_point_variance": round(float(cov[0, 0]), 12)}


WITNESSES = {
    "demo": (demo, ["M3", "M4", "I1"]),
    "observations": (observation_laws, ["M2", "M4"]),
    "gaussian": (gaussian, ["I4", "I5"]),
    "identification": (identification, ["interpretation"]),
    "bounds": (variation, ["B1", "B2", "B3"]),
    "ordered_marks": (repeated_marks, ["B4"]),
}


def save(result, path):
    """Write a new external evidence directory. Never replace a previous run."""
    require(not path.resolve().is_relative_to(ROOT), "choose an external evidence directory")
    path.mkdir()
    checks = path / "DERIVATION_REVIEW_RECEIPTS"
    checks.mkdir()
    for name, (_, sections) in WITNESSES.items():
        record = {"review": "executable_example", "sections": sections,
                  "observed": result["checks"][name], "independent_acceptance": False}
        (checks / f"{name}.json").write_text(json.dumps(record, sort_keys=True, indent=2) + "\n")
    items = sorted(p for p in HERE.iterdir() if p.suffix in {".md", ".py", ".json"})
    result["specification_sha256"] = {p.name: sha256(p.read_bytes()).hexdigest() for p in items}
    result["loaded_sources_sha256"] = {
        key: sha256(Path(module.__file__).read_bytes()).hexdigest()
        for key, module in sys.modules.copy().items()
        if key.startswith("ffbbp.") and getattr(module, "__file__", "").endswith(".py")
    }
    destination = path / "ALGORITHM_IMPLEMENTATION_PARITY_REVIEW.json"
    destination.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="new directory outside the checkout")
    args = parser.parse_args()
    report = {"runtime": installed(), "crosswalk": crosswalk(),
              "checks": {name: fn() for name, (fn, _) in WITNESSES.items()},
              "scope": "Synthetic examples only. Independent derivation review remains open.",
              "independent_acceptance": False}
    if args.out:
        save(report, args.out)
    print(json.dumps(report, indent=2, sort_keys=True))
