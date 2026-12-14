#!/usr/bin/env python3
"""Independent Fraction checks and reproducible DEV59 numerical campaign.

Verification functions do not import or call the producer. Polynomial ranges
are reconstructed by Horner affine composition and a triangular Bernstein
basis solve. Exact polynomial product integrals are a separate reference.
History operations are replayed from their stated finite laws, including a
vertex enumeration different from the producer's initial event enumeration.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
from math import comb
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "runtime/source/ffbbp"
EVIDENCE = ROOT / "verification/evidence/DEV59_NUMERICAL.json"


class NumericalCheckError(ValueError):
    """The supplied receipt does not support its declared result."""


def require(condition, message):
    if not condition:
        raise NumericalCheckError(message)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def frac(value):
    require(type(value) in (str, int, F), "non-rational certificate scalar")
    if type(value) is str:
        require(len(value) <= 2600 and "e" not in value.lower(),
                "certificate rational text exceeds its bounded syntax")
    try:
        result = F(value)
    except (ValueError, ZeroDivisionError, OverflowError) as exc:
        raise NumericalCheckError("invalid rational certificate scalar") from exc
    require(max(abs(result.numerator).bit_length(), result.denominator.bit_length()) <= 4096,
            "certificate scalar exceeds arithmetic limit")
    return result


def exact_strings(value):
    if type(value) is F:
        return str(value)
    if type(value) in (list, tuple):
        return [exact_strings(x) for x in value]
    if type(value) is dict:
        return {key: exact_strings(x) for key, x in value.items()}
    return value


def polynomial_value(coefficients, x):
    result = F(0)
    for coefficient in reversed(coefficients):
        result = result * x + frac(coefficient)
    return result


def integral(coefficients, a, b):
    antiderivative = [F(0)] + [frac(c) / (i+1) for i, c in enumerate(coefficients)]
    return polynomial_value(antiderivative, b) - polynomial_value(antiderivative, a)


def multiply(first, second):
    result = [F(0)] * (len(first) + len(second) - 1)
    for i, a in enumerate(first):
        for j, b in enumerate(second):
            result[i+j] += frac(a) * frac(b)
    return result


def bernstein_reference(coefficients, a, b):
    # Affine substitution with polynomial Horner operations, then solve the
    # Bernstein basis's lower-triangular power-coefficient matrix.
    coeff = list(map(frac, coefficients))
    while len(coeff) > 1 and coeff[-1] == 0:
        coeff.pop()
    powers = [F(0)]
    for c in reversed(coeff):
        powers = multiply(powers, [a, b-a])
        powers[0] += c
    while len(powers) > len(coeff):
        require(powers[-1] == 0, "affine composition unexpectedly grew degree")
        powers.pop()
    n, bernstein = len(coeff)-1, []
    for k in range(n+1):
        known = sum(bernstein[i] * comb(n, i) * comb(n-i, k-i) * (-1)**(k-i)
                    for i in range(k))
        bernstein.append((powers[k]-known) / comb(n, k))
    return min(bernstein), max(bernstein)


def exact_polynomial_reference(payload):
    a, b = map(frac, payload["domain"])
    prior = integral(payload["density"], a, b)
    joint = multiply(payload["density"], payload["likelihood"])
    evidence = integral(joint, a, b)
    require(prior > 0 and evidence > 0, "exact reference lacks positive normalizer")
    return {"evidence": evidence / prior,
            "posterior": {g["name"]: integral(multiply(joint, g["coefficients"]), a, b) / evidence
                          for g in payload["observables"]}}


def _bindings(payload, report):
    require(report["input_sha256"] == sha256(canonical(payload)).hexdigest(), "input digest differs")
    require(report["target"] == payload["target"], "target identifiers differ")
    require(report["implementation_sha256"] == {
        "adaptive_history_sha256": digest(RUNTIME / "dev59_certified_inference.py"),
        "finite_bounds_sha256": digest(RUNTIME / "dev54_finite_bounds.py"),
    }, "implementation digest differs")
    for field in ("external_model_validated", "continuous_to_atomic_tv_certified",
                  "default_runtime_route_changed", "scientific_qualification", "release_authorized"):
        require(report[field] is False, "unsupported authority claim: " + field)


def _sign_certificate(cells, ranges, observable, interval):
    lower, upper = map(frac, interval)
    require(lower <= upper, "reversed posterior interval")
    minima = [frac(c["observables"][observable][0]) for c in cells]
    maxima = [frac(c["observables"][observable][1]) for c in cells]
    require(min(minima) <= lower <= upper <= max(maxima), "interval outside observable range")
    low = sum(frac(c["mass"]) * min(f[0]*(g-lower), f[1]*(g-lower))
              for c, f, g in zip(cells, ranges, minima))
    high = sum(frac(c["mass"]) * max(f[0]*(g-upper), f[1]*(g-upper))
               for c, f, g in zip(cells, ranges, maxima))
    require(low >= 0 and high <= 0, "posterior endpoint sign certificate failed")
    return lower, upper


def verify_adaptive(payload, report):
    """Check every final cell, outward endpoint, reference and accounting fact."""
    _bindings(payload, report)
    require(report["schema"] == "FFBBP_DEV59_ADAPTIVE_POLYNOMIAL_REPORT_V1", "wrong adaptive report schema")
    require(report["scope"] == "EXACT_RATIONAL_UNIVARIATE_POLYNOMIAL_MODEL_ON_COMPACT_DOMAIN", "wrong adaptive scope")
    require(report["strategy"] == payload["strategy"], "strategy differs")
    require(report["within_cell_independence_assumed"] is False, "false independence assumption")
    require(report["bisection_error_already_included_in_intervals"] is True, "missing bisection inclusion")
    require(report["cache_scope"] == "ONE_IMMUTABLE_INPUT_INVOCATION", "unsupported cache scope")
    require(report["evaluation_unit"] == "COMPLETE_CELL_DENSITY_LIKELIHOOD_AND_ALL_OBSERVABLE_ENCLOSURES", "wrong accounting unit")
    a, b = map(frac, payload["domain"])
    normalizer = integral(payload["density"], a, b)
    require(normalizer > 0 and frac(report["prior_normalizer"]) == normalizer, "prior integral differs")
    cells = report["cells"]
    require(1 <= len(cells) <= payload["budget"]["max_cells"], "wrong number of cells")
    previous, mass = a, F(0)
    for cell in cells:
        lo, hi = map(frac, cell["domain"])
        depth = cell["depth"]
        require(type(depth) is int and 0 <= depth <= payload["budget"]["max_depth"], "bad cell depth")
        require(previous == lo < hi <= b, "cells do not form the complete disjoint ordered partition")
        require(hi-lo == (b-a) / 2**depth and ((lo-a)/(hi-lo)).denominator == 1, "cell is not a recorded dyadic descendant")
        previous = hi
        cell_mass = integral(payload["density"], lo, hi) / normalizer
        require(frac(cell["mass"]) == cell_mass, "cell mass integral differs")
        mass += cell_mass
        require(tuple(map(frac, cell["density"])) == bernstein_reference(payload["density"], lo, hi), "density enclosure differs")
        require(tuple(map(frac, cell["likelihood"])) == bernstein_reference(payload["likelihood"], lo, hi), "likelihood enclosure differs")
        require(len(cell["observables"]) == len(payload["observables"]), "observable count differs")
        for g, interval in zip(payload["observables"], cell["observables"]):
            require(tuple(map(frac, interval)) == bernstein_reference(g["coefficients"], lo, hi), "observable enclosure differs")
    require(previous == b and mass == 1, "partition is incomplete or unnormalized")
    counters = report["accounting"]
    trace = report["trace"]
    require(all(type(value) is int and value >= 0 for value in counters.values()), "invalid accounting scalar")
    require(len(trace) == len(cells), "one trace record per successive refinement required")
    require(counters["refinements"] == len(cells)-1, "refinement count differs")
    require(counters["physical_cell_evaluations"] == 2*len(cells)-1, "physical evaluation count differs")
    require(counters["physical_cell_evaluations"] <= payload["budget"]["max_evaluations"], "evaluation budget exceeded")
    require(counters["polynomial_range_evaluations"] == counters["physical_cell_evaluations"]*(2+len(payload["observables"])), "polynomial count differs")
    require(counters["logical_cell_requests"] == len(cells)*(len(cells)+1)//2, "logical request count differs")
    require(counters["cache_hits"] == counters["logical_cell_requests"]-counters["physical_cell_evaluations"], "cache hits differ")
    precision = payload["budget"]["initial_precision_bits"]
    precision_increases, bound_recomputations = 0, 0
    for i, record in enumerate(trace, 1):
        require(record["cells"] == i and record["physical_evaluations"] == 2*i-1, "trace accounting differs")
        require(payload["budget"]["initial_precision_bits"] <= record["precision_bits"] <= payload["budget"]["max_precision_bits"], "trace precision outside contract")
        if i > 1:
            require(record["precision_bits"] >= trace[i-2]["precision_bits"], "precision decreased")
        local_increases = 0
        while precision < record["precision_bits"]:
            precision = min(payload["budget"]["max_precision_bits"], precision*2)
            local_increases += 1
        require(precision == record["precision_bits"], "precision did not follow the declared doubling rule")
        precision_increases += local_increases
        if record["status"] != "UNRESOLVED_NONNEGATIVITY":
            bound_recomputations += len(payload["observables"])
            if record["status"] != "UNRESOLVED_EVIDENCE":
                bound_recomputations += (1+local_increases)*len(payload["observables"])
    require(counters["precision_increases"] == precision_increases, "precision increase count differs")
    require(counters["bound_recomputations"] == bound_recomputations, "bound recomputation count differs")
    require(trace[-1]["status"] == report["status"], "final trace status differs")
    bad_nonnegative = any(frac(c["density"][0]) < 0 or frac(c["likelihood"][0]) < 0 for c in cells)
    raw_ranges = [tuple(map(frac, c["likelihood"])) for c in cells]
    raw_evidence = tuple(sum(frac(c["mass"])*f[j] for c, f in zip(cells, raw_ranges)) for j in (0, 1))
    certified = report["status"].startswith("CERTIFIED_")
    require(report["certificate_valid"] is certified, "certificate-valid flag differs")
    require(report["tolerance_met"] is (report["status"] == "CERTIFIED_TOLERANCE_MET"), "tolerance flag differs")
    reference = None
    if certified:
        require(not bad_nonnegative and raw_evidence[0] > 0, "missing nonnegative model/evidence premise")
        require(all(frac(c["mass"]) >= 0 for c in cells), "negative prior mass")
        rounding = report["rounding"]
        scale = max(f[1] for f in raw_ranges)
        bits = rounding["precision_bits"]
        require(frac(rounding["common_likelihood_scale"]) == scale > 0, "common scale differs")
        require(rounding["rounding"] == "LOWER_DOWN_UPPER_UP", "rounding direction differs")
        require(bits == trace[-1]["precision_bits"], "precision binding differs")
        denominator = 2**bits
        rounded = [tuple(map(frac, pair)) for pair in rounding["rounded_scaled_likelihoods"]]
        require(len(rounded) == len(cells), "rounded cell count differs")
        for (lo, hi), (rlo, rhi) in zip(raw_ranges, rounded):
            lo, hi = lo/scale, hi/scale
            require(rlo <= lo <= hi <= rhi and 0 <= rlo <= rhi <= 1, "inward or invalid rounded range")
            require((rlo*denominator).denominator == (rhi*denominator).denominator == 1, "off-grid endpoint")
            require(0 <= lo-rlo < F(1, denominator) and 0 <= rhi-hi < F(1, denominator), "endpoint is not directed nearest grid value")
        rounded_evidence = tuple(sum(frac(c["mass"])*f[j] for c, f in zip(cells, rounded))*scale for j in (0, 1))
        require(rounded_evidence[0] > 0, "rounded floor is not positive")
        reference = exact_polynomial_reference(payload)
        require(len(report["results"]) == len(payload["observables"]), "missing observable result")
        tolerances = []
        for i, (g, result) in enumerate(zip(payload["observables"], report["results"])):
            require(result["name"] == g["name"], "observable identity differs")
            lo, hi = _sign_certificate(cells, rounded, i, result["posterior"])
            rlo, rhi = _sign_certificate(cells, raw_ranges, i, result["unrounded_posterior"])
            require(tuple(map(frac, result["evidence"])) == rounded_evidence, "rounded evidence differs")
            require(tuple(map(frac, result["unrounded_evidence"])) == raw_evidence, "raw evidence differs")
            require(rounded_evidence[0] <= reference["evidence"] <= rounded_evidence[1], "exact evidence excluded")
            require(lo <= reference["posterior"][g["name"]] <= hi, "exact posterior excluded")
            require(frac(result["enclosure_width_before_rounding"]) == rhi-rlo, "raw width differs")
            require(frac(result["directed_rounding_width_increase"]) == hi-lo-(rhi-rlo) >= 0, "rounding contribution differs")
            expected_allowance = (max(frac(c["observables"][i][1]) for c in cells)-
                                  min(frac(c["observables"][i][0]) for c in cells)) / 2**payload["budget"]["bisection_steps"]
            require(frac(result["bisection_endpoint_allowance"]) == expected_allowance, "bisection allowance differs")
            met = hi-lo <= frac(payload["budget"]["tolerance"])
            require(result["tolerance_met"] is met, "observable tolerance claim differs")
            tolerances.append(met)
        require(all(tolerances) is report["tolerance_met"], "combined tolerance differs")
        require(frac(trace[-1]["maximum_width"]) == max(frac(r["posterior"][1])-frac(r["posterior"][0]) for r in report["results"]), "trace width differs")
    else:
        require(report["results"] == [] and report["rounding"] is None, "unresolved report has apparent certificate")
        if report["status"] == "UNRESOLVED_NONNEGATIVITY":
            require(bad_nonnegative, "nonnegativity is actually resolved")
        elif report["status"] == "UNRESOLVED_EVIDENCE":
            require(not bad_nonnegative and raw_evidence[0] <= 0, "wrong unresolved evidence status")
        elif report["status"] == "UNRESOLVED_ROUNDING":
            require(not bad_nonnegative and raw_evidence[0] > 0, "wrong unresolved rounding status")
            scale = max(f[1] for f in raw_ranges)
            bits = payload["budget"]["max_precision_bits"]
            floor = sum(frac(c["mass"])*F((f[0]/scale*2**bits).__floor__(), 2**bits) for c, f in zip(cells, raw_ranges))
            require(floor == 0 and trace[-1]["precision_bits"] == bits, "rounded floor was not exhausted")
        else:
            raise NumericalCheckError("unsupported unresolved status")
    if not report["tolerance_met"]:
        eligible = [c for c in cells if c["depth"] < payload["budget"]["max_depth"] and
                    (not bad_nonnegative or frac(c["density"][0]) < 0 or frac(c["likelihood"][0]) < 0)]
        require(not eligible or len(cells) >= payload["budget"]["max_cells"] or
                counters["physical_cell_evaluations"]+2 > payload["budget"]["max_evaluations"],
                "search stopped without exhausting a declared resource")
    return {"cells_checked": len(cells), "certified": certified,
            "exact_reference": exact_strings(reference), "independent_producer_execution": False}


def normalize(values):
    values = tuple(map(frac, values))
    require(all(v >= 0 for v in values) and sum(values) > 0, "invalid normalization")
    return tuple(v/sum(values) for v in values)


def tv(first, second):
    return sum(abs(a-b) for a, b in zip(first, second)) / 2


def rounded(result, bits):
    exact = result["tv_upper"]
    ceiling = F(-((-exact*2**bits).__floor__()), 2**bits)
    result.update(exact_tv_upper=exact, tv_upper=min(F(1), ceiling),
                  tv_rounding_increase=min(F(1), ceiling)-exact, tv_precision_bits=bits)
    return result


def _match(expected, observed, label):
    for key, value in expected.items():
        require(key in observed and exact_strings(value) == observed[key], label + " differs: " + key)


def verify_history(payload, report):
    """Replay declared finite operations; no producer functions are called."""
    _bindings(payload, report)
    require(report["schema"] == "FFBBP_DEV59_FINITE_HISTORY_REPORT_V1", "wrong history report schema")
    require(report["status"] == "CERTIFIED_FINITE_HISTORY", "wrong history status")
    require(report["scope"] == "CONDITIONAL_CURRENT_MARGINALS_OF_SUPPLIED_FINITE_MODEL", "wrong history scope")
    require(report["rounding"] == "TV_UPWARD_DYADIC_APPROXIMATE_LAWS_EXACT", "wrong history rounding contract")
    for field in ("upstream_enclosure_provenance_verified", "cell_kernel_semantics_verified", "joint_path_law_certified"):
        require(report[field] is False, "unsupported history claim: " + field)
    states, bits = payload["states"], payload["precision_bits"]
    require(report["precision_bits"] == bits, "history precision differs")
    lower, upper = (tuple(map(frac, payload["initial"][key])) for key in ("target_lower", "target_upper"))
    law = normalize(payload["initial"]["approximate_weights"])
    require(len(lower) == len(upper) == len(law) == len(states), "initial dimensions disagree")
    require(sum(lower) > 0 and all(0 <= a <= b for a, b in zip(lower, upper)), "invalid initial rectangle")
    low_total, high_total = sum(lower), sum(upper)
    component_lower = tuple(lower[i]/(lower[i]+high_total-upper[i]) for i in range(len(lower)))
    component_upper = tuple(upper[i]/(upper[i]+low_total-lower[i]) for i in range(len(lower)))
    if lower == upper:
        maximum = tv(normalize(lower), law)
        method = "EXACT_POINT_LAW"
    elif len(lower) <= 12:
        maximum = max(tv(normalize(vertex), law) for vertex in product(*zip(lower, upper)))
        method = "EXACT_EVENT_ENUMERATION"
    else:
        maximum = min(F(1), sum(max(abs(q-a), abs(q-b)) for q, a, b in zip(law, component_lower, component_upper))/2)
        method = "COMPONENT_BOX_UPPER_BOUND"
    initial = rounded({"approximate_law": law, "tv_upper": maximum, "tv_method": method,
                       "evidence_lower": low_total, "evidence_upper": high_total,
                       "lower": component_lower, "upper": component_upper}, bits)
    _match(initial, report["initial"], "initial certificate")
    if "witness_weights" in report["initial"]:
        witness = tuple(map(frac, report["initial"]["witness_weights"]))
        require(len(witness) == len(lower) and all(a <= w <= b for w, a, b in zip(witness, lower, upper)), "invalid initial witness")
        require(tv(normalize(witness), law) == maximum, "initial witness does not attain bound")
    bound, transition_entries, operation_count = initial["tv_upper"], 0, 0
    require(len(report["epochs"]) == len(payload["epochs"]), "epoch count differs")
    for epoch, recorded in zip(payload["epochs"], report["epochs"]):
        require(recorded["name"] == epoch["name"], "epoch name differs")
        index, operations = 0, recorded["operations"]
        transition = epoch["transition"]
        if transition is not None:
            following = transition["states"]
            target, approximate = ([tuple(map(frac, row)) for row in transition[key]]
                                    for key in ("target_kernel", "approximate_kernel"))
            require(len(target) == len(approximate) == len(law), "transition source dimensions disagree")
            require(all(len(row) == len(following) and sum(row) == 1 and min(row) >= 0 for row in target+approximate), "invalid transition kernel")
            alpha = max(tv(a, b) for a in target for b in target)
            row_errors = [tv(a, b) for a, b in zip(target, approximate)]
            perturbation = sum(q*error for q, error in zip(law, row_errors))
            law = tuple(sum(law[i]*approximate[i][j] for i in range(len(law))) for j in range(len(following)))
            expected = rounded({"kind": "transition", "source_states": states, "destination_states": following,
                                "approximate_law": law, "tv_upper": min(F(1), alpha*bound+perturbation),
                                "target_contraction": alpha, "weighted_kernel_error": perturbation,
                                "uniform_kernel_error": max(row_errors)}, bits)
            _match(expected, operations[index], "transition")
            index += 1
            bound = expected["tv_upper"]
            transition_entries += len(states)*len(following)
            states = following
        observation = epoch["observation"]
        if observation["kind"] == "missing":
            expected = {"kind": "missing", "approximate_law": law, "tv_upper": bound}
        else:
            lower, upper, likelihood = (tuple(map(frac, observation[key]))
                                        for key in ("target_lower", "target_upper", "approximate"))
            require(len(lower) == len(upper) == len(likelihood) == len(law), "likelihood dimensions disagree")
            require(all(0 <= a <= b for a, b in zip(lower, upper)) and min(likelihood) >= 0, "invalid likelihoods")
            weights = tuple(q*g for q, g in zip(law, likelihood))
            evidence = sum(weights)
            floor = max(min(lower), sum(q*f for q, f in zip(law, lower))-(max(lower)-min(lower))*bound)
            ceiling = min(max(upper), sum(q*f for q, f in zip(law, upper))+(max(upper)-min(upper))*bound)
            require(floor > 0 and evidence > 0, "positive likelihood evidence missing")
            gain = sum(q*max(F(0), b-g) for q, b, g in zip(law, upper, likelihood))
            loss = sum(q*max(F(0), g-a) for q, a, g in zip(law, lower, likelihood))
            numerator = max(upper)*bound+max(gain, loss)
            law = normalize(weights)
            expected = rounded({"kind": "likelihood", "approximate_law": law,
                                "tv_upper": min(F(1), numerator/max(floor, evidence)),
                                "target_evidence_lower": floor, "target_evidence_upper": ceiling,
                                "approximate_evidence": evidence, "likelihood_gain_upper": gain,
                                "likelihood_loss_upper": loss, "normalization_numerator_upper": numerator}, bits)
            bound = expected["tv_upper"]
        _match(expected, operations[index], "observation")
        index += 1
        if epoch["prune"] is not None:
            keep = epoch["prune"]
            require(len(keep) == len(law) and all(type(x) is bool for x in keep), "invalid pruning mask")
            retained = tuple(q if flag else F(0) for q, flag in zip(law, keep))
            lost = 1-sum(retained)
            law = normalize(retained)
            expected = rounded({"kind": "prune", "target_unchanged": True,
                                "approximate_law": law, "tv_upper": min(F(1), bound+lost),
                                "discarded_mass": lost}, bits)
            bound = expected["tv_upper"]
            _match(expected, operations[index], "pruning")
            index += 1
        require(index == len(operations), "unexpected/missing operation")
        operation_count += index
        _match({"states": states, "approximate_law": law, "tv_upper": bound}, recorded, "epoch marginal")
        require(len(recorded["events"]) == len(epoch["events"]), "event count differs")
        for event, result in zip(epoch["events"], recorded["events"]):
            labels = [state["label"] for state in states]
            members = event["members"]
            require(type(members) is list and all(type(x) is str and x in labels for x in members)
                    and len(set(members)) == len(members),
                    "event members must be distinct current state labels")
            q = sum((p for label, p in zip(labels, law) if label in members), F(0))
            interval = (max(F(0), q-bound), min(F(1), q+bound))
            if not members:
                interval = (F(0), F(0))
            elif len(members) == len(labels):
                interval = (F(1), F(1))
            _match({"name": event["name"], "members": event["members"], "approximate_probability": q,
                    "target_probability_interval": interval}, result, "event projection")
    _match({"final_states": states, "final_approximate_law": law, "final_tv_upper": bound}, report, "final marginal")
    epochs = payload["epochs"]
    expected_accounting = {"epochs": len(epochs), "transitions": sum(e["transition"] is not None for e in epochs),
                           "transition_entries": transition_entries,
                           "likelihood_updates": sum(e["observation"]["kind"] == "likelihood" for e in epochs),
                           "missing_observations": sum(e["observation"]["kind"] == "missing" for e in epochs),
                           "pruning_operations": sum(e["prune"] is not None for e in epochs)}
    require(report["accounting"] == expected_accounting, "history accounting differs")
    return {"epochs_checked": len(epochs), "operations_checked": operation_count,
            "finite_model_only": True, "independent_producer_execution": False}


def polynomial_fixture(name="affine"):
    fixtures = {
        "affine": ([1], [1, 2], [0, 1]),
        "signed": ([1, 2], [1, 0, 9], [-2, 3]),
        "correlated": ([1], [0, 1], [0, 1]),
        "interior_zero": ([1], ["1/4", -1, 1], [0, 1]),
        "concentrated": ([1], [1, 0, 0, 0, 0, 0, 64], [0, 1]),
        "small_evidence": ([1], ["1/1267650600228229401496703205376"], [0, 1]),
    }
    density, likelihood, observable = fixtures[name]
    return {"schema": "FFBBP_DEV59_ADAPTIVE_POLYNOMIAL_V1",
            "target": {"model": "dev59-polynomial-"+name, "observation": "synthetic-exact"},
            "domain": [0, 1], "density": density, "likelihood": likelihood,
            "observables": [{"name": "observable", "coefficients": observable}],
            "budget": {"max_cells": 32, "max_evaluations": 63, "max_depth": 12,
                       "initial_precision_bits": 8, "max_precision_bits": 64,
                       "bisection_steps": 32, "tolerance": "1/20"}, "strategy": "uncertainty"}


def history_fixture():
    states2 = [{"label": "empty", "cardinality": 0}, {"label": "one", "cardinality": 1}]
    states3 = states2 + [{"label": "two", "cardinality": 2}]
    return {"schema": "FFBBP_DEV59_FINITE_HISTORY_V1",
            "target": {"model": "dev59-finite-birth-death", "history": "synthetic-three-epochs"},
            "states": states2, "precision_bits": 32,
            "initial": {"target_lower": [1, 2], "target_upper": [2, 3], "approximate_weights": [1, 2]},
            "epochs": [
                {"name": "birth-update-prune",
                 "transition": {"states": states3,
                                "target_kernel": [["3/4", "1/8", "1/8"], ["1/8", "5/8", "1/4"]],
                                "approximate_kernel": [["7/10", "3/20", "3/20"], ["3/20", "3/5", "1/4"]]},
                 "observation": {"kind": "likelihood", "target_lower": [1, 2, 3], "target_upper": ["3/2", "5/2", "7/2"],
                                 "approximate": ["5/4", "9/4", "13/4"]},
                 "prune": [True, True, False],
                 "events": [{"name": "present", "members": ["one", "two"]}, {"name": "two", "members": ["two"]}]},
                {"name": "death-missing-observation",
                 "transition": {"states": states2,
                                "target_kernel": [[1, 0], ["1/3", "2/3"], ["1/2", "1/2"]],
                                "approximate_kernel": [["7/8", "1/8"], ["1/4", "3/4"], ["1/2", "1/2"]]},
                 "observation": {"kind": "missing"}, "prune": None,
                 "events": [{"name": "present", "members": ["one"]}, {"name": "all", "members": ["empty", "one"]},
                            {"name": "none", "members": []}]},
                {"name": "mixing-low-evidence-update",
                 "transition": {"states": states2,
                                "target_kernel": [["1/2", "1/2"], ["2/5", "3/5"]],
                                "approximate_kernel": [["1/2", "1/2"], ["2/5", "3/5"]]},
                 "observation": {"kind": "likelihood", "target_lower": ["1/1208925819614629174706176", "1/604462909807314587353088"],
                                 "target_upper": ["1/604462909807314587353088", "3/1208925819614629174706176"],
                                 "approximate": ["3/2417851639229258349412352", "5/2417851639229258349412352"]},
                 "prune": None, "events": [{"name": "present", "members": ["one"]}]},
            ]}


def exact_history_witnesses(payload, report):
    """Enumerate target prior/likelihood vertices and check every intermediate law."""
    prior_lo, prior_hi = (list(map(frac, payload["initial"][key])) for key in ("target_lower", "target_upper"))
    choices = []
    for epoch in payload["epochs"]:
        obs = epoch["observation"]
        choices.append([None] if obs["kind"] == "missing" else
                       list(product(*zip(map(frac, obs["target_lower"]), map(frac, obs["target_upper"])))))
    witnesses, marginals, projections = 0, 0, 0
    for prior in product(*zip(prior_lo, prior_hi)):
        for likelihoods in product(*choices):
            law = normalize(prior)
            require(tv(law, tuple(map(frac, report["initial"]["approximate_law"]))) <= frac(report["initial"]["tv_upper"]), "initial target witness excluded")
            for epoch, record, likelihood in zip(payload["epochs"], report["epochs"], likelihoods):
                for operation in record["operations"]:
                    if operation["kind"] == "transition":
                        kernel = [tuple(map(frac, row)) for row in epoch["transition"]["target_kernel"]]
                        law = tuple(sum(law[i]*kernel[i][j] for i in range(len(law))) for j in range(len(kernel[0])))
                    elif operation["kind"] == "likelihood":
                        law = normalize(q*f for q, f in zip(law, likelihood))
                    approximate = tuple(map(frac, operation["approximate_law"]))
                    require(tv(law, approximate) <= frac(operation["tv_upper"]), "intermediate target witness excluded")
                    marginals += 1
                labels = [state["label"] for state in record["states"]]
                for event in record["events"]:
                    actual = sum(p for p, label in zip(law, labels) if label in event["members"])
                    lo, hi = map(frac, event["target_probability_interval"])
                    require(lo <= actual <= hi, "target event witness excluded")
                    projections += 1
            witnesses += 1
    return {"target_histories": witnesses, "intermediate_marginals": marginals, "event_projections": projections}


def reset_chain_fixture():
    """A genuine continuous chain whose complete cell transitions are analytic.

    Given the current source cell i, the next state is drawn from the declared
    polynomial density r_i(y), independently of position within that cell.
    Thus K_ij is exactly the integral of r_i over destination cell j. The
    likelihood remains a function of y; its conditional cell mean is allowed
    to depend on the previous filtering law and is enclosed pointwise.
    """
    model = {"domain": [0, 1], "prior_density": [1, 2], "initial_likelihood": [1, 1],
             "initial_partition": [0, "1/2", 1],
             "epochs": [
                 {"name": "polynomial-birth", "partition": [0, "1/4", "3/4", 1],
                  "reset_densities": [[1], [0, 2]], "likelihood": [2, 0, 1], "prune": [True, True, False]},
                 {"name": "polynomial-death-missing", "partition": [0, "1/2", 1],
                  "reset_densities": [[1], ["1/2", 1], [2, -2]], "likelihood": None, "prune": None},
                 {"name": "polynomial-rebirth", "partition": [0, "1/3", "2/3", 1],
                  "reset_densities": [[1], ["1/2", 1]], "likelihood": [2, -1, 1], "prune": None},
             ]}

    def states_for(partition):
        return [{"label": f"cell-{i}", "cardinality": i} for i in range(len(partition)-1)]

    partition = list(map(frac, model["initial_partition"]))
    norm = integral(model["prior_density"], F(0), F(1))
    mass = [integral(model["prior_density"], a, b)/norm for a, b in zip(partition, partition[1:])]
    bounds = [bernstein_reference(model["initial_likelihood"], a, b) for a, b in zip(partition, partition[1:])]
    initial = {"target_lower": [p*lo for p, (lo, _) in zip(mass, bounds)],
               "target_upper": [p*hi for p, (_, hi) in zip(mass, bounds)],
               "approximate_weights": [p*polynomial_value(model["initial_likelihood"], (a+b)/2)
                                       for p, a, b in zip(mass, partition, partition[1:])]}
    payload = {"schema": "FFBBP_DEV59_FINITE_HISTORY_V1",
               "target": {"model": "dev59-compact-polynomial-cell-reset", "history": "three-epoch-cell-marginals"},
               "states": states_for(partition), "precision_bits": 48, "initial": initial, "epochs": []}
    for epoch in model["epochs"]:
        partition = list(map(frac, epoch["partition"]))
        kernel = [[integral(row, a, b) for a, b in zip(partition, partition[1:])] for row in epoch["reset_densities"]]
        approximate = [[(19*x + F(1, len(row)))/20 for x in row] for row in kernel]
        states = states_for(partition)
        if epoch["likelihood"] is None:
            observation = {"kind": "missing"}
        else:
            intervals = [bernstein_reference(epoch["likelihood"], a, b) for a, b in zip(partition, partition[1:])]
            observation = {"kind": "likelihood", "target_lower": [lo for lo, _ in intervals],
                           "target_upper": [hi for _, hi in intervals],
                           "approximate": [polynomial_value(epoch["likelihood"], (a+b)/2)
                                           for a, b in zip(partition, partition[1:])]}
        payload["epochs"].append({"name": epoch["name"],
                                  "transition": {"states": states, "target_kernel": kernel, "approximate_kernel": approximate},
                                  "observation": observation, "prune": epoch["prune"],
                                  "events": [{"name": state["label"], "members": [state["label"]]} for state in states]})
    return exact_strings(payload), model


def exact_reset_chain_reference(model, payload, report):
    """Replay continuous polynomial densities, separately from cell recursion."""
    a, b = map(frac, model["domain"])
    require(a == 0 and b == 1, "reset reference supports the unit compact domain")
    require(bernstein_reference(model["prior_density"], a, b)[0] >= 0, "negative reset prior density")
    require(bernstein_reference(model["initial_likelihood"], a, b)[0] >= 0, "negative initial likelihood")

    def partition_check(values):
        values = list(map(frac, values))
        require(values[0] == a and values[-1] == b and all(x < y for x, y in zip(values, values[1:])), "incomplete reset partition")
        return values

    partition = partition_check(model["initial_partition"])
    density = multiply(model["prior_density"], model["initial_likelihood"])
    total = integral(density, a, b)
    require(total > 0, "initial reset evidence is not positive")
    density = [c/total for c in density]
    masses = tuple(integral(density, x, y) for x, y in zip(partition, partition[1:]))
    lo, hi = (tuple(map(frac, payload["initial"][key])) for key in ("target_lower", "target_upper"))
    prior_norm = integral(model["prior_density"], a, b)
    weights = tuple(integral(multiply(model["prior_density"], model["initial_likelihood"]), x, y)/prior_norm
                    for x, y in zip(partition, partition[1:]))
    require(all(l <= w <= u for l, w, u in zip(lo, weights, hi)), "continuous initial weights outside finite rectangle")
    require(tv(masses, tuple(map(frac, report["initial"]["approximate_law"]))) <= frac(report["initial"]["tv_upper"]), "initial continuous cell law excluded")
    epochs, transitions, likelihood_envelopes, marginal_checks = [], 0, 0, 0
    for source, request, recorded in zip(model["epochs"], payload["epochs"], report["epochs"]):
        destination = partition_check(source["partition"])
        rows = [list(map(frac, row)) for row in source["reset_densities"]]
        require(len(rows) == len(masses), "reset needs a density per source cell")
        for i, row in enumerate(rows):
            require(bernstein_reference(row, a, b)[0] >= 0 and integral(row, a, b) == 1,
                    "reset density is not a normalized nonnegative law")
            expected = tuple(integral(row, x, y) for x, y in zip(destination, destination[1:]))
            require(expected == tuple(map(frac, request["transition"]["target_kernel"][i])), "target kernel is not an integrated cell transition")
            transitions += len(expected)
        degree = max(map(len, rows))
        density = [sum(p * (row[i] if i < len(row) else F(0)) for p, row in zip(masses, rows))
                   for i in range(degree)]
        require(integral(density, a, b) == 1, "continuous reset density does not normalize")
        partition = destination
        masses = tuple(integral(density, x, y) for x, y in zip(partition, partition[1:]))
        evidence = F(1)
        for operation in recorded["operations"]:
            if operation["kind"] == "likelihood":
                target_likelihood = source["likelihood"]
                require(target_likelihood is not None, "unexpected reset likelihood")
                for i, (x, y) in enumerate(zip(partition, partition[1:])):
                    bounds = bernstein_reference(target_likelihood, x, y)
                    require(tuple(frac(request["observation"][key][i]) for key in ("target_lower", "target_upper")) == bounds,
                            "likelihood interval does not enclose the declared pointwise polynomial")
                    require(bounds[0] >= 0, "negative reset likelihood range")
                    likelihood_envelopes += 1
                density = multiply(density, target_likelihood)
                evidence = integral(density, a, b)
                require(evidence > 0, "reset observation evidence unavailable")
                density = [c/evidence for c in density]
                masses = tuple(integral(density, x, y) for x, y in zip(partition, partition[1:]))
                require(frac(operation["target_evidence_lower"]) <= evidence <= frac(operation["target_evidence_upper"]),
                        "continuous evidence excluded")
            elif operation["kind"] == "missing":
                require(source["likelihood"] is None, "missing observation changed its target")
            elif operation["kind"] == "prune":
                require(operation["target_unchanged"] is True, "pruning changed continuous target")
            require(tv(masses, tuple(map(frac, operation["approximate_law"]))) <= frac(operation["tv_upper"]),
                    "continuous cell marginal excluded")
            marginal_checks += 1
        for actual, event in zip(masses, recorded["events"]):
            lower, upper = map(frac, event["target_probability_interval"])
            require(lower <= actual <= upper, "continuous cell event excluded")
        epochs.append({"name": source["name"], "cell_marginal": masses, "evidence": evidence,
                       "actual_cell_tv": tv(masses, tuple(map(frac, recorded["approximate_law"]))),
                       "certified_cell_tv_upper": frac(recorded["tv_upper"])})
    return exact_strings({"epochs": epochs, "transition_entries_from_exact_density_integrals": transitions,
                          "pointwise_likelihood_envelopes": likelihood_envelopes,
                          "intermediate_continuous_cell_marginals": marginal_checks,
                          "exhaustive_compact_partitions_checked": True,
                          "tail_mass_outside_model_domain": "0",
                          "continuous_to_atomic_tv_claim": False,
                          "arbitrary_external_cell_kernel_validity_claim": False})


def campaign():
    sys.path.insert(0, str(ROOT / "runtime/source"))
    from ffbbp.dev59_certified_inference import adaptive_polynomial_inference, finite_history_inference
    polynomial, histories = [], []
    for name in ("affine", "signed", "correlated", "interior_zero", "concentrated", "small_evidence"):
        for strategy in ("uniform", "uncertainty"):
            payload = polynomial_fixture(name)
            payload["strategy"] = strategy
            report = adaptive_polynomial_inference(payload)
            check = verify_adaptive(payload, report)
            polynomial.append({"case": name, "strategy": strategy, "input": payload, "report": report, "check": check})
    payload = history_fixture()
    report = finite_history_inference(payload)
    check = verify_history(payload, report)
    witnesses = exact_history_witnesses(payload, report)
    histories.append({"input": payload, "report": report, "check": check, "witnesses": witnesses})
    reset_payload, reset_model = reset_chain_fixture()
    reset_report = finite_history_inference(reset_payload)
    reset_check = verify_history(reset_payload, reset_report)
    reset_reference = exact_reset_chain_reference(reset_model, reset_payload, reset_report)
    return {"schema": "FFBBP_DEV59_NUMERICAL_CAMPAIGN_V1", "baseline_commit": "891fd00b48b9e2fcade398e4be4b1e5f7effff4b",
            "producer_sha256": digest(RUNTIME / "dev59_certified_inference.py"),
            "checker_sha256": digest(__file__), "polynomial_cases": polynomial, "finite_histories": histories,
            "continuous_cell_histories": [{"model": reset_model, "input": reset_payload, "report": reset_report,
                                            "check": reset_check, "reference": reset_reference}],
            "summary": {"adaptive_runs": len(polynomial), "finite_history_runs": len(histories),
                        "certified_adaptive_runs": sum(item["report"]["certificate_valid"] for item in polynomial),
                        "tolerance_met_runs": sum(item["report"]["tolerance_met"] for item in polynomial),
                        "target_histories": witnesses["target_histories"],
                        "intermediate_marginals": witnesses["intermediate_marginals"],
                        "event_projections": witnesses["event_projections"],
                        "continuous_cell_history_runs": 1,
                        "derived_transition_entries": reset_reference["transition_entries_from_exact_density_integrals"],
                        "continuous_cell_marginals": reset_reference["intermediate_continuous_cell_marginals"]},
            "qualification": {"source_scoped_synthetic_evidence": True, "independent_external_review": False,
                              "continuous_to_atomic_tv_certified": False, "default_runtime_route_changed": False,
                              "scientific_qualification": False, "release_authorized": False}}


def verify_campaign(data):
    """Verify the complete saved case census without importing the producer."""
    require(data["schema"] == "FFBBP_DEV59_NUMERICAL_CAMPAIGN_V1", "wrong campaign schema")
    require(data["baseline_commit"] == "891fd00b48b9e2fcade398e4be4b1e5f7effff4b", "wrong campaign baseline")
    require(data["producer_sha256"] == digest(RUNTIME / "dev59_certified_inference.py") and data["checker_sha256"] == digest(__file__),
            "campaign source binding differs")
    expected_cases = [(name, strategy) for name in ("affine", "signed", "correlated", "interior_zero", "concentrated", "small_evidence")
                      for strategy in ("uniform", "uncertainty")]
    require([(case["case"], case["strategy"]) for case in data["polynomial_cases"]] == expected_cases, "polynomial census differs")
    for case in data["polynomial_cases"]:
        expected = polynomial_fixture(case["case"])
        expected["strategy"] = case["strategy"]
        require(case["input"] == expected, "polynomial protocol input differs")
        require(verify_adaptive(case["input"], case["report"]) == case["check"], "saved polynomial check differs")
    require(len(data["finite_histories"]) == 1, "finite history census differs")
    history = data["finite_histories"][0]
    require(history["input"] == history_fixture(), "finite history protocol differs")
    require(verify_history(history["input"], history["report"]) == history["check"], "saved history check differs")
    witnesses = exact_history_witnesses(history["input"], history["report"])
    require(witnesses == history["witnesses"], "saved witnesses differ")
    require(len(data["continuous_cell_histories"]) == 1, "continuous cell census differs")
    case = data["continuous_cell_histories"][0]
    payload, model = reset_chain_fixture()
    require(case["input"] == payload and case["model"] == model, "continuous cell protocol differs")
    require(verify_history(case["input"], case["report"]) == case["check"], "saved continuous cell check differs")
    reference = exact_reset_chain_reference(case["model"], case["input"], case["report"])
    require(reference == case["reference"], "saved continuous reset reference differs")
    require(data["summary"] == {
        "adaptive_runs": 12, "finite_history_runs": 1,
        "certified_adaptive_runs": sum(c["report"]["certificate_valid"] for c in data["polynomial_cases"]),
        "tolerance_met_runs": sum(c["report"]["tolerance_met"] for c in data["polynomial_cases"]),
        "target_histories": witnesses["target_histories"], "intermediate_marginals": witnesses["intermediate_marginals"],
        "event_projections": witnesses["event_projections"], "continuous_cell_history_runs": 1,
        "derived_transition_entries": reference["transition_entries_from_exact_density_integrals"],
        "continuous_cell_marginals": reference["intermediate_continuous_cell_marginals"],
    }, "campaign summary differs from complete observed census")
    require(data["qualification"] == {"source_scoped_synthetic_evidence": True, "independent_external_review": False,
                                      "continuous_to_atomic_tv_certified": False, "default_runtime_route_changed": False,
                                      "scientific_qualification": False, "release_authorized": False},
            "unsupported campaign qualification")
    return True


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", action="store_true", help="execute and write the source-bound campaign receipt")
    group.add_argument("--check", action="store_true", help="execute and compare the saved source-bound campaign")
    group.add_argument("--verify-only", action="store_true", help="check saved receipts without invoking either producer")
    parser.add_argument("--output", type=Path, default=EVIDENCE)
    args = parser.parse_args(argv)
    if args.verify_only:
        data = json.loads(args.output.read_text())
        verify_campaign(data)
    else:
        data = campaign()
        verify_campaign(data)
        if args.write:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps(data, sort_keys=True, indent=2)+"\n")
        else:
            require(json.loads(args.output.read_text()) == data, "executed campaign differs from saved receipt")
    print(json.dumps({"status": "PASS", "mode": "VERIFY_ONLY" if args.verify_only else "FRESH_EXECUTION",
                      "summary": data["summary"], "output": str(args.output.relative_to(ROOT)) if args.output.is_relative_to(ROOT) else str(args.output)}, sort_keys=True))


if __name__ == "__main__":
    main()
