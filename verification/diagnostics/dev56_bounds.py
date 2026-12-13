"""Enclose a B017 one-newborn event and two four-node approximations.

Verification only. No change to the registered quadrature or the runtime.
"""
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
import json
from math import fsum, sqrt
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT / "runtime/source"
PROTOCOL = SOURCE / "evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json"
sys.path[:0] = [str(HERE), str(SOURCE)]

from dev55_partition_bounds import posterior_bounds
from dev56_certificate import verify_bounds
from ffbbp.b017_build3_source_bounds import (
    CASE_SHAS, MODEL, PROFILE, PROTOCOL_SHA, admitted_case, beta_cdf_interval,
    exact_uniform_u_bounds,
)
from ffbbp.d24at_birth_cell_envelopes import cell_epoch_envelope, newborn_integrated_epoch
from ffbbp.e7_e3g_population_quadrature import beta_quantiles
from ffbbp.e7_e3g_selected_gaussian import selected_epoch_likelihood

HALF = F(1, 2)
SHAPES = ((F(2), F(2)), (F(5, 2), F(2)))
LEVELS = (2, 4, 8, 16)


def marginal(shape, n):
    """Exhaustive equal-width partition. All CDF differences round outwards."""
    if type(n) is not int or n not in LEVELS:
        raise ValueError("an admitted even subdivision is required")
    cuts = [F(i, n) for i in range(n + 1)]
    cdf = [beta_cdf_interval(shape, q) for q in cuts]
    cdf[-1] = (F(1), F(1))
    result = []
    for i in range(n):
        a, b = cdf[i], cdf[i+1]
        mass = b[0] - a[1], b[1] - a[0]
        if not 0 < mass[0] <= mass[1] <= 1:
            raise ValueError("invalid birth mass")
        result.append(((cuts[i], cuts[i+1]), mass))
    return result


def partition(n):
    """Each event label is constant off the null set of cell boundaries."""
    for (x, a), (y, b) in product(*(marginal(s, n) for s in SHAPES)):
        yield (x, y), (a[0]*b[0], a[1]*b[1]), int(y[0] >= HALF)


def quantile_interval(shape, u):
    """Enclose an ideal Q2 quantile independently of the issued SciPy node."""
    left, right = F(0), F(1)
    for _ in range(32):
        mid = (left + right) / 2
        lo, hi = beta_cdf_interval(shape, mid)
        if hi < u[0]:
            left = mid
        elif lo > u[1]:
            right = mid
        else:
            raise ValueError("CDF could not separate a quantile cut")
    return left, right


def nodes(model):
    """Bind each issued node to its ideal bracket and distinct half-cell."""
    axes = [[quantile_interval(s, u) for u in exact_uniform_u_bounds()] for s in SHAPES]
    issued = sorted(beta_quantiles(model, None, 0, 2))
    rows = []
    for (point, weight), brackets, (box, mass, event) in zip(
            issued, product(*axes), partition(2), strict=True):
        if type(weight) is not float or weight != 0.25:
            raise ValueError("Q2 weight changed")
        for value, (lo, hi), (a, b) in zip(point, brackets, box, strict=True):
            if type(value) is not float or not a < lo <= F(value) <= hi < b:
                raise ValueError("Q2 node outside its certified half-cell")
        rows.append((point, brackets, mass, event))
    return rows


def runtime_likelihood(model, profile, epoch, field, point, route):
    """Sum the runtime site and extent law for one newborn, no survivors."""
    groups = ((0,),)
    values = []
    for (site,), p in model.group.spatial_kernel(None, (0,), groups, field, (point,)):
        core = field, 1, ((0, site, point),), groups
        for extent, q in enumerate(model.extent_rows(None, core)[0]):
            world = core, ((0, extent),)
            likelihood = selected_epoch_likelihood(model, world, epoch, profile, route)
            values.append(p * q * likelihood)
    return fsum(values)


def distance(a, b):
    """Absolute error interval between members of two closed intervals."""
    return max(F(0), a[0]-b[1], b[0]-a[1]), max(abs(a[0]-b[1]), abs(b[0]-a[1]))


def enclosed(value, interval):
    return interval[0] <= F(value) <= interval[1]


def show(pair):
    return [str(q) for q in pair]


def checked_bounds(masses, likelihoods, indicators):
    result = posterior_bounds(masses, likelihoods, indicators)
    verify_bounds(masses, likelihoods, indicators, result)
    return result


def evaluate(case, field, protocol=PROTOCOL):
    """A conditional posterior under a fixed field and the epoch-one observation."""
    if type(field) is not int or field not in (0, 1):
        raise ValueError("expected field 0 or 1")
    _, model, profile, epochs = admitted_case(protocol, case)
    epoch = epochs[1]
    if model.group.influence_shapes(None, 0) != SHAPES:
        raise ValueError("unreviewed newborn influence law")

    def envelope(box):
        return cell_epoch_envelope(model, profile, epoch, field, (box,), False)

    levels = []
    for n in LEVELS:
        boxes, masses, events = zip(*partition(n))
        result = checked_bounds(masses, [envelope(b) for b in boxes],
                                [(v, v) for v in events])
        if n == 2:
            old = newborn_integrated_epoch(model, profile, epoch, field, 1)
            if not all(enclosed(v, old) for v in result["evidence"]):
                raise ValueError("coarse evidence escaped the D24AT bounds")
        levels.append({"cells": n*n, "evidence": show(result["evidence"]),
                       "posterior": show(result["posterior"])})
    continuous = result["posterior"]

    # Same four likelihood evaluations for both rules. The second rule
    # substitutes the actual Beta mass of the containing half-cell.
    samples = nodes(model)
    likes = [envelope(box) for _, box, _, _ in samples]
    indicators = [(event, event) for _, _, _, event in samples]
    evaluated = {}
    for route in ("A", "B"):
        values = [runtime_likelihood(model, profile, epoch, field, point, route)
                  for point, _, _, _ in samples]
        if not all(enclosed(v, iv) for v, iv in zip(values, likes, strict=True)):
            raise ValueError("runtime likelihood outside its node enclosure")
        evaluated[route] = values

    rules = {}
    for name, mass_box in (("Q2", [(F(1, 4), F(1, 4))]*4),
                           ("half_cell", [m for _, _, m, _ in samples])):
        bound = checked_bounds(mass_box, likes, indicators)
        posterior = bound["posterior"]
        native = {}
        # F_{5/2,2}(1/2) = 9 sqrt(1/2) / 16. Native comparison only.
        below = 0.5 if name == "Q2" else 9 * sqrt(0.5) / 16
        for route, values in evaluated.items():
            terms = [v * (1-below if event else below) / 2
                     for v, (event, _) in zip(values, indicators, strict=True)]
            z = fsum(terms)
            if z <= 0:
                raise ValueError("nonpositive native evidence")
            q = fsum(t for t, (event, _) in zip(terms, indicators, strict=True) if event) / z
            if not enclosed(z, bound["evidence"]) or not enclosed(q, posterior):
                raise ValueError("runtime result outside its rule enclosure")
            native[route] = format(q, ".10f")  # display only, after exact comparisons
        rules[name] = {"posterior": show(posterior), "native_display": native,
                       "absolute_error": show(distance(continuous, posterior))}
    return {"case": case, "field": field, "continuous": levels, "rules": rules}


def replay():
    inputs = [
        HERE / "dev55_partition_bounds.py", HERE / "dev56_certificate.py",
        Path(__file__).resolve(),
        *(SOURCE / "ffbbp" / name for name in (
            "b017_build3_source_bounds.py", "d24ar_global_envelope.py",
            "d24as_field_site_envelope.py", "d24at_birth_cell_envelopes.py",
            "continuous_influence.py", "gaussian_group_bridge.py",
            "e7_e3g_population_quadrature.py", "e7_e3g_selected_gaussian.py")),
    ]
    return {
        "schema": "FFBBP_DEV56_NEWBORN_EVENT_V1",
        "scope": "B017 synthetic epoch 1, one newborn only, field fixed, W[1] >= 1/2",
        "protocol_sha256": PROTOCOL_SHA, "model_digest": MODEL, "profile_digest": PROFILE,
        "observation_digests": CASE_SHAS,
        "source_sha256": {p.relative_to(ROOT).as_posix(): sha256(p.read_bytes()).hexdigest()
                          for p in inputs},
        "results": [evaluate(case, field) for case in sorted(CASE_SHAS) for field in (0, 1)],
        "conditional_on_source_envelopes": True, "runtime_changed": False,
        "continuous_to_atomic_tv_certified": False, "scientific_qualification": False,
        "programme_release": "DENY_FULL_RELEASE",
    }


if __name__ == "__main__":
    print(json.dumps(replay(), allow_nan=False, sort_keys=True, indent=2))
