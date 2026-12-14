"""Frozen synthetic evaluation of four-node Q2 and eligible half-cell weights.

Integer-Beta priors and positive polynomial likelihoods have exact rational
integrals. Node brackets and interval evaluations enclose the ideal Q2 rule.
Skew priors for which both nodes lie in one half are explicitly ineligible for
the proposed four-half-cell reweighting. No runtime rule is replaced.
"""
from __future__ import annotations

import argparse
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
import json
from math import comb, factorial, isqrt
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "runtime/source"))
from ffbbp.dev58_certified_inference import partition_bounds

PROTOCOL = ROOT / "verification/evidence/DEV58_QUADRATURE_PROTOCOL.json"
SAVED = ROOT / "verification/evidence/DEV58_QUADRATURE.json"
HALF = F(1, 2)


def canonical(value):
    return json.dumps(value, sort_keys=True, indent=2, allow_nan=False).encode() + b"\n"


def protocol():
    # Fixed before producing the first campaign result. These are synthetic
    # coverage choices, not a held-out sample or an external preregistration.
    return {
        "schema": "FFBBP_DEV58_POLYNOMIAL_SUITE_V1",
        "shapes": [[1, 1], [2, 2], [2, 3], [3, 2], [2, 5], [5, 2]],
        "events": ["x_upper", "y_upper", "both_upper"],
        "likelihoods": [
            {"id": "flat", "terms": [[1, [0, 0, 0, 0]]]},
            {"id": "x_up", "terms": [[1, [0, 0, 0, 0]], [9, [1, 0, 0, 0]]]},
            {"id": "y_up", "terms": [[1, [0, 0, 0, 0]], [9, [0, 0, 1, 0]]]},
            {"id": "x_down", "terms": [[1, [0, 0, 0, 0]], [9, [0, 1, 0, 0]]]},
            {"id": "y_down", "terms": [[1, [0, 0, 0, 0]], [9, [0, 0, 0, 1]]]},
            {"id": "joint_up", "terms": [[1, [0, 0, 0, 0]], [20, [1, 0, 1, 0]]]},
            {"id": "x_quartic", "terms": [[1, [0, 0, 0, 0]], [20, [4, 0, 0, 0]]]},
            {"id": "y_quartic", "terms": [[1, [0, 0, 0, 0]], [20, [0, 0, 4, 0]]]},
            {"id": "joint_quartic_up", "terms": [[1, [0, 0, 0, 0]], [20, [4, 0, 4, 0]]]},
            {"id": "joint_quartic_down", "terms": [[1, [0, 0, 0, 0]], [20, [0, 4, 0, 4]]]},
            {"id": "opposite_corners", "terms": [[1, [0, 0, 0, 0]], [20, [1, 0, 0, 1]], [20, [0, 1, 1, 0]]]},
            {"id": "rare_corner", "terms": [["1/1000000", [0, 0, 0, 0]], [1000, [4, 0, 4, 0]]]},
        ],
        "node_bisections": 48,
        "posterior_bisections": 48,
        "continuous_partition_cells": 4,
        "rule": "four original ideal-Q2 nodes; replace weights only when one node occupies each axis half",
        "eligibility": "certified node bracket strictly contained in its distinct half",
        "comparison": "disjoint absolute-error intervals; overlap is unresolved, never forced into a win",
        "domain": "independent integer-Beta priors, positive polynomial likelihood, half-cell indicator events",
        "external_preregistration": False,
        "default_rule_admission": False,
    }


def integral(shape, powers, left=F(0), right=F(1)):
    """Independent exact beta-polynomial integral by binomial expansion."""
    a, b = shape
    i, j = powers
    scale = F(factorial(a+b-1), factorial(a-1)*factorial(b-1))
    return scale * sum(F((-1)**k * comb(b+j-1, k), a+i+k)
                       * (right**(a+i+k) - left**(a+i+k)) for k in range(b+j))


def node_brackets(shape):
    # Enclose sqrt(1/3) using only integer arithmetic, independently of SciPy.
    scale = 1 << 192
    lower = isqrt(scale*scale // 3)
    assert 3*lower*lower <= scale*scale < 3*(lower+1)*(lower+1)
    root = F(lower, scale), F(lower+1, scale)
    us = ((1-root[1])/2, (1-root[0])/2), ((1+root[0])/2, (1+root[1])/2)
    result = []
    for u_lo, u_hi in us:
        left, right = F(0), F(1)
        for _ in range(48):
            mid = (left+right)/2
            cdf = integral(shape, (0, 0), right=mid)
            if cdf < u_lo:
                left = mid
            elif cdf > u_hi:
                right = mid
            else:
                raise ValueError("quantile cut not separated by exact CDF")
        result.append((left, right))
    return result


def likelihood_range(spec, x, y):
    lower = upper = F(0)
    for coefficient, (i, j, k, l) in spec["terms"]:
        c = F(coefficient)
        if c <= 0:
            raise ValueError("positive polynomial coefficient required")
        lower += c * x[0]**i * (1-x[1])**j * y[0]**k * (1-y[1])**l
        upper += c * x[1]**i * (1-x[0])**j * y[1]**k * (1-y[0])**l
    return lower, upper


def exact_integral(spec, xshape, yshape, event=None):
    xlo = HALF if event in ("x_upper", "both_upper") else F(0)
    ylo = HALF if event in ("y_upper", "both_upper") else F(0)
    return sum(F(c) * integral(xshape, (i, j), xlo) * integral(yshape, (k, l), ylo)
               for c, (i, j, k, l) in spec["terms"])


def flags(event, x_upper, y_upper):
    return int(x_upper if event == "x_upper" else y_upper if event == "y_upper" else x_upper and y_upper)


def distance(value, interval):
    lo, hi = interval
    return max(F(0), lo-value, value-hi), max(abs(lo-value), abs(hi-value))


def display(interval):
    return list(map(str, interval))


def campaign():
    raw = PROTOCOL.read_bytes()
    plan = json.loads(raw)
    if plan != protocol() or raw != canonical(plan):
        raise ValueError("frozen synthetic protocol changed")
    nodes = {tuple(s): node_brackets(s) for s in plan["shapes"]}
    halves = ((F(0), HALF), (HALF, F(1)))
    rows = []
    outcomes = Counter()
    for xs, ys in product(plan["shapes"], repeat=2):
        xnodes, ynodes = nodes[tuple(xs)], nodes[tuple(ys)]
        eligible = all(halves[i][0] < box[0] <= box[1] < halves[i][1]
                       for axis in (xnodes, ynodes) for i, box in enumerate(axis))
        mass = [(integral(xs, (0, 0), *x) * integral(ys, (0, 0), *y),) * 2
                for x, y in product(halves, repeat=2)]
        for spec in plan["likelihoods"]:
            z = exact_integral(spec, xs, ys)
            if z <= 0:
                raise ValueError("nonpositive exact evidence")
            cells = [likelihood_range(spec, x, y) for x, y in product(halves, repeat=2)]
            node_likes = [likelihood_range(spec, x, y) for x, y in product(xnodes, ynodes)]
            for event in plan["events"]:
                truth = exact_integral(spec, xs, ys, event) / z
                cell_event = [(flags(event, i, j),) * 2 for i, j in product((False, True), repeat=2)]
                node_event = []
                for x, y in product(xnodes, ynodes):
                    if any(lo <= HALF <= hi for lo, hi in (x, y)):
                        raise ValueError("node event label not separated")
                    node_event.append((flags(event, x[0] > HALF, y[0] > HALF),) * 2)
                enclosed = partition_bounds(mass, cells, cell_event)
                if not enclosed["evidence"][0] <= z <= enclosed["evidence"][1] or not enclosed["posterior"][0] <= truth <= enclosed["posterior"][1]:
                    raise ValueError("runtime partition bound missed exact integral")
                q2 = partition_bounds([(F(1, 4), F(1, 4))] * 4, node_likes, node_event)
                qerr = distance(truth, q2["posterior"])
                row = {"x_shape": xs, "y_shape": ys, "likelihood": spec["id"], "event": event,
                       "exact_evidence": str(z), "exact_posterior": str(truth),
                       "continuous_posterior": display(enclosed["posterior"]),
                       "q2_posterior": display(q2["posterior"]), "q2_absolute_error": display(qerr),
                       "half_cell_eligible": eligible}
                if eligible:
                    half = partition_bounds(mass, node_likes, node_event)
                    herr = distance(truth, half["posterior"])
                    outcome = ("HALF_CELL_BETTER" if herr[1] < qerr[0] else
                               "HALF_CELL_WORSE" if qerr[1] < herr[0] else
                               "IDENTICAL_RULE_INTERVALS" if half["posterior"] == q2["posterior"] else
                               "ERROR_INTERVALS_OVERLAP")
                    row.update(half_cell_posterior=display(half["posterior"]),
                               half_cell_absolute_error=display(herr))
                else:
                    outcome = "HALF_CELL_INELIGIBLE_NODE_PLACEMENT"
                row["outcome"] = outcome
                outcomes[outcome] += 1
                rows.append(row)
    if len(rows) != 1296:
        raise ValueError("synthetic case inventory changed")
    paths = [Path(__file__).resolve(), PROTOCOL,
             ROOT / "runtime/source/ffbbp/dev58_certified_inference.py",
             ROOT / "runtime/source/ffbbp/dev54_finite_bounds.py"]
    return {
        "schema": "FFBBP_DEV58_QUADRATURE_REPORT_V1", "protocol_sha256": sha256(raw).hexdigest(),
        "source_sha256": {p.relative_to(ROOT).as_posix(): sha256(p.read_bytes()).hexdigest() for p in paths},
        "scenario_count": 432, "event_comparisons": len(rows), "outcomes": dict(sorted(outcomes.items())),
        "results": rows, "truth": "EXACT_RATIONAL_POLYNOMIAL_INTEGRALS",
        "default_rule_admission": False, "continuous_to_atomic_tv_certified": False,
        "scientific_qualification": False, "release_authorized": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--freeze-protocol", action="store_true")
    group.add_argument("--run", type=Path)
    group.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.freeze_protocol:
        with PROTOCOL.open("xb") as stream:
            stream.write(canonical(protocol()))
        print(json.dumps({"protocol_sha256": sha256(PROTOCOL.read_bytes()).hexdigest(), "executed": False}))
        return
    report = campaign()
    if args.check:
        if SAVED.read_bytes() != canonical(report):
            raise ValueError("fresh synthetic campaign differs from saved result")
    else:
        with args.run.open("xb") as stream:
            stream.write(canonical(report))
    print(json.dumps({"event_comparisons": report["event_comparisons"], "outcomes": report["outcomes"],
                      "actual_fresh_execution": True, "default_rule_admission": False}, sort_keys=True))


if __name__ == "__main__":
    main()
