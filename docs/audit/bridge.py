"""One shared amplitude, two report origins. Compare exact Beta and Bernstein integrals."""
from fractions import Fraction as F
from math import factorial

from ffbbp.dev59_certified_inference import ADAPTIVE_SCHEMA
from ffbbp.dev60_performance import polynomial_moments


def require(ok, label):
    if not ok:
        raise ValueError(label)


def branch(history):
    k = history.count("O")
    beta = F(factorial(k) * factorial(2 - k), factorial(3))
    exact = F(3**k, 16) * beta
    # The first factor integrates to 3/8 for object and 1/8 for clutter.
    # Normalize it into a density and carry its scale into the second factor.
    first, second = history
    density, scale = ([0, 2], F(3, 8)) if first == "O" else ([2, -2], F(1, 8))
    likelihood = [0, F(3, 4)] if second == "O" else [F(1, 4), F(-1, 4)]
    report = polynomial_moments({
        "schema": ADAPTIVE_SCHEMA, "domain": [0, 1],
        "target": {"model": "shared amplitude", "observation": history},
        "density": density, "likelihood": [str(scale * x) for x in likelihood],
        "observables": [{"name": "amplitude", "coefficients": [0, 1]}],
        "strategy": "uniform",
        "budget": {"max_cells": 1, "max_evaluations": 1, "max_depth": 0,
                   "initial_precision_bits": 16, "max_precision_bits": 16,
                   "bisection_steps": 8, "tolerance": "1/10000"},
    })
    require(report["certificate_valid"] and report["tolerance_met"], history)
    require(F(report["evidence"]) == exact, history + " weight")
    moment, = report["results"]
    mean = F(k + 1, 4)
    require(F(moment["exact"]) == mean, history + " posterior mean")
    lo, hi = map(F, moment["posterior"])
    require(lo <= mean <= hi, history + " interval")
    return exact


def main():
    retained = {h: branch(h) for h in ("OO", "OC", "CO")}
    lower = sum(retained.values())
    upper = F(1, 16)  # CC is bounded by (1/4)^2 on a unit interval.
    ceiling = upper / (lower + upper)
    # Only the validation step integrates the omitted branch.
    weights = {**retained, "CC": branch("CC")}
    z = sum(weights.values())
    tv = sum(abs(weights[h] / z - retained.get(h, 0) / lower) for h in weights) / 2
    require(z == F(13, 48) and tv == F(1, 13) and ceiling == F(1, 5), "joint check")
    require(tv == weights["CC"] / z <= ceiling, "truncation")
    print("  ".join(f"{h} {w}" for h, w in weights.items()))
    print(f"Evidence {z}  TV {tv}  ceiling {ceiling}")


if __name__ == "__main__":
    main()
