"""Opt-in bounded polynomial moments and discrete synthetic transition reuse.

These entry points keep the original solver routes and receipts intact.
Neither function consumes benchmark truth or provides scientific acceptance.
"""
from __future__ import annotations

from dataclasses import replace
from fractions import Fraction as F
from functools import lru_cache
from hashlib import sha256
from math import comb
from pathlib import Path

from . import dev59_certified_inference as prior


def _controls(coefficients, a, b):
    """Bernstein coefficients after x = a + (b-a)t on the unit interval."""
    n = len(coefficients) - 1
    width = prior._checked(b - a)
    powers = [
        prior._sum(prior._checked(c * comb(j, k) * prior._checked(a ** (j-k))
                                  * prior._checked(width ** k))
                   for j, c in enumerate(coefficients) if j >= k)
        for k in range(n + 1)
    ]
    return tuple(prior._sum(prior._checked(powers[k] * F(comb(i, k), comb(n, k)))
                            for k in range(i + 1)) for i in range(n + 1))


def _product(left, right):
    """B_i^m B_j^n = C(m,i) C(n,j) B_(i+j)^(m+n) / C(m+n,i+j)."""
    m, n = len(left) - 1, len(right) - 1
    result = [F(0)] * (m + n + 1)
    for i, x in enumerate(left):
        for j, y in enumerate(right):
            weight = F(comb(m, i) * comb(n, j), comb(m + n, i + j))
            term = prior._checked(prior._checked(x * y) * weight)
            result[i+j] = prior._checked(result[i+j] + term)
    return result


def polynomial_moments(payload):
    """Enclose compact polynomial posterior moments by exact cell integration.

    A cell calculation now also forms joint Bernstein products. The cell
    ceilings retain their original values, but unit costs need not be equal.
    Only sign uncertainty requires subdivision. Output rounding uses the
    declared dyadic bit bounds. No endpoint bisection is needed.
    """
    raw, a, b, density, likelihood, names, obs, tol = prior._adaptive_input(payload)
    budget = payload["budget"]
    if prior._integral(density, a, b) <= 0:
        raise prior.CertificationRefusal("prior polynomial lacks a positive integral")
    calls = products = 0

    def cell(left, right, depth):
        nonlocal calls, products
        calls += 1
        if calls > budget["max_evaluations"]:
            raise prior.CertificationRefusal("cell evaluation budget exceeded")
        p, q, *gs = [_controls(poly, left, right) for poly in (density, likelihood, *obs)]
        joint = _product(p, q)
        products += len(p) * len(q) + len(joint) * sum(map(len, gs))

        def integral(coeff):
            # Each Bernstein basis polynomial integrates to 1/(degree+1).
            return prior._checked((right - left) * prior._sum(coeff) / len(coeff))

        return dict(domain=(left, right), depth=depth, density_min=min(p), likelihood_min=min(q),
                    prior_mass=integral(p), joint_mass=integral(joint),
                    numerators=[integral(_product(joint, g)) for g in gs])

    cells = [cell(a, b, 0)]
    trace, results, evidence = [], [], None
    bits = budget["initial_precision_bits"]
    while True:
        bad = [i for i, c in enumerate(cells) if min(c["density_min"], c["likelihood_min"]) < 0]
        if not bad:
            break
        eligible = [i for i in bad if cells[i]["depth"] < budget["max_depth"]]
        if not eligible or len(cells) >= budget["max_cells"] or calls + 2 > budget["max_evaluations"]:
            break

        def priority(i):
            c = cells[i]
            lo, hi = c["domain"]
            if payload["strategy"] == "uniform":
                return c["depth"], lo
            return prior._checked((hi-lo) * min(c["density_min"], c["likelihood_min"])), lo

        i = min(eligible, key=priority)
        lo, hi = cells[i]["domain"]
        mid = prior._checked((lo + hi) / 2)
        depth = cells[i]["depth"] + 1
        trace.append((lo, hi))
        cells[i:i+1] = [cell(lo, mid, depth), cell(mid, hi, depth)]

    z = prior._sum(c["joint_mass"] for c in cells)
    if bad:
        status = "UNRESOLVED_NONNEGATIVITY"
    elif z <= 0:
        status = "UNRESOLVED_EVIDENCE"
    else:
        evidence = prior._checked(z / prior._sum(c["prior_mass"] for c in cells))
        exact = [prior._checked(prior._sum(c["numerators"][i] for c in cells) / z)
                 for i in range(len(names))]
        while True:
            intervals = [(prior._checked(prior._down(x, bits)), prior._checked(prior._up(x, bits)))
                         for x in exact]
            if all(hi-lo <= tol for lo, hi in intervals) or bits == budget["max_precision_bits"]:
                break
            bits = min(2 * bits, budget["max_precision_bits"])
        results = [dict(name=name, exact=truth, posterior=(lo, hi), tolerance_met=hi-lo <= tol)
                   for name, truth, (lo, hi) in zip(names, exact, intervals)]
        status = ("CERTIFIED_TOLERANCE_MET" if all(r["tolerance_met"] for r in results)
                  else "CERTIFIED_BUDGET_EXHAUSTED")

    return prior._strings(dict(
        schema="FFBBP_DEV60_BERNSTEIN_MOMENTS_V1", input_sha256=sha256(raw).hexdigest(),
        source_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
        inherited_sources=prior._implementation(), status=status,
        certificate_valid=bool(results), tolerance_met=status == "CERTIFIED_TOLERANCE_MET",
        target=dict(payload["target"]), strategy=payload["strategy"],
        evidence=evidence, results=results, cells=cells, split_domains=trace,
        accounting=dict(physical_cell_evaluations=calls, product_terms=products,
                        precision_bits=bits, bisection_steps_used=0),
        **prior._scope()))


def infer_cached(model, epochs, *, method, particles, candidates, seed, move,
                 max_evaluations=200000, max_draws=1000000):
    """Run the standard finite demo solver with a private transition cache.

    Only the canonical discrete demo is admitted. No external worlds, native
    workers, resumptions, alternate models or user-supplied kernels enter this
    path. The solver still samples every random choice and charges each draw.
    """
    from .advance_dynamic import demo_model, infer
    from .common import Refusal

    canonical = demo_model(continuous=False)
    if type(model) is not type(canonical) or model != canonical:
        raise Refusal("transition reuse requires the canonical discrete demo")
    # Bind methods to the fresh original model. Only its private copy receives
    # wrappers. No class, caller-owned model or frozen parameter is modified.
    # All arguments to these kernels come from the original sampler, not the
    # observation payload. Never cache RNG calls, evidence or posterior values.
    group = replace(canonical.group)
    caches = {}
    for name in ("population_kernel", "group_kernel", "influence_rows", "response",
                 "spatial_log_score", "validate_world"):
        cache = lru_cache(maxsize=2048)(getattr(canonical.group, name))
        caches[name] = cache
        object.__setattr__(group, name, cache)
    try:
        result = infer(replace(canonical, group=group), epochs, method=method,
                       particles=particles, candidates=candidates, seed=seed, move=move,
                       max_evaluations=max_evaluations, max_draws=max_draws)
        return result, {name: fn.cache_info()._asdict() for name, fn in caches.items()}
    finally:
        for cache in caches.values():
            cache.cache_clear()
