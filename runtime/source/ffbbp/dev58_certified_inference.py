"""Opt-in, conditional inference bounds on an explicitly supplied partition.

Cell masses enclose a normalized measure; likelihood and observable intervals
must hold throughout each cell. The calculation checks their finite arithmetic,
not those upstream premises. A subsequent finite budget concerns probabilities
of these *cells*. It does not identify a continuous law with a discrete node law.
No historical solver, profile, receipt or default inference route is changed.
"""
from __future__ import annotations

from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path

from . import dev54_finite_bounds as finite

INPUT_SCHEMA = "FFBBP_DEV58_PARTITION_INFERENCE_V1"
REPORT_SCHEMA = "FFBBP_DEV58_PARTITION_REPORT_V1"
MAX_CELLS = 128
MAX_INPUT_BITS = 512
MAX_RESULT_BITS = 4096
FINITE_BRIDGE_BITS = 16


class PartitionRefusal(ValueError):
    """The supplied partition calculation does not meet its explicit contract."""


def _checked(value):
    value = F(value)
    if max(value.numerator.bit_length(), value.denominator.bit_length()) > MAX_RESULT_BITS:
        raise PartitionRefusal("calculated rational exceeds 4096 bits")
    return value


def _rational(value):
    if type(value) not in (int, str, F):
        raise PartitionRefusal("partition scalars must be explicit rationals")
    if type(value) is str and (len(value) > 400 or "e" in value.lower()):
        raise PartitionRefusal("rational text exceeds the supported contract")
    try:
        result = F(value)
    except (ValueError, ZeroDivisionError, OverflowError) as exc:
        raise PartitionRefusal("invalid rational") from exc
    if max(result.numerator.bit_length(), result.denominator.bit_length()) > MAX_INPUT_BITS:
        raise PartitionRefusal("input rational exceeds 512 bits")
    return result


def _boxes(values):
    if type(values) not in (list, tuple) or not 1 <= len(values) <= MAX_CELLS:
        raise PartitionRefusal("partition requires between 1 and 128 cells")
    result = []
    for pair in values:
        if type(pair) not in (list, tuple) or len(pair) != 2:
            raise PartitionRefusal("expected two interval endpoints")
        lo, hi = map(_rational, pair)
        if lo > hi:
            raise PartitionRefusal("reversed interval")
        result.append((lo, hi))
    return result


def _inputs(masses, likelihoods, observables):
    p, f, g = map(_boxes, (masses, likelihoods, observables))
    if not len(p) == len(f) == len(g):
        raise PartitionRefusal("cell dimensions disagree")
    if any(a < 0 or b > 1 for a, b in p):
        raise PartitionRefusal("cell mass outside [0,1]")
    if not sum(a for a, _ in p) <= 1 <= sum(b for _, b in p):
        raise PartitionRefusal("cell mass intervals exclude normalization")
    if any(a < 0 for a, _ in f):
        raise PartitionRefusal("negative likelihood")
    return p, f, g


def _extreme(box, coefficients, maximum=False):
    """Sorted residual allocation; the separate pivot checker validates it."""
    weights = [lo for lo, _ in box]
    residual = _checked(1 - sum(weights))
    for index in sorted(range(len(box)), key=coefficients.__getitem__, reverse=maximum):
        take = min(residual, box[index][1] - weights[index])
        weights[index] = _checked(weights[index] + take)
        residual = _checked(residual - take)
    if residual != 0:
        raise PartitionRefusal("infeasible mass allocation")
    total = F(0)
    for weight, coefficient in zip(weights, coefficients, strict=True):
        total = _checked(total + _checked(weight * coefficient))
    return total


def _pivot_value(box, coefficients, maximum=False):
    """Independent optimality witness: saturate all coordinates off a pivot.

    This does not call the residual allocator. Tied coordinates share their
    remaining capacity. Feasibility and the supporting-pivot inequalities
    prove the linear bound for every normalized member of the mass box.
    """
    pivots = sorted(set(coefficients))
    left, right = 0, len(pivots)
    for _ in range(len(pivots).bit_length() + 1):
        if left >= right:
            break
        mid = (left + right) // 2
        pivot = pivots[mid]
        weights, ties = [], []
        for i, coefficient in enumerate(coefficients):
            lo, hi = box[i]
            if coefficient == pivot:
                weights.append(lo)
                ties.append(i)
            else:
                use_high = (coefficient < pivot) != maximum
                weights.append(hi if use_high else lo)
        residual = _checked(1 - sum(weights))
        capacity = _checked(sum(box[i][1] - box[i][0] for i in ties))
        if 0 <= residual <= capacity:
            share = residual / capacity if capacity else F(0)
            for i in ties:
                weights[i] = _checked(weights[i] + share * (box[i][1] - weights[i]))
            if sum(weights) != 1:
                raise PartitionRefusal("pivot witness does not normalize")
            for weight, coefficient, (lo, hi) in zip(weights, coefficients, box, strict=True):
                if not lo <= weight <= hi:
                    raise PartitionRefusal("pivot witness outside cell mass box")
                if coefficient != pivot:
                    endpoint = hi if (coefficient < pivot) != maximum else lo
                    if weight != endpoint:
                        raise PartitionRefusal("unsaturated pivot witness")
            return _checked(sum(_checked(w * c) for w, c in zip(weights, coefficients, strict=True)))
        if (residual > capacity) != maximum:
            left = mid + 1
        else:
            right = mid
    raise PartitionRefusal("no feasible supporting pivot")


def verify_partition_result(masses, likelihoods, observables, result):
    """Check evidence extrema and posterior endpoint signs independently."""
    p, f, g = _inputs(masses, likelihoods, observables)
    if type(result) is not dict or set(result) != {"evidence", "posterior"}:
        raise PartitionRefusal("incorrect result fields")
    # Calculated results may be larger than an input scalar. Do not silently
    # round them back to the input precision or accept non-rational values.
    pairs = []
    for name in ("evidence", "posterior"):
        pair = result[name]
        if type(pair) not in (list, tuple) or len(pair) != 2 or any(type(v) not in (int, F) for v in pair):
            raise PartitionRefusal("invalid calculated interval")
        lo, hi = map(_checked, pair)
        if lo > hi:
            raise PartitionRefusal("reversed calculated interval")
        pairs.append((lo, hi))
    (z_lo, z_hi), (lower, upper) = pairs
    if z_lo <= 0:
        raise PartitionRefusal("positive common evidence floor unavailable")
    if z_lo != _pivot_value(p, [a for a, _ in f]) or z_hi != _pivot_value(p, [b for _, b in f], True):
        raise PartitionRefusal("incorrect evidence extremum")
    if lower < min(a for a, _ in g) or upper > max(b for _, b in g):
        raise PartitionRefusal("posterior outside observable range")
    low_coeff = [_checked((a if u >= lower else b) * (u - lower))
                 for (a, b), (u, _) in zip(f, g, strict=True)]
    high_coeff = [_checked((b if v >= upper else a) * (v - upper))
                  for (a, b), (_, v) in zip(f, g, strict=True)]
    if _pivot_value(p, low_coeff) < 0 or _pivot_value(p, high_coeff, True) > 0:
        raise PartitionRefusal("posterior sign certificate failed")
    return True


def partition_bounds(masses, likelihoods, observables, *, steps=48):
    """Conditional expectation enclosure using normalized cell mass intervals.

    No conditional independence of likelihood and observable within a cell is
    assumed. Their pointwise interval bounds imply the two signed products.
    """
    if type(steps) is not int or not 1 <= steps <= 128:
        raise PartitionRefusal("bisection steps must be an integer in 1..128")
    p, f, g = _inputs(masses, likelihoods, observables)
    evidence = (_extreme(p, [a for a, _ in f]), _extreme(p, [b for _, b in f], True))
    if evidence[0] <= 0:
        raise PartitionRefusal("positive common evidence floor unavailable")
    floor, ceiling = min(a for a, _ in g), max(b for _, b in g)
    left, right = floor, ceiling
    for _ in range(steps):
        mid = _checked((left + right) / 2)
        coefficients = [_checked(min(a * (u - mid), b * (u - mid)))
                        for (a, b), (u, _) in zip(f, g, strict=True)]
        if _extreme(p, coefficients) >= 0:
            left = mid
        else:
            right = mid
    lower = left
    left, right = floor, ceiling
    for _ in range(steps):
        mid = _checked((left + right) / 2)
        coefficients = [_checked(max(a * (v - mid), b * (v - mid)))
                        for (a, b), (_, v) in zip(f, g, strict=True)]
        if _extreme(p, coefficients, True) <= 0:
            right = mid
        else:
            left = mid
    result = {"evidence": evidence, "posterior": (lower, right)}
    verify_partition_result(masses, likelihoods, observables, result)
    return result


def _fields(value, expected, label):
    if type(value) is not dict or set(value) != set(expected):
        raise PartitionRefusal("incorrect " + label + " fields")


def _name(value):
    if type(value) is not str or not value or len(value) > 256:
        raise PartitionRefusal("nonempty identifier of at most 256 characters required")
    return value


def _json(value):
    try:
        data = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode("ascii")
    except (TypeError, ValueError, OverflowError, RecursionError) as exc:
        raise PartitionRefusal("inference input must be finite JSON data") from exc
    if len(data) > 2 * 1024 * 1024:
        raise PartitionRefusal("inference input exceeds 2 MiB")
    return data


def _strings(value):
    if type(value) is F:
        return str(_checked(value))
    if type(value) in (tuple, list):
        return [_strings(item) for item in value]
    if type(value) is dict:
        return {key: _strings(item) for key, item in value.items()}
    return value


def _finite_rectangle_bridge(lower, upper):
    """Widen a commonly scaled rectangle on a fixed outward dyadic grid.

    Scaling every unnormalized weight by the same positive constant preserves
    its normalized law. Directed rounding then enlarges the permitted family.
    The 16-bit grid controls denominator growth in the finite component-TV sum;
    it never rounds an inward bound or raises the finite arithmetic limit.
    """
    scale = _checked(sum(upper))
    if scale <= 0 or sum(lower) <= 0:
        raise PartitionRefusal("finite-cell bridge lacks a positive rectangular evidence floor")
    denominator = 1 << FINITE_BRIDGE_BITS
    rounded_lower, rounded_upper = [], []
    for lo, hi in zip(lower, upper, strict=True):
        a, b = _checked(lo / scale), _checked(hi / scale)
        down = F((a.numerator * denominator) // a.denominator, denominator)
        up = F(-((-b.numerator * denominator) // b.denominator), denominator)
        if not 0 <= down <= a <= b <= up <= 1:
            raise PartitionRefusal("invalid outward finite rectangle")
        rounded_lower.append(down)
        rounded_upper.append(up)
    if sum(rounded_lower) <= 0:
        raise PartitionRefusal("finite-cell dyadic bridge lacks a positive rounded evidence floor")
    metadata = {
        "common_positive_scale": scale,
        "precision_bits": FINITE_BRIDGE_BITS,
        "rounding": "LOWER_DOWN_UPPER_UP",
        "outward_rounded": True,
        "common_scale_preserves_normalized_laws": True,
        "rounded_rectangle_is_relaxation": True,
        "direct_partition_intervals_rounded": False,
        "target_lower": rounded_lower,
        "target_upper": rounded_upper,
    }
    return rounded_lower, rounded_upper, metadata


def certify_partition_inference(payload):
    """Compute initial partition events and a subsequent finite-cell budget.

    The bridge relaxes each unnormalized cell mass to the product of its mass
    and likelihood intervals. It divides all endpoints by the common sum of
    upper endpoints and rounds outwards on a 16-bit dyadic grid. A positive
    rounded rectangular evidence floor is needed in addition to the coupled
    partition floor. The direct initial event intervals retain their original
    exact arithmetic and mass normalization, and may therefore be tighter.

    Later target kernels must describe the target *cell* probabilities. Their
    applicability to a continuous process is a supplied premise, never inferred
    from node transitions. Identifiers bind this report to the supplied input;
    they are not an authentication mechanism or an upstream proof.
    """
    _fields(payload, ("schema", "target", "cells", "approximate_weights", "steps", "events"), "inference")
    input_bytes = _json(payload)
    if payload["schema"] != INPUT_SCHEMA:
        raise PartitionRefusal("incorrect inference schema")
    target = payload["target"]
    _fields(target, ("model", "observation", "partition"), "target")
    for value in target.values():
        _name(value)
    cells = payload["cells"]
    if type(cells) is not list or not 1 <= len(cells) <= MAX_CELLS:
        raise PartitionRefusal("expected 1..128 cells")
    labels, mass, likelihood = [], [], []
    for cell in cells:
        _fields(cell, ("label", "prior_mass", "likelihood"), "cell")
        labels.append(_name(cell["label"]))
        mass.append(cell["prior_mass"])
        likelihood.append(cell["likelihood"])
    if len(set(labels)) != len(labels):
        raise PartitionRefusal("duplicate cell label")
    p, f, _ = _inputs(mass, likelihood, [(0, 0)] * len(cells))
    events = payload["events"]
    if type(events) is not list or len(events) > MAX_CELLS:
        raise PartitionRefusal("expected at most 128 events")
    initial_events, names = [], set()
    for event in events:
        _fields(event, ("name", "members"), "event")
        name, members = _name(event["name"]), event["members"]
        if name in names:
            raise PartitionRefusal("duplicate event name")
        names.add(name)
        if (type(members) is not list or any(type(x) is not str or x not in labels for x in members)
                or len(set(members)) != len(members)):
            raise PartitionRefusal("event members must be distinct known cell labels")
        observable = [(int(label in members),) * 2 for label in labels]
        result = partition_bounds(mass, likelihood, observable)
        initial_events.append({"name": name, "members": members, **result})
    lower = [_checked(a * c) for (a, _), (c, _) in zip(p, f, strict=True)]
    upper = [_checked(b * d) for (_, b), (_, d) in zip(p, f, strict=True)]
    if sum(lower) <= 0:
        raise PartitionRefusal("finite-cell bridge lacks a positive rectangular evidence floor")
    bridge_lower, bridge_upper, bridge = _finite_rectangle_bridge(lower, upper)
    budget = finite.compose_finite_budget({
        "schema": finite.INPUT_SCHEMA, "labels": labels,
        "initial": {"target_lower": list(map(str, bridge_lower)), "target_upper": list(map(str, bridge_upper)),
                    "approximate_weights": payload["approximate_weights"]},
        "steps": payload["steps"], "events": events,
    })
    return _strings({
        "schema": REPORT_SCHEMA,
        "input_sha256": sha256(input_bytes).hexdigest(),
        "implementation_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "target": target, "labels": labels, "arithmetic": "EXACT_RATIONAL",
        "scope": "CONDITIONAL_SUPPLIED_PARTITION_AND_FINITE_CELL_KERNELS",
        "initial_partition_events": initial_events, "finite_cell_budget": budget,
        "finite_rectangle_bridge": bridge,
        "initial_rectangle_is_relaxation": True,
        "partition_arithmetic_checked": True,
        "upstream_enclosure_provenance_verified": False,
        "cell_kernel_semantics_verified": False,
        "continuous_to_atomic_tv_certified": False,
        "default_runtime_route_changed": False,
        "scientific_qualification": False,
        "release_authorized": False,
    })
