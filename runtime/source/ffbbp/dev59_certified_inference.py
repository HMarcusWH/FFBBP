"""Opt-in adaptive polynomial enclosures and finite-history error certificates.

Polynomial certificates concern an explicit rational model on one compact
interval.  Bernstein coefficients prove the local ranges; cell masses are
integrated exactly.  The adaptive search controls enclosure width, never the
truth of an external model.  Finite-history certificates concern supplied
finite kernels, likelihood intervals and a fixed target through Q-only pruning.
Neither interface changes a historical runtime route or admits a release.
"""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
from math import comb
from pathlib import Path
import json

from . import dev54_finite_bounds as finite

ADAPTIVE_SCHEMA = "FFBBP_DEV59_ADAPTIVE_POLYNOMIAL_V1"
ADAPTIVE_REPORT_SCHEMA = "FFBBP_DEV59_ADAPTIVE_POLYNOMIAL_REPORT_V1"
HISTORY_SCHEMA = "FFBBP_DEV59_FINITE_HISTORY_V1"
HISTORY_REPORT_SCHEMA = "FFBBP_DEV59_FINITE_HISTORY_REPORT_V1"
MAX_INPUT_BITS = 512
MAX_RESULT_BITS = 4096
MAX_CELLS = 128
MAX_POLYNOMIAL_DEGREE = 16
MAX_OBSERVABLES = 16
MAX_EPOCHS = 128
MAX_JSON_BYTES = 2 * 1024 * 1024


class CertificationRefusal(ValueError):
    """The request exceeds or violates this interface's explicit contract."""


def _checked(value):
    value = F(value)
    if max(abs(value.numerator).bit_length(), value.denominator.bit_length()) > MAX_RESULT_BITS:
        raise CertificationRefusal("calculated rational exceeds 4096 bits")
    return value


def _rational(value):
    if type(value) not in (int, str, F):
        raise CertificationRefusal("scalars must be explicit rationals; floats and booleans are unsupported")
    if type(value) is str and (len(value) > 400 or "e" in value.lower()):
        raise CertificationRefusal("rational text exceeds the supported contract")
    try:
        value = F(value)
    except (ValueError, ZeroDivisionError, OverflowError) as exc:
        raise CertificationRefusal("invalid rational") from exc
    if max(abs(value.numerator).bit_length(), value.denominator.bit_length()) > MAX_INPUT_BITS:
        raise CertificationRefusal("input rational exceeds 512 bits")
    return value


def _sum(values):
    total = F(0)
    for value in values:
        total = _checked(total + value)
    return total


def _fields(value, expected, label):
    if type(value) is not dict or set(value) != set(expected):
        raise CertificationRefusal("incorrect " + label + " fields")


def _name(value):
    if type(value) is not str or not value or len(value) > 256:
        raise CertificationRefusal("a nonempty identifier of at most 256 characters is required")
    return value


def _integer(value, low, high, label):
    if type(value) is not int or not low <= value <= high:
        raise CertificationRefusal(label + " is outside its supported integer range")
    return value


def _json(value):
    try:
        data = json.dumps(value, sort_keys=True, separators=(",", ":"),
                          ensure_ascii=True, allow_nan=False).encode("ascii")
    except (TypeError, ValueError, OverflowError, RecursionError) as exc:
        raise CertificationRefusal("input must be finite JSON data") from exc
    if len(data) > MAX_JSON_BYTES:
        raise CertificationRefusal("input exceeds 2 MiB")
    return data


def _strings(value):
    if type(value) is F:
        return str(_checked(value))
    if type(value) in (tuple, list):
        return [_strings(item) for item in value]
    if type(value) is dict:
        return {key: _strings(item) for key, item in value.items()}
    return value


def _implementation():
    return {
        "adaptive_history_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "finite_bounds_sha256": sha256(Path(finite.__file__).read_bytes()).hexdigest(),
    }


def _scope():
    return {
        "external_model_validated": False,
        "continuous_to_atomic_tv_certified": False,
        "default_runtime_route_changed": False,
        "scientific_qualification": False,
        "release_authorized": False,
    }


def _polynomial(values):
    if type(values) is not list or not 1 <= len(values) <= MAX_POLYNOMIAL_DEGREE + 1:
        raise CertificationRefusal("polynomial needs 1..17 ascending power coefficients")
    values = tuple(map(_rational, values))
    while len(values) > 1 and values[-1] == 0:
        values = values[:-1]
    return values


def _integral(coefficients, lower, upper):
    return _sum(_checked(c * _checked(upper ** (i + 1) - lower ** (i + 1)) / (i + 1))
                for i, c in enumerate(coefficients))


def _bernstein(coefficients, lower, upper):
    """Exact power-to-Bernstein conversion after x=lower+(upper-lower)t.

    Bernstein basis functions on 0<=t<=1 are nonnegative and sum to one.
    Consequently min/max of these coefficients enclose the entire cell.
    """
    degree = len(coefficients) - 1
    width = _checked(upper - lower)
    shifted = tuple(_sum(_checked(coefficients[j] * comb(j, k) *
                                  _checked(lower ** (j-k)) * _checked(width ** k))
                         for j in range(k, degree + 1))
                    for k in range(degree + 1))
    values = tuple(_sum(_checked(shifted[k] * F(comb(i, k), comb(degree, k)))
                        for k in range(i + 1))
                   for i in range(degree + 1))
    return min(values), max(values)


def _down(value, bits):
    denominator = 1 << bits
    return F((value.numerator * denominator) // value.denominator, denominator)


def _up(value, bits):
    denominator = 1 << bits
    return F(-((-value.numerator * denominator) // value.denominator), denominator)


def _fixed_mass_bounds(cells, observable, steps, likelihood_ranges):
    """Exact signed-product bisection for fixed normalized cell masses."""
    evidence = (_sum(_checked(c["mass"] * f[0]) for c, f in zip(cells, likelihood_ranges)),
                _sum(_checked(c["mass"] * f[1]) for c, f in zip(cells, likelihood_ranges)))
    if evidence[0] <= 0:
        return None
    floor = min(c["observables"][observable][0] for c in cells)
    ceiling = max(c["observables"][observable][1] for c in cells)
    left, right = floor, ceiling
    for _ in range(steps):
        mid = _checked((left + right) / 2)
        bound = _sum(_checked(c["mass"] * min(_checked(f[0] * (c["observables"][observable][0] - mid)),
                                               _checked(f[1] * (c["observables"][observable][0] - mid))))
                     for c, f in zip(cells, likelihood_ranges))
        if bound >= 0:
            left = mid
        else:
            right = mid
    low = left
    left, right = floor, ceiling
    for _ in range(steps):
        mid = _checked((left + right) / 2)
        bound = _sum(_checked(c["mass"] * max(_checked(f[0] * (c["observables"][observable][1] - mid)),
                                               _checked(f[1] * (c["observables"][observable][1] - mid))))
                     for c, f in zip(cells, likelihood_ranges))
        if bound <= 0:
            right = mid
        else:
            left = mid
    return {"evidence": evidence, "posterior": (low, right),
            "bisection_endpoint_allowance": _checked((ceiling - floor) / (1 << steps))}


def _adaptive_input(payload):
    _fields(payload, ("schema", "target", "domain", "density", "likelihood", "observables", "budget", "strategy"), "adaptive")
    raw = _json(payload)
    if payload["schema"] != ADAPTIVE_SCHEMA:
        raise CertificationRefusal("incorrect adaptive schema")
    _fields(payload["target"], ("model", "observation"), "adaptive target")
    for value in payload["target"].values():
        _name(value)
    if type(payload["domain"]) is not list or len(payload["domain"]) != 2:
        raise CertificationRefusal("domain needs two rational endpoints")
    lower, upper = map(_rational, payload["domain"])
    if lower >= upper:
        raise CertificationRefusal("domain must have positive finite length")
    density, likelihood = _polynomial(payload["density"]), _polynomial(payload["likelihood"])
    observables = payload["observables"]
    if type(observables) is not list or not 1 <= len(observables) <= MAX_OBSERVABLES:
        raise CertificationRefusal("expected 1..16 observables")
    names, polynomials = [], []
    for observable in observables:
        _fields(observable, ("name", "coefficients"), "observable")
        names.append(_name(observable["name"]))
        polynomials.append(_polynomial(observable["coefficients"]))
    if len(set(names)) != len(names):
        raise CertificationRefusal("observable names must be distinct")
    budget = payload["budget"]
    _fields(budget, ("max_cells", "max_evaluations", "max_depth", "initial_precision_bits",
                     "max_precision_bits", "bisection_steps", "tolerance"), "adaptive budget")
    _integer(budget["max_cells"], 1, MAX_CELLS, "max_cells")
    _integer(budget["max_evaluations"], 1, 4096, "max_evaluations")
    _integer(budget["max_depth"], 0, 32, "max_depth")
    _integer(budget["initial_precision_bits"], 4, 128, "initial_precision_bits")
    _integer(budget["max_precision_bits"], budget["initial_precision_bits"], 128, "max_precision_bits")
    _integer(budget["bisection_steps"], 1, 64, "bisection_steps")
    tolerance = _rational(budget["tolerance"])
    if tolerance <= 0:
        raise CertificationRefusal("tolerance must be positive")
    if payload["strategy"] not in ("uncertainty", "uniform"):
        raise CertificationRefusal("unsupported refinement strategy")
    return raw, lower, upper, density, likelihood, names, polynomials, tolerance


def adaptive_polynomial_inference(payload):
    """Adaptively enclose E[g(X)|observation] for a supplied polynomial model.

    All polynomial coefficients and the domain are exact rationals. A complete
    cell evaluation computes density, likelihood and every observable envelope;
    this is the unit of ``max_evaluations``. A split costs two such evaluations.
    Cached envelopes are reused only inside this immutable input invocation.

    Nonnegativity or a positive evidence floor may remain unresolved. Exhausting
    a budget never promotes an unresolved result or a missed width tolerance.
    """
    (raw, lower, upper, density, likelihood, names, observables,
     tolerance) = _adaptive_input(payload)
    budget = payload["budget"]
    normalizer = _integral(density, lower, upper)
    if normalizer <= 0:
        raise CertificationRefusal("prior polynomial lacks a positive integral")
    cache, active = {}, [(lower, upper, 0)]
    counters = {"logical_cell_requests": 0, "physical_cell_evaluations": 0,
                "cache_hits": 0, "polynomial_range_evaluations": 0,
                "refinements": 0, "precision_increases": 0, "bound_recomputations": 0}

    def cell(descriptor):
        a, b, depth = descriptor
        key = (a, b)
        counters["logical_cell_requests"] += 1
        if key in cache:
            counters["cache_hits"] += 1
            return cache[key]
        if counters["physical_cell_evaluations"] >= budget["max_evaluations"]:
            raise CertificationRefusal("internal evaluation budget overrun")
        item = {"domain": (a, b), "depth": depth,
                "mass": _checked(_integral(density, a, b) / normalizer),
                "density": _bernstein(density, a, b),
                "likelihood": _bernstein(likelihood, a, b),
                "observables": [_bernstein(p, a, b) for p in observables]}
        counters["physical_cell_evaluations"] += 1
        counters["polynomial_range_evaluations"] += 2 + len(observables)
        cache[key] = item
        return item

    bits = budget["initial_precision_bits"]
    trace, results, bridge = [], [], None
    status, reason = "UNRESOLVED", "NOT_EVALUATED"
    while True:
        cells = [cell(descriptor) for descriptor in active]
        invalid = [i for i, c in enumerate(cells) if c["density"][0] < 0 or c["likelihood"][0] < 0]
        results, bridge = [], None
        if invalid:
            status, reason = "UNRESOLVED_NONNEGATIVITY", "BERNSTEIN_LOWER_BOUND_NEGATIVE"
        else:
            if any(c["mass"] < 0 for c in cells) or _sum(c["mass"] for c in cells) != 1:
                raise CertificationRefusal("exact cell masses do not form a probability law")
            raw_ranges = [c["likelihood"] for c in cells]
            raw_results = [_fixed_mass_bounds(cells, i, budget["bisection_steps"], raw_ranges)
                           for i in range(len(names))]
            counters["bound_recomputations"] += len(names)
            if any(result is None for result in raw_results):
                status, reason = "UNRESOLVED_EVIDENCE", "POSITIVE_COMMON_EVIDENCE_FLOOR_UNAVAILABLE"
            else:
                scale = max(c["likelihood"][1] for c in cells)
                while True:
                    rounded = [(_down(_checked(lo / scale), bits), _up(_checked(hi / scale), bits))
                               for lo, hi in raw_ranges]
                    rounded_results = [_fixed_mass_bounds(cells, i, budget["bisection_steps"], rounded)
                                       for i in range(len(names))]
                    counters["bound_recomputations"] += len(names)
                    if all(result is not None for result in rounded_results):
                        rounding_growth = max(_checked((r["posterior"][1] - r["posterior"][0]) -
                                                       (exact["posterior"][1] - exact["posterior"][0]))
                                              for r, exact in zip(rounded_results, raw_results))
                        if rounding_growth <= tolerance / 4 or bits == budget["max_precision_bits"]:
                            break
                    elif bits == budget["max_precision_bits"]:
                        break
                    bits = min(budget["max_precision_bits"], bits * 2)
                    counters["precision_increases"] += 1
                if any(result is None for result in rounded_results):
                    status, reason = "UNRESOLVED_ROUNDING", "OUTWARD_GRID_LOST_POSITIVE_EVIDENCE_FLOOR"
                else:
                    bridge = {"common_likelihood_scale": scale, "precision_bits": bits,
                              "rounding": "LOWER_DOWN_UPPER_UP", "rounded_scaled_likelihoods": rounded}
                    for name, result, exact in zip(names, rounded_results, raw_results):
                        interval = result["posterior"]
                        results.append({"name": name, "posterior": interval,
                                        "evidence": tuple(_checked(x * scale) for x in result["evidence"]),
                                        "unrounded_posterior": exact["posterior"],
                                        "unrounded_evidence": exact["evidence"],
                                        "enclosure_width_before_rounding": _checked(exact["posterior"][1] - exact["posterior"][0]),
                                        "directed_rounding_width_increase": _checked((interval[1] - interval[0]) -
                                                                                     (exact["posterior"][1] - exact["posterior"][0])),
                                        "bisection_endpoint_allowance": result["bisection_endpoint_allowance"],
                                        "tolerance_met": interval[1] - interval[0] <= tolerance})
                    if all(result["tolerance_met"] for result in results):
                        status, reason = "CERTIFIED_TOLERANCE_MET", "ALL_OBSERVABLE_WIDTHS_MEET_TOLERANCE"
                    else:
                        status, reason = "CERTIFIED_BUDGET_EXHAUSTED", "TOLERANCE_NOT_MET"
        trace.append({"cells": len(cells), "physical_evaluations": counters["physical_cell_evaluations"],
                      "precision_bits": bits, "status": status,
                      "maximum_width": max((r["posterior"][1] - r["posterior"][0] for r in results), default=None)})
        if status == "CERTIFIED_TOLERANCE_MET":
            break
        eligible = [i for i, c in enumerate(cells) if c["depth"] < budget["max_depth"]]
        if invalid:
            eligible = [i for i in eligible if i in invalid]
        if not eligible:
            reason += ";MAXIMUM_DEPTH"
            break
        if len(active) >= budget["max_cells"]:
            reason += ";MAXIMUM_CELLS"
            break
        if counters["physical_cell_evaluations"] + 2 > budget["max_evaluations"]:
            reason += ";MAXIMUM_EVALUATIONS"
            break
        if payload["strategy"] == "uniform":
            chosen = min(eligible, key=lambda i: (cells[i]["depth"], cells[i]["domain"][0]))
        else:
            def priority(i):
                c = cells[i]
                if invalid:
                    uncertainty = _checked((c["domain"][1] - c["domain"][0]) *
                                           max(-c["density"][0], -c["likelihood"][0], F(0)))
                else:
                    uncertainty = max(_checked(c["mass"] * ((c["likelihood"][1] - c["likelihood"][0]) *
                                                             (max(x["observables"][j][1] for x in cells) -
                                                              min(x["observables"][j][0] for x in cells)) +
                                                             c["likelihood"][1] * (g[1] - g[0])))
                                      for j, g in enumerate(c["observables"]))
                return (-uncertainty, c["domain"][0])
            chosen = min(eligible, key=priority)
        a, b, depth = active[chosen]
        mid = _checked((a + b) / 2)
        active[chosen:chosen+1] = [(a, mid, depth + 1), (mid, b, depth + 1)]
        counters["refinements"] += 1
    return _strings({
        "schema": ADAPTIVE_REPORT_SCHEMA, "input_sha256": sha256(raw).hexdigest(),
        "implementation_sha256": _implementation(), "target": payload["target"],
        "status": status, "stop_reason": reason,
        "certificate_valid": status.startswith("CERTIFIED_"),
        "tolerance_met": status == "CERTIFIED_TOLERANCE_MET",
        "scope": "EXACT_RATIONAL_UNIVARIATE_POLYNOMIAL_MODEL_ON_COMPACT_DOMAIN",
        "strategy": payload["strategy"], "prior_normalizer": normalizer,
        "results": results, "cells": cells, "rounding": bridge,
        "trace": trace, "accounting": counters,
        "cache_scope": "ONE_IMMUTABLE_INPUT_INVOCATION",
        "evaluation_unit": "COMPLETE_CELL_DENSITY_LIKELIHOOD_AND_ALL_OBSERVABLE_ENCLOSURES",
        "bisection_error_already_included_in_intervals": True,
        "within_cell_independence_assumed": False, **_scope(),
    })


def _vector(values, length=None):
    if type(values) is not list or not 1 <= len(values) <= MAX_CELLS:
        raise CertificationRefusal("expected 1..128 finite weights")
    if length is not None and len(values) != length:
        raise CertificationRefusal("finite dimensions disagree")
    result = tuple(map(_rational, values))
    if any(value < 0 for value in result):
        raise CertificationRefusal("negative finite weight")
    return result


def _states(values):
    if type(values) is not list or not 1 <= len(values) <= MAX_CELLS:
        raise CertificationRefusal("expected 1..128 finite states")
    for state in values:
        _fields(state, ("label", "cardinality"), "state")
        _name(state["label"])
        _integer(state["cardinality"], 0, 128, "cardinality")
    if len({s["label"] for s in values}) != len(values):
        raise CertificationRefusal("state labels must be distinct")
    return values


def _normalize(values):
    total = _sum(values)
    if total <= 0:
        raise CertificationRefusal("finite weights have no positive total")
    return tuple(_checked(value / total) for value in values)


def _kernel(rows, sources, destinations):
    if type(rows) is not list or len(rows) != sources:
        raise CertificationRefusal("kernel must have one row per source state")
    result = tuple(_vector(row, destinations) for row in rows)
    if any(_sum(row) != 1 for row in result):
        raise CertificationRefusal("every kernel row must sum to exactly one")
    return result


def _tv(first, second):
    return _checked(_sum(abs(a-b) for a, b in zip(first, second)) / 2)


def _transition(prior, law, target, approximate):
    contraction = max(_tv(a, b) for a in target for b in target)
    errors = tuple(_tv(a, b) for a, b in zip(target, approximate))
    error = _sum(_checked(q * e) for q, e in zip(law, errors))
    following = tuple(_sum(_checked(law[i] * approximate[i][j]) for i in range(len(law)))
                      for j in range(len(target[0])))
    return {"approximate_law": following,
            "tv_upper": min(F(1), _checked(contraction * prior + error)),
            "target_contraction": contraction, "weighted_kernel_error": error,
            "uniform_kernel_error": max(errors)}


def _rounded_operation(result, bits):
    _strings(result)  # Enforce calculated-rational limits before serialization.
    exact = _checked(result["tv_upper"])
    result = dict(result)
    rounded = min(F(1), _up(exact, bits))
    result.update(exact_tv_upper=exact, tv_upper=rounded,
                  tv_rounding_increase=_checked(rounded-exact), tv_precision_bits=bits)
    return result


def _events(events, states, approximate, bound):
    labels = [state["label"] for state in states]
    if type(events) is not list or len(events) > MAX_CELLS:
        raise CertificationRefusal("expected at most 128 events")
    names, results = set(), []
    for event in events:
        _fields(event, ("name", "members"), "event")
        name, members = _name(event["name"]), event["members"]
        if name in names:
            raise CertificationRefusal("event names must be distinct")
        names.add(name)
        if (type(members) is not list or any(type(x) is not str or x not in labels for x in members)
                or len(set(members)) != len(members)):
            raise CertificationRefusal("event members must be distinct current state labels")
        q = _sum(weight for label, weight in zip(labels, approximate) if label in members)
        if not members:
            interval = (F(0), F(0))
        elif len(members) == len(labels):
            interval = (F(1), F(1))
        else:
            interval = (max(F(0), _checked(q-bound)), min(F(1), _checked(q+bound)))
        results.append({"name": name, "members": members,
                        "approximate_probability": q, "target_probability_interval": interval})
    return results


def finite_history_inference(payload):
    """Compose finite filtering certificates across changing finite alphabets.

    A rectangular stochastic transition may add/remove representable states.
    Cardinalities label states of a finite model; no infinite-cardinality or
    joint-history theorem is asserted. Missing observations mean the identity
    update. Pruning always changes the approximate law only. A lost positive
    floor raises a structured refusal, never a zero-evidence target claim.
    """
    _fields(payload, ("schema", "target", "states", "initial", "epochs", "precision_bits"), "history")
    raw = _json(payload)
    if payload["schema"] != HISTORY_SCHEMA:
        raise CertificationRefusal("incorrect finite-history schema")
    _fields(payload["target"], ("model", "history"), "history target")
    for value in payload["target"].values():
        _name(value)
    bits = _integer(payload["precision_bits"], 16, 256, "precision_bits")
    states = _states(payload["states"])
    initial = payload["initial"]
    _fields(initial, ("target_lower", "target_upper", "approximate_weights"), "initial")
    lower, upper, weights = (_vector(initial[key], len(states))
                             for key in ("target_lower", "target_upper", "approximate_weights"))
    law = _normalize(weights)
    try:
        initial_result = _rounded_operation({**finite.posterior_box(lower, upper, law),
                                             "approximate_law": law}, bits)
    except (finite.FiniteBoundRefusal, finite.UnresolvedEvidence) as exc:
        raise CertificationRefusal(str(exc)) from exc
    bound = initial_result["tv_upper"]
    epochs = payload["epochs"]
    if type(epochs) is not list or len(epochs) > MAX_EPOCHS:
        raise CertificationRefusal("expected at most 128 epochs")
    names, results, transition_entries = set(), [], 0
    for epoch in epochs:
        _fields(epoch, ("name", "transition", "observation", "prune", "events"), "epoch")
        name = _name(epoch["name"])
        if name in names:
            raise CertificationRefusal("epoch names must be distinct")
        names.add(name)
        operations = []
        transition = epoch["transition"]
        if transition is not None:
            _fields(transition, ("states", "target_kernel", "approximate_kernel"), "transition")
            following = _states(transition["states"])
            target = _kernel(transition["target_kernel"], len(states), len(following))
            approximate = _kernel(transition["approximate_kernel"], len(states), len(following))
            result = _rounded_operation(_transition(bound, law, target, approximate), bits)
            law, bound = result["approximate_law"], result["tv_upper"]
            transition_entries += len(states) * len(following)
            operations.append({"kind": "transition", "source_states": states, "destination_states": following, **result})
            states = following
        observation = epoch["observation"]
        if type(observation) is not dict or observation.get("kind") not in ("missing", "likelihood"):
            raise CertificationRefusal("unsupported observation kind")
        if observation["kind"] == "missing":
            _fields(observation, ("kind",), "missing observation")
            operations.append({"kind": "missing", "approximate_law": law, "tv_upper": bound})
        else:
            _fields(observation, ("kind", "target_lower", "target_upper", "approximate"), "likelihood")
            lo, hi, approx = (_vector(observation[key], len(states))
                             for key in ("target_lower", "target_upper", "approximate"))
            try:
                result = _rounded_operation(finite.likelihood_bound(bound, law, lo, hi, approx), bits)
            except (finite.FiniteBoundRefusal, finite.UnresolvedEvidence) as exc:
                raise CertificationRefusal(str(exc)) from exc
            law, bound = result["approximate_law"], result["tv_upper"]
            operations.append({"kind": "likelihood", **result})
        if epoch["prune"] is not None:
            keep = epoch["prune"]
            if type(keep) is not list or len(keep) != len(states) or any(type(x) is not bool for x in keep):
                raise CertificationRefusal("pruning needs one Boolean per current state")
            try:
                result = _rounded_operation(finite.pruning_bound(bound, law, keep), bits)
            except (finite.FiniteBoundRefusal, finite.UnresolvedEvidence) as exc:
                raise CertificationRefusal(str(exc)) from exc
            law, bound = result["approximate_law"], result["tv_upper"]
            operations.append({"kind": "prune", "target_unchanged": True, **result})
        events = _events(epoch["events"], states, law, bound)
        results.append({"name": name, "states": states, "operations": operations,
                        "approximate_law": law, "tv_upper": bound, "events": events})
    return _strings({
        "schema": HISTORY_REPORT_SCHEMA, "input_sha256": sha256(raw).hexdigest(),
        "implementation_sha256": _implementation(), "target": payload["target"],
        "status": "CERTIFIED_FINITE_HISTORY", "scope": "CONDITIONAL_CURRENT_MARGINALS_OF_SUPPLIED_FINITE_MODEL",
        "initial": initial_result, "epochs": results, "final_states": states,
        "final_approximate_law": law, "final_tv_upper": bound,
        "rounding": "TV_UPWARD_DYADIC_APPROXIMATE_LAWS_EXACT",
        "precision_bits": bits,
        "accounting": {"epochs": len(results), "transitions": sum(e["transition"] is not None for e in epochs),
                       "transition_entries": transition_entries,
                       "likelihood_updates": sum(e["observation"]["kind"] == "likelihood" for e in epochs),
                       "missing_observations": sum(e["observation"]["kind"] == "missing" for e in epochs),
                       "pruning_operations": sum(e["prune"] is not None for e in epochs)},
        "upstream_enclosure_provenance_verified": False,
        "cell_kernel_semantics_verified": False,
        "joint_path_law_certified": False, **_scope(),
    })
