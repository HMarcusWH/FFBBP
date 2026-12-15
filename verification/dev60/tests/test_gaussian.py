"""Finite cell-history law of an unbounded Gaussian reset process.

The switch at zero determines the next Gaussian mean. Both unbounded
cells are retained. The test compares crude cell likelihood ranges with
separately integrated, trajectory-specific likelihood factors.
"""
from fractions import Fraction as F
from functools import lru_cache
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys
import unittest

D60 = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(D60.parents[1] / "runtime/source"), str(D60 / "gaussian")]
import ffbbp
ffbbp.__path__.insert(0, str(D60 / "runtime/ffbbp"))
from ffbbp.dev60_joint import INTERVAL_SCHEMA, joint_history_inference, CertificationRefusal
from common import common_normalizer
from alternate_scalar import phi_bounds, pdf_bounds, floor_dyadic


def grid(n):
    if n not in (1, 2):
        raise ValueError("supported cells have width 1 or 1/2")
    ends = [None] + [F(i, n) for i in range(-4*n, 4*n+1)] + [None]
    return list(zip(ends, ends[1:]))


def regime(cell):
    return -1 if cell[0] is None or cell[0] < 0 else 1


def likelihood(x):
    return F(1, 2) + x / 16


@lru_cache(maxsize=256)
def weights(mu, cell):
    a, b = cell
    left = (F(0), F(0)) if a is None else phi_bounds(a-mu)
    right = (F(1), F(1)) if b is None else phi_bounds(b-mu)
    k = (right[0]-left[1], right[1]-left[0])
    if not 0 < k[0] <= k[1] < 1:
        raise ArithmeticError("uncertain cell mass")
    lo = likelihood(a if a is not None else b)
    hi = likelihood(b if b is not None else a)
    if a is None or b is None:
        exact = (k[0]*lo, k[1]*hi)
    else:
        # ∫ x φ(x-μ) dx over [a,b] = μ K + φ(a-μ) - φ(b-μ).
        pa, pb = pdf_bounds(a-mu), pdf_bounds(b-mu)
        exact = (likelihood(F(mu))*k[0] + (pa[0]-pb[1])/16,
                 likelihood(F(mu))*k[1] + (pa[1]-pb[0])/16)
    return k, (lo, hi), exact


def request(cells):
    def row(mu):
        return [weights(mu, cell)[0] for cell in cells]

    def approximate(mu):
        # Exact stochastic row. Assign the small rounding remainder to
        # the last cell. This changes Q only.
        values = [floor_dyadic((a+b)/2) for a, b in row(mu)[:-1]]
        return list(map(str, [*values, 1-sum(values)]))

    labels = [{"label": str(i), "cardinality": 1} for i in range(len(cells))]
    means = [regime(c) for c in cells]
    kernel = {"states": labels, "approximate_kernel": [approximate(m) for m in means]}
    initial = {"approximate_weights": approximate(0)}
    obs = {"kind": "likelihood"}
    limits = [weights(0, cell)[1] for cell in cells]
    for i, key in enumerate(("target_lower", "target_upper")):
        kernel[key] = [[str(mass[i]) for mass in row(mu)] for mu in means]
        initial[key] = [str(mass[i]) for mass in row(0)]
        obs[key] = [str(v[i]) for v in limits]
    obs["approximate"] = [str((l+h)/2) for l, h in limits]
    return {"schema": INTERVAL_SCHEMA, "states": labels, "initial": initial,
            "target": {"model": "Gaussian-sign-reset", "history": "two-positive-reports"},
            "precision_bits": 128, "epochs": [
                {"name": str(t), "transition": kernel, "observation": obs, "prune": None,
                 "events": [{"name": "tails", "members": ["0", str(len(cells)-1)]}]}
                for t in (1, 2)]}


def direct(cells):
    result = {}
    for i, j, k in product(range(len(cells)), repeat=3):
        first = weights(0, cells[i])[0]
        second = weights(regime(cells[i]), cells[j])[2]
        third = weights(regime(cells[j]), cells[k])[2]
        result[(str(i), str(j), str(k))] = tuple(a*b*c for a, b, c in zip(first, second, third))
    return result


class GaussianTests(unittest.TestCase):
    def test_recovered_primitive(self):
        self.assertEqual(sha256((D60 / "gaussian/alternate_scalar.py").read_bytes()).hexdigest(),
                         "f55c1a27259cef6a7a8ba5663a40d2b0466ee73d0be77889f25e187a993d34bf")
        self.assertEqual(phi_bounds(0), (F(1, 2), F(1, 2)))
        for x in (3, 4, 5, 10):
            a, b = phi_bounds(-x)
            p, q = pdf_bounds(x)
            # Mills inequalities. Include outward quantization at 192 bits.
            self.assertGreaterEqual(a + F(1, 2**192), p*x/(1+x*x))
            self.assertLessEqual(b - F(1, 2**192), q/x)

    def test_gaussian_cell_intervals(self):
        for n in (1, 2):
            cells = grid(n)
            for mu in (-1, 0, 1):
                values = [weights(mu, cell) for cell in cells]
                self.assertLessEqual(sum(k[0] for k, _, _ in values), 1)
                self.assertGreaterEqual(sum(k[1] for k, _, _ in values), 1)
                for k, l, w in values:
                    self.assertLessEqual(k[0]*l[0], w[0])
                    self.assertGreaterEqual(k[1]*l[1], w[1])
                self.assertLess(values[0][0][1]+values[-1][0][1], F(14, 10000))

    def test_separate_common_normalizer(self):
        for n in (1, 2):
            cells = grid(n)
            exact = direct(cells)
            zlo, zhi = map(sum, zip(*exact.values()))
            r = common_normalizer(request(cells), beam_width=1024)
            self.assertFalse(r["wheel_result_replaced"])
            self.assertFalse(r["continuous_to_atomic_tv_certified"])
            self.assertEqual(len(r["paths"]), min(len(exact), 1024))
            den = F(r["raw_total"][1])
            self.assertTrue(0 < F(r["raw_total"][0]) <= zlo <= zhi <= den)
            coarse = precise = F(0)
            for record in r["paths"]:
                k = tuple(record["labels"])
                a, w, floor = map(F, (record["raw_lower"], record["q"], record["dyadic_floor"]))
                self.assertTrue(0 <= floor <= a/den <= exact[k][0]/zhi)
                self.assertEqual(floor, F((a*(1 << r["bits"])) // den, 1 << r["bits"]))
                coarse += max(F(0), w-a/den)
                precise += max(F(0), w-exact[k][0]/zhi)
            bound = F(r["tv_upper"])
            self.assertTrue(precise <= coarse <= bound <= coarse + F(r["rounding_increase_upper"]))
            print("Common-normalizer experiment", len(cells), "cells", len(r["paths"]),
                  "retained paths, TV upper (display)", float(bound))

    def test_fallback_refuses_invalid_evidence(self):
        req = request(grid(1))
        req["initial"]["target_lower"] = [0]*10
        with self.assertRaises(CertificationRefusal):
            common_normalizer(req, beam_width=1024)

    def test_complete_gaussian_cell_histories(self):
        for n in (1, 2):
            cells = grid(n)
            # Mixed atom denominators exceed the exact accumulation cap.
            # Preserve the wide-beam refusal before running a separate
            # bounded example at the same precision and on the same law.
            with self.assertRaisesRegex(CertificationRefusal, "4096 bits"):
                joint_history_inference(request(cells), beam_width=1024)
            r = joint_history_inference(request(cells), beam_width=6)
            self.assertFalse(r["continuous_to_atomic_tv_certified"])
            exact = direct(cells)
            self.assertEqual(len(exact), len(cells)**3)
            zlo, zhi = map(sum, zip(*exact.values()))
            self.assertGreater(zlo, 0)
            q = {tuple(p["labels"]): F(p["approximate_probability"]) for p in r["paths"]}
            tv_upper = sum(max(F(0), mass-exact[path][0]/zhi) for path, mass in q.items())
            self.assertLessEqual(tv_upper, F(r["joint_tv_upper"]))
            for index in (1, 2):
                tails = [v for k, v in exact.items() if k[index] in ("0", str(len(cells)-1))]
                a, b = map(sum, zip(*tails))
                lo, hi = map(F, r["smoothing"][index]["events"][0]["target_probability_interval"])
                self.assertTrue(lo <= a/zhi <= b/zlo <= hi)
            print("Gaussian cells", len(cells), "histories", len(exact), "beam", len(q),
                  "joint TV upper (display)", float(F(r["joint_tv_upper"])),
                  "reference upper (display)", float(tv_upper))



if __name__ == "__main__":
    unittest.main()
