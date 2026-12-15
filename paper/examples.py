"""Recompute the evidence rescaling and history truncation examples in §§22 and 26.

Use the installed research edition. All checks use exact fractions.
"""
from fractions import Fraction as F
from pathlib import Path
import os
import runpy
import sysconfig
from unittest.mock import patch

from ffbbp import dev59_certified_inference as poly
from ffbbp import dev61_bounds

ROOT = Path(__file__).resolve().parents[1]


def require(ok, label):
    if not ok:
        raise ValueError(label)


def constant_likelihood():
    # A uniform prior, constant observable and constant likelihood make
    # the original units of the evidence unambiguous after rescaling.
    for scale in (1, 3):
        report = poly.adaptive_polynomial_inference({
            "schema": poly.ADAPTIVE_SCHEMA,
            "target": {"model": "uniform", "observation": "constant"},
            "domain": [0, 1], "density": [1], "likelihood": [scale],
            "observables": [{"name": "constant", "coefficients": [5]}],
            "strategy": "uniform",
            "budget": {"max_cells": 1, "max_evaluations": 1, "max_depth": 0,
                       "initial_precision_bits": 8, "max_precision_bits": 8,
                       "bisection_steps": 8, "tolerance": "1/100"},
        })
        require(report["tolerance_met"], "constant example unresolved")
        row, = report["results"]
        require(list(map(F, row["posterior"])) == [5, 5], "posterior changed")
        require(list(map(F, row["evidence"])) == [scale, scale], "incorrect evidence scale")
        print(f"§22  likelihood {scale}   expectation 5   evidence {scale}")


def histories():
    # The independent test oracle enumerates paths and permutes returns.
    # It does not use the smoother's message or ranking calculations.
    site = sysconfig.get_path("purelib")
    require(Path(dev61_bounds.__file__).resolve().is_relative_to(Path(site).resolve()),
            "Use the installed wheel")
    with patch.dict(os.environ, FFBBP_DEV61_SOURCE=site):
        fixture = runpy.run_path(str(ROOT / "verification/dev61/tests/test_bounds.py"))
    request = fixture["case"]()
    weights = fixture["oracle"](request)
    total = sum(weights.values())
    require(total == F(1540033, 388800000) and len(weights) == 107, "full law")
    p = {k: v / total for k, v in weights.items()}
    early = sum(v for k, v in p.items() if k[0] == "early")
    require(early == F(355646, 1540033), "early clock posterior")
    print(f"§26  {len(p)} positive histories   evidence {total}   early clock {early}")
    for origins, width, n, expected in (
        (1, 1024, 16, F(4540805, 13860297)), (2, 1024, 51, F(579955, 4620099)),
        (16, 5, 5, F(503233, 1540033)), (16, 1024, 107, F(0)),
    ):
        result = dev61_bounds.association_smoothing(
            request, association_width=origins, beam_width=width)
        q = {fixture["path_key"](row): F(row["approximate_probability"])
             for row in result["paths"]}
        require(len(result["paths"]) == len(q) == n and q.keys() <= p.keys(), "path selection")
        retained = sum(p[x] for x in q)
        require(all(q[x] * retained == p[x] for x in q), "conditional law")
        tv = sum(abs(v - q.get(x, 0)) for x, v in p.items()) / 2
        require(tv == 1 - retained == F(result["joint_tv_upper"]) == expected, "TV mismatch")
        print(f"     origins {origins:2}   width {width:4}   kept {n:3}   TV {tv}")


if __name__ == "__main__":
    constant_likelihood()
    histories()
