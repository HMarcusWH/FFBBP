"""Research-only alternative TV calculation after a mixed-denominator refusal.

Reuse the same full-target messages and approximate retained paths, then
replace every retained atom floor by floor(2^b * lower_mass / upper_total)
divided by 2^b. This can only increase the sum of positive (Q-P) parts.
No approximation is made to Q. Never substitute this result for the outcome
of the original request.
"""
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path

from ffbbp import dev60_joint as engine


def common_normalizer(payload, *, beam_width):
    ref = engine.ref
    width = ref._integer(beam_width, 1, engine.MAX_BEAM, "beam_width")
    raw, lo, hi, q, stages = engine._specification(payload)
    bits = payload["precision_bits"]
    if (len(stages)+1)*width > engine.MAX_COORDINATES:
        raise engine.CertificationRefusal("requested path coordinate budget exceeded")
    zlo, _ = engine._messages(lo, stages, 1)
    zhi, _ = engine._messages(hi, stages, 2)
    if not 0 < zlo <= zhi:
        raise engine.CertificationRefusal("invalid global evidence endpoints")
    kept, _, expansions = engine._beam(lo, hi, q, stages, width)
    alphabet = [payload["states"]] + [s[0] for s in stages]
    paths, increments = [], []
    grid = F(1, 1 << bits)
    for indices, a, b, weight in kept:
        if not (0 <= a <= b <= zhi and weight > 0):
            raise engine.CertificationRefusal("invalid retained path")
        coarse = ref._checked(a/zhi)
        floor = ref._down(coarse, bits)
        if not 0 <= floor <= coarse < floor + grid:
            raise engine.CertificationRefusal("invalid outward rounding")
        increments.append(max(F(0), ref._checked(weight-floor)))
        paths.append({"labels": [states[i]["label"] for states, i in zip(alphabet, indices)],
                      "q": weight, "raw_lower": a, "dyadic_floor": floor})
    tv = ref._sum(increments)
    if ref._sum(p["q"] for p in paths) != 1 or not 0 <= tv <= 1:
        raise engine.CertificationRefusal("invalid probability accounting")
    return ref._strings({
        "method": "EXPERIMENTAL_COMMON_UPPER_NORMALIZER",
        "scope": "FINITE_LABELLED_PATHS_GIVEN_DECLARED_MARKOV_FACTORS",
        "input_sha256": sha256(raw).hexdigest(),
        "source_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "engine_sha256": sha256(Path(engine.__file__).read_bytes()).hexdigest(),
        "beam_width": width, "path_expansions": expansions, "paths": paths,
        "raw_total": [zlo, zhi], "bits": bits, "tv_upper": tv,
        "rounding_increase_upper": ref._checked(len(paths)*grid),
        "wheel_result_replaced": False, **ref._scope(),
    })
