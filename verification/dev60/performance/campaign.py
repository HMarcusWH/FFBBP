"""Reconcile DEV60 performance receipts and replay compact polynomial certificates."""
from __future__ import annotations

import argparse
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import measure
from measure import benchmark as b, require
import dev59_numerical as numeric
from ffbbp.dev60_performance import polynomial_moments

RECEIPT = HERE / "DEV60_PERFORMANCE.json"
ROUTES = ("direct", "cached")
SCOPE = dict(synthetic_only=True, hard_memory_reservation=False, independent_acceptance=False,
             guaranteed_latency=False, equal_polynomial_cell_cost=False, release_authorized=False)


def verify_moments(payload, report):
    """Check signs, masses and product integrals independently in the power basis."""
    require(report["input_sha256"] == b.digest(payload), "request drift")
    require(report["schema"] == "FFBBP_DEV60_BERNSTEIN_MOMENTS_V1", "unknown moment schema")
    require(report["source_sha256"] == numeric.digest(measure.RUNTIME), "source drift")
    require(report["inherited_sources"] == {
        "adaptive_history_sha256": numeric.digest(numeric.RUNTIME / "dev59_certified_inference.py"),
        "finite_bounds_sha256": numeric.digest(numeric.RUNTIME / "dev54_finite_bounds.py"),
    }, "inherited source drift")
    require(report["strategy"] == payload["strategy"] and report["target"] == payload["target"],
            "target drift")
    for field in ("external_model_validated", "continuous_to_atomic_tv_certified",
                  "default_runtime_route_changed", "scientific_qualification", "release_authorized"):
        require(report[field] is False, "scope promotion")
    budget = payload["budget"]
    p, q = payload["density"], payload["likelihood"]
    obs = [g["coefficients"] for g in payload["observables"]]
    joint = numeric.multiply(p, q)
    active = [(*map(F, payload["domain"]), 0)]
    trace = report["split_domains"]
    calls = 2 * len(trace) + 1
    require(calls <= budget["max_evaluations"] and len(trace)+1 <= budget["max_cells"],
            "subdivision budget overrun")

    def sign(c):
        return min(numeric.bernstein_reference(poly, *c[:2])[0] for poly in (p, q))

    for interval in trace:
        eligible = [c for c in active if c[2] < budget["max_depth"] and sign(c) < 0]
        require(bool(eligible), "unnecessary split")
        chosen = min(eligible, key=lambda c: (c[2] if payload["strategy"] == "uniform"
                                             else (c[1]-c[0]) * sign(c), c[0]))
        lo, hi, depth = chosen
        require(interval == [str(lo), str(hi)], "incorrect split")
        mid = (lo + hi) / 2
        i = active.index(chosen)
        active[i:i+1] = [(lo, mid, depth+1), (mid, hi, depth+1)]

    require(len(active) == len(report["cells"]), "cell omitted")
    for (lo, hi, depth), observed in zip(active, report["cells"]):
        expected = dict(domain=[lo, hi], depth=depth,
                        density_min=numeric.bernstein_reference(p, lo, hi)[0],
                        likelihood_min=numeric.bernstein_reference(q, lo, hi)[0],
                        prior_mass=numeric.integral(p, lo, hi),
                        joint_mass=numeric.integral(joint, lo, hi),
                        numerators=[numeric.integral(numeric.multiply(joint, g), lo, hi) for g in obs])
        require(b.canonical(observed) == b.canonical(numeric.exact_strings(expected)),
                "cell sign or exact integral differs")

    def terms(coeffs):
        return max([i+1 for i, v in enumerate(coeffs) if F(v)] + [1])

    m, n = terms(p), terms(q)
    products = calls * (m*n + (m+n-1)*sum(map(terms, obs)))
    bits = budget["initial_precision_bits"]
    tolerance, evidence, results = F(budget["tolerance"]), None, []
    if any(sign(c) < 0 for c in active):
        require(calls+2 > budget["max_evaluations"] or len(active) >= budget["max_cells"]
                or all(c[2] == budget["max_depth"] or sign(c) >= 0 for c in active),
                "premature sign refusal")
        status = "UNRESOLVED_NONNEGATIVITY"
    elif numeric.integral(joint, *map(F, payload["domain"])) <= 0:
        status = "UNRESOLVED_EVIDENCE"
    else:
        reference = numeric.exact_polynomial_reference(payload)
        evidence = str(reference["evidence"])
        while True:
            results = []
            grid = 2**bits
            for name, truth in reference["posterior"].items():
                lo, hi = F(math.floor(truth*grid), grid), F(math.ceil(truth*grid), grid)
                results.append(dict(name=name, exact=str(truth), posterior=[str(lo), str(hi)],
                                    tolerance_met=hi-lo <= tolerance))
            met = all(r["tolerance_met"] for r in results)
            if met or bits == budget["max_precision_bits"]:
                break
            bits = min(2*bits, budget["max_precision_bits"])
        status = "CERTIFIED_TOLERANCE_MET" if met else "CERTIFIED_BUDGET_EXHAUSTED"
    require(report["status"] == status and report["certificate_valid"] is bool(results)
            and report["tolerance_met"] is (status == "CERTIFIED_TOLERANCE_MET"),
            "incorrect certificate disposition")
    require(b.canonical(report["results"]) == b.canonical(results) and report["evidence"] == evidence,
            "posterior or evidence differs")
    expected = dict(physical_cell_evaluations=calls, product_terms=products,
                    precision_bits=bits, bisection_steps_used=0)
    require(b.canonical(report["accounting"]) == b.canonical(expected), "work accounting differs")


def polynomials():
    data = json.loads(measure.NUMERICAL.read_bytes())
    original = json.loads(measure.BENCHMARK.read_bytes())["sections"]["polynomial"]["trials"]
    p = b.protocol()
    inputs = [(r["case"], r["input"], r["report"]) for r in data["polynomial_cases"]]
    cases = {c["name"]: c for c in p["polynomial"]["cases"]}
    benchmarks = [(r["case"], b.polynomial_payload(cases[r["case"]], r["budget"], r["strategy"], p),
                   r["certificate"]) for r in original]
    result = {}
    for family, requests in (("numerical", inputs), ("matched_budget", benchmarks)):
        rows = []
        for name, payload, old in requests:
            report = polynomial_moments(payload)
            require(old["input_sha256"] == report["input_sha256"], "changed polynomial request")
            verify_moments(payload, report)
            rows.append(dict(case=name, original_status=old["status"], strategy=payload["strategy"],
                             tolerance=payload["budget"]["tolerance"],
                             evaluation_cap=payload["budget"]["max_evaluations"], report=report))
        result[family] = dict(rows=rows, original=dict(Counter(r["original_status"] for r in rows)),
                              successor=dict(Counter(r["report"]["status"] for r in rows)))
    return result


def summarize(rows):
    historical = measure.historical()
    trials = historical["trials"]
    require(len(trials) == len(rows) == 180, "incomplete trial denominator")
    cache_totals = Counter()
    for i, (t, pair) in enumerate(zip(trials, rows)):
        order = list(ROUTES if i//2 % 2 == 0 else ROUTES[::-1])
        require(pair["index"] == i and pair["order"] == order, "reordered trial")
        for route in ROUTES:
            r = pair[route]
            for k in ("request", "wall_seconds_limit", "rss_bytes_limit"):
                require(b.canonical(r[k]) == b.canonical(t[k]), "trial contract changed")
            require(r["status"] in {"OK", "TIME_LIMIT", "MEMORY_LIMIT", "SETUP_TIMEOUT",
                                    "ERROR", "INCOMPLETE", "REFUSED"}, "unknown outcome")
            if r["status"] != "OK":
                require(r["failure"]["status"] == r["status"] and
                        not {"result_sha256", "posterior_sha256", "errors", "cache", "work"} & set(r),
                        "nonpass was scored")
                continue
            require(r["failure"] is None and r["worker_exitcode"] == 0
                    and r["end_to_end_seconds"] >= r["solver_seconds"] > 0
                    and r["setup_seconds"] >= r["warmup_seconds"] > 0
                    and r["rss_samples"] > 0 and r["peak_observed_rss_bytes"] > 0,
                    "invalid timing, RSS or worker outcome")
            if t["axis"] == "wall_time":
                require(r["solver_seconds"] <= 1 == t["ceiling"], "deadline exceeded")
            if t["axis"] == "memory":
                require(r["peak_observed_rss_bytes"] <= t["ceiling"], "observed RSS exceeded")
            w = r["work"]
            expected = t["request"]["particles"] * (8 if t["algorithm"] == "graph" else 2)
            require(w["target_evaluations"] == expected ==
                    w["physical_target_evaluations"] + w["target_cache_hits"], "target ledger changed")
            require(w["seed"] == t["seed"] and w["particles"] == t["request"]["particles"],
                    "draw identity drift")
            for key in ("posterior_sha256", "result_sha256"):
                require(len(r[key]) == 64 and bytes.fromhex(r[key]).hex() == r[key], "bad result digest")
            if t["status"] == "OK":
                require(r["posterior_sha256"] == t["posterior_sha256"] and w == t["work"],
                        "historical posterior or work drift")
            require(set(r["errors"]) == {"cardinality", "co_group", "field", "gp_covariance",
                                         "gp_mean", "group_events", "log_evidence"} and
                    all(math.isfinite(x) and x >= 0 for x in r["errors"].values()), "bad errors")
            if route == "cached":
                require(set(r["cache"]) == {"population_kernel", "group_kernel", "influence_rows",
                                            "spatial_log_score", "response", "validate_world"},
                        "missing transition cache")
                for name, c in r["cache"].items():
                    require(all(type(v) is int and v >= 0 for v in c.values())
                            and c["maxsize"] == 2048 and c["currsize"] == min(c["misses"], 2048),
                            "bad cache accounting")
                    if name in {"group_kernel", "population_kernel", "influence_rows", "spatial_log_score"}:
                        require(c["hits"] + c["misses"] ==
                                (w["spatial_draws"] if name == "spatial_log_score" else expected),
                                "call count changed")
                    cache_totals["hits"] += c["hits"]
                    cache_totals["misses"] += c["misses"]
            else:
                require("cache" not in r, "reference contains successor telemetry")
        if all(pair[route]["status"] == "OK" for route in ROUTES):
            require(all(pair["cached"][key] == pair["direct"][key] for key in
                        ("result_sha256", "posterior_sha256", "work", "errors")), "route mismatch")

    complete = [p for p in rows if all(p[route]["status"] == "OK" for route in ROUTES)]
    axes = {}
    for axis in ("evaluations", "memory", "wall_time"):
        selected = [rows[i] for i, t in enumerate(trials) if t["axis"] == axis]
        axes[axis] = {}
        for route in ROUTES:
            times = [r[route]["solver_seconds"] for r in selected if r[route]["status"] == "OK"]
            axes[axis][route] = dict(outcomes=dict(Counter(r[route]["status"] for r in selected)),
                                    conditional_solver_seconds=b.stats(times))
    return dict(pairs=len(rows), both_completed_exactly_equal=len(complete),
                cached_faster_on_complete_pairs=sum(p["cached"]["solver_seconds"] <
                                                    p["direct"]["solver_seconds"] for p in complete),
                cache=dict(cache_totals), axes=axes, original_outcomes=historical["status_counts"],
                original_timeout_indices=[i for i, t in enumerate(trials) if t["status"] == "TIME_LIMIT"])


def assemble(raw, pilot):
    from ffbbp.advance_dynamic import demo_model
    from ffbbp_research_reference.advance_dynamic_oracle import batch_reference, differences
    from scripts.advance_dynamic_benchmark import fixtures
    header, *rows, footer = map(json.loads, raw.read_bytes().splitlines())
    require(header["sources"] == measure.bindings(), "source drift")
    original = measure.historical()
    reference = {case: batch_reference(demo_model(continuous=False), epochs)
                 for case, epochs in fixtures().items()}
    for pair, trial in zip(rows, original["trials"]):
        for route in ROUTES:
            r = pair[route]
            if r["status"] == "OK":
                result = r.pop("result")
                require(result["synthetic_only"] is True and result["release"] == "DENY_FULL_RELEASE",
                        "unscoped result")
                r.update(result_sha256=b.digest(result), posterior_sha256=result["posterior_sha256"],
                         work=result["work"], errors=differences(result, reference[trial["case"]]))
    fresh = json.loads(pilot.read_bytes())
    b.check(fresh)
    section = fresh["sections"]["dynamic"]
    pilot_protocol, spec = b.protocol(), b.protocol()["dynamic"]
    for label in spec["algorithms"]:
        times = [r["solver_seconds"] for r in section["pilot_trials"]
                 if r["request"]["algorithm"] == label]
        seeds = [r["request"]["seed"] for r in section["pilot_trials"]
                 if r["request"]["algorithm"] == label]
        require(seeds == pilot_protocol["pilot_seeds"], "pilot seeds drift")
        base = spec["pilot_evaluation_budget"] // (8 if label == "graph" else 2)
        selected = max(8, min(spec["maximum_particles"], math.floor(
            base * spec["wall_seconds"] / b.median(times))))
        require(selected == section["pilot_selected_time_particles"][label], "pilot count drift")
    for old, new in zip(original["trials"], section["trials"]):
        expected = dict(old["request"])
        if old["axis"] == "wall_time":
            expected["particles"] = section["pilot_selected_time_particles"][old["algorithm"]]
        require(expected == new["request"] and old["axis"] == new["axis"] and
                old["ceiling"] == new["ceiling"], "pilot execution request differs")
    receipt = dict(schema="FFBBP_DEV60_PERFORMANCE_V1", scope=dict(SCOPE),
                checker_sha256=numeric.digest(__file__), header=header, footer=footer,
                raw_sha256=numeric.digest(raw), trials=rows, summary=summarize(rows),
                frozen_protocol_reexecution=dict(raw_sha256=numeric.digest(pilot),
                    outcomes=section["status_counts"], particles=section["pilot_selected_time_particles"]),
                polynomials=polynomials())
    receipt["measurement_digest"] = measurement_digest(receipt)
    return receipt


def measurement_digest(receipt):
    keys = ("header", "footer", "raw_sha256", "trials", "frozen_protocol_reexecution")
    return sha256(b.canonical({key: receipt[key] for key in keys})).hexdigest()


def check(receipt):
    require(receipt["schema"] == "FFBBP_DEV60_PERFORMANCE_V1"
            and receipt["checker_sha256"] == numeric.digest(__file__), "checker drift")
    require(b.canonical(receipt["scope"]) == b.canonical(SCOPE)
            and receipt["header"]["isolated"] is False, "scope changed")
    require(receipt["header"]["sources"] == measure.bindings(), "runtime or campaign source changed")
    require(b.canonical(summarize(receipt["trials"])) == b.canonical(receipt["summary"]),
            "dynamic summary differs")
    require(b.canonical(polynomials()) == b.canonical(receipt["polynomials"]),
            "polynomial replay differs")
    require(sum(receipt["frozen_protocol_reexecution"]["outcomes"].values()) == 180,
            "pilot re-execution denominator changed")
    require(measurement_digest(receipt) == receipt["measurement_digest"], "measurement drift")
    return dict(summary=receipt["summary"], polynomials={k: v["successor"] for k, v in
                receipt["polynomials"].items()}, dynamic_measurements_reexecuted=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--receipt", type=Path, default=RECEIPT)
    parser.add_argument("--paired", type=Path)
    parser.add_argument("--pilot", type=Path)
    args = parser.parse_args()
    require(bool(args.paired) == bool(args.pilot), "supply both raw files")
    if args.check:
        receipt = json.loads(args.receipt.read_bytes())
        if args.paired:
            require(b.canonical(assemble(args.paired, args.pilot)) == b.canonical(receipt),
                    "raw receipts differ")
    else:
        require(args.paired is not None, "missing raw inputs")
        receipt = assemble(args.paired, args.pilot)
    print(json.dumps(check(receipt), sort_keys=True))
    if not args.check:
        with args.receipt.open("xb") as out:
            out.write(json.dumps(receipt, sort_keys=True, indent=2, allow_nan=False).encode() + b"\n")


if __name__ == "__main__":
    main()
