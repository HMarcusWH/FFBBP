"""Deterministic exact witnesses for the DEV59 semantic crosswalk.

This is differential evidence, not a proof of Python or a replacement for Lean.
Every case uses independent Fraction arithmetic and an integer common-scale
translation matching the theorem statement. No external model is certified.
"""
from __future__ import annotations

import argparse
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
import json
from math import lcm
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "runtime/source"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ffbbp import dev54_finite_bounds as finite
from ffbbp import dev59_certified_inference as runtime
import dev59_mathematics as mathematics
import dev59_numerical as numerical


def require(condition, message):
    if not condition:
        raise ValueError(message)


def normalize(weights):
    total = sum(weights)
    require(total > 0, "nonpositive exact normalizer")
    return tuple(x / total for x in weights)


def tv(first, second):
    return sum(abs(x - y) for x, y in zip(first, second, strict=True)) / 2


def channel(law, kernel):
    return tuple(sum(law[i] * kernel[i][j] for i in range(len(law)))
                 for j in range(len(kernel[0])))


def plain(value):
    if type(value) is F:
        return str(value)
    if isinstance(value, dict):
        return {key: plain(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [plain(item) for item in value]
    return value


def likelihood_integer_witness(p, q, d, f, g, lower, upper):
    """Clear all rational denominators; compare the exact Lean statement formula."""
    D = lcm(*(x.denominator for x in (*p, *q, d)))
    C = lcm(*(x.denominator for x in (*f, *g, *lower, *upper)))
    pp, qq = (tuple(int(x * D) for x in law) for law in (p, q))
    ff, gg, ll, uu = (tuple(int(x * C) for x in values) for values in (f, g, lower, upper))
    t = int(d * D)
    prior_excess = sum(max(0, a-b) for a, b in zip(pp, qq, strict=True))
    require(sum(pp) == sum(qq) == D and prior_excess <= t, "integer prior witness differs")
    raw_p, raw_q = tuple(a*b for a, b in zip(pp, ff)), tuple(a*b for a, b in zip(qq, gg))
    plus = sum(b * max(0, u-g) for b, u, g in zip(qq, uu, gg))
    minus = sum(b * max(0, g-l) for b, g, l in zip(qq, gg, ll))
    budget = max(uu) * t + max(plus, minus)
    floor = max(D * min(ll), sum(b*l for b, l in zip(qq, ll)) - (max(ll)-min(ll))*t)
    ceiling = min(D * max(uu), sum(b*u for b, u in zip(qq, uu)) + (max(uu)-min(uu))*t)
    require(floor > 0 and sum(raw_q) > 0, "integer witness lacks certificate floor")
    require(floor <= sum(raw_p) <= ceiling, "integer evidence enclosure excluded target")
    positive = sum(max(0, a-b) for a, b in zip(raw_p, raw_q))
    negative = sum(max(0, b-a) for a, b in zip(raw_p, raw_q))
    require(max(positive, negative) <= budget, "integer signed surplus excluded target")
    actual = tv(normalize(tuple(F(x) for x in raw_p)), normalize(tuple(F(x) for x in raw_q)))
    overlap = F(max(positive, negative), max(sum(raw_p), sum(raw_q)))
    bound = min(F(1), F(budget, max(floor, sum(raw_q))))
    require(actual <= overlap <= bound, "max-normalizer bound excluded target")
    return {"bound": bound, "floor": F(floor, D*C), "ceiling": F(ceiling, D*C),
            "scale_prior": D, "scale_likelihood": C}


def campaign():
    digest = sha256()
    counts = {"square_transition_cases": 0, "rectangular_transition_cases": 0,
              "likelihood_target_cases": 0, "likelihood_floor_refusals": 0,
              "outward_rounding_cases": 0, "normalizer_scale_cases": 0}

    def record(kind, data):
        digest.update(mathematics.canonical({"kind": kind, "data": plain(data)}) + b"\n")

    points = tuple(F(i, 3) for i in range(4))
    kernels = tuple(((a, 1-a), (b, 1-b)) for a, b in product(points, repeat=2))
    for p0, q0, k, r in product(points, points, kernels, kernels):
        p, q = (p0, 1-p0), (q0, 1-q0)
        d = tv(p, q)
        coefficient = max(tv(x, y) for x in k for y in k)
        error = sum(q[i] * tv(k[i], r[i]) for i in range(2))
        bound = min(F(1), coefficient*d + error)
        result = finite.transition_bound(d, q, k, r)
        actual = tv(channel(p, k), channel(q, r))
        require(result["tv_upper"] == bound and result["approximate_law"] == channel(q, r)
                and actual <= bound, "square transition correspondence differs")
        counts["square_transition_cases"] += 1
        record("transition", (p, q, k, r, bound, actual))
    rows = ((F(1), F(0), F(0)), (F(0), F(1), F(0)), (F(0), F(0), F(1)),
            (F(1,3), F(1,3), F(1,3)))
    for p0, q0, a, b in product(points, points, rows, rows):
        p, q, k, r = (p0,1-p0), (q0,1-q0), (a,b), (b,a)
        bound = min(F(1), tv(a,b)*tv(p,q) + sum(q[i]*tv(k[i],r[i]) for i in range(2)))
        result = runtime._transition(tv(p,q), q, k, r)
        require(result["tv_upper"] == bound and tv(channel(p,k), channel(q,r)) <= bound,
                "rectangular transition correspondence differs")
        counts["rectangular_transition_cases"] += 1
        record("rectangular", (p,q,k,r,bound))
    boxes = (((F(1,4),F(1,2)), (F(1),F(2))),
             ((F(1,16),F(3)), (F(1,16),F(3))),
             ((F(0),F(1,32)), (F(1,3),F(2))))
    gvalues = tuple(product((F(1,4), F(1), F(3)), repeat=2))
    for p0,q0,g,(lower,upper) in product(points,points,gvalues,boxes):
        p,q = (p0,1-p0),(q0,1-q0)
        d=tv(p,q)
        floor=max(min(lower),sum(q[i]*lower[i] for i in range(2))-(max(lower)-min(lower))*d)
        if floor <= 0:
            try:
                finite.likelihood_bound(d,q,lower,upper,g)
            except finite.UnresolvedEvidence:
                counts["likelihood_floor_refusals"] += 1
                record("floor_refusal",(p,q,g,lower,upper))
            else:
                raise ValueError("a missing positive likelihood floor was admitted")
            continue
        result=finite.likelihood_bound(d,q,lower,upper,g)
        choices=[(lo,(lo+hi)/2,hi) for lo,hi in zip(lower,upper)]
        for f in product(*choices):
            witness=likelihood_integer_witness(p,q,d,f,g,lower,upper)
            require(result["tv_upper"] == witness["bound"] and
                    result["target_evidence_lower"] == witness["floor"] and
                    result["target_evidence_upper"] == witness["ceiling"],
                    "likelihood implementation and common-scale statement differ")
            require(result["approximate_law"] == normalize(tuple(q[i]*g[i] for i in range(2))),
                    "approximate normalized law differs")
            counts["likelihood_target_cases"] += 1
            record("likelihood",(p,q,d,f,g,lower,upper,witness))
    for den in range(1,33):
        for num in range(den+1):
            for bits in (16,32,64,256):
                value=F(num,den)
                rounded=runtime._up(value,bits)
                require(value <= rounded < value+F(1,1<<bits), "TV rounding decreased or overshot budget")
                counts["outward_rounding_cases"] += 1
                record("rounding",(value,bits,rounded))
    for scale in (F(1,10**40),F(101,103),F(10**40)):
        p,q=(F(1,3),F(2,3)),(F(1,2),F(1,2))
        lower,upper,g=(F(1,4),F(1,2)),(F(1),F(2)),(F(1,3),F(3,2))
        base=finite.likelihood_bound(tv(p,q),q,lower,upper,g)
        scaled=finite.likelihood_bound(tv(p,q),q,tuple(x*scale for x in lower),
                                       tuple(x*scale for x in upper),tuple(x*scale for x in g))
        require(base["tv_upper"] == scaled["tv_upper"] and
                base["approximate_law"] == scaled["approximate_law"],"common likelihood scaling changed result")
        counts["normalizer_scale_cases"] += 1
        record("scale",(scale,base["tv_upper"]))
    payload=numerical.history_fixture()
    report=runtime.finite_history_inference(payload)
    checked=numerical.verify_history(payload,report)
    histories=numerical.exact_history_witnesses(payload,report)
    record("mixed_history",(payload,report,checked,histories))
    source_paths=["runtime/source/ffbbp/dev54_finite_bounds.py",
                  "runtime/source/ffbbp/dev59_certified_inference.py",
                  "verification/diagnostics/dev59_math_correspondence.py",
                  "verification/diagnostics/dev59_numerical.py"]
    return {"schema":"FFBBP_DEV59_SEMANTIC_CORRESPONDENCE_V1", "status":"PASS_EXACT_WITNESSES",
            "candidate_source_map_sha256":mathematics.edition()[-1]["candidate_source_map_sha256"],
            "source_sha256":{p:sha256((ROOT/p).read_bytes()).hexdigest() for p in source_paths},
            "counts":counts, "mixed_history":histories, "transcript_sha256":digest.hexdigest(),
            "formal_python_equivalence":False,"independent_acceptance":False,
            "continuous_model_generalized":False,"release_authorized":False}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group()
    group.add_argument("--write",type=Path)
    group.add_argument("--check",type=Path)
    args=parser.parse_args()
    result=campaign()
    raw=json.dumps(result,indent=2,sort_keys=True).encode()+b"\n"
    if args.write:
        require(not args.write.exists(),"output must be unused")
        args.write.write_bytes(raw)
    if args.check:
        require(args.check.read_bytes()==raw,"saved semantic witness receipt differs")
    print(raw.decode(),end="")


if __name__ == "__main__":
    main()
