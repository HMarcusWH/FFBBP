"""Exact finite checks and an optional standalone Lean candidate build."""

import argparse
from collections import Counter
from fractions import Fraction as F
import hashlib
from itertools import product
import json
from math import comb
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
# 51 Lean inputs and 3 build inputs from 5bc31d47b95be6350804ead655ca6bb9ccb3dc5f.
BASE = "94efc08057174dd7bcf14e45629f78afb41e4911f8ef7c8bb7724c2899924368"
CANDIDATE = "c12c251622c84254dd582722edc6b9821330bf3bb5aea896f599dde5f5089717"


def check_sources():
    paths = [ROOT / f for f in ("lean-toolchain", "lakefile.toml", "lake-manifest.json", "FFBBP.lean")]
    paths.extend((ROOT / "FFBBP").rglob("*.lean"))
    names = {}
    for path in paths:
        if path.resolve() != path or not path.is_file():
            raise ValueError(f"redirected or missing input {path.name}")
        names[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    digest = hashlib.sha256(json.dumps(names, sort_keys=True, separators=(",", ":")).encode())
    if len(names) != 54 or digest.hexdigest() != BASE:
        raise ValueError("the candidate requires the frozen 5bc31d4 inputs")
    path = HERE / "Extensions.lean.in"
    source = path.read_bytes()
    if path.is_symlink() or hashlib.sha256(source).hexdigest() != CANDIDATE:
        raise ValueError("candidate source identity")
    text = source.decode("utf-8")
    names = ["FFBBP.Extensions." + n for n in re.findall(r"^theorem (\w+)", text, re.M)]
    commands = re.findall(r"^#print axioms (\S+)$", text, re.M)
    if len(set(names)) != 20 or names != commands:
        raise ValueError("incomplete or unordered candidate inventory")
    expected = "".join(f"'{n}' does not depend on any axioms\n" for n in names).encode()
    report = HERE / "expected.txt"
    if report.is_symlink() or expected != report.read_bytes():
        raise ValueError("expected report must cover exactly the listed theorems")
    return source, expected


def compile_candidate(source, expected):
    # Keep temporary input in the generated build directory. No source under
    # the frozen FFBBP module tree is written and no .olean is requested.
    build = ROOT / ".lake"
    if not build.is_dir() or build.is_symlink():
        raise ValueError("run lake build FFBBP first")
    with tempfile.TemporaryDirectory(prefix="extensions-", dir=build) as temp:
        target = Path(temp) / "Extensions.lean"
        target.write_bytes(source)
        result = subprocess.run(
            ["lake", "env", "lean", "-DwarningAsError=true", str(target.relative_to(ROOT))],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False,
        )
        sys.stdout.buffer.write(result.stdout)
        sys.stdout.buffer.flush()
        result.check_returncode()
        if result.stdout != expected:
            raise ValueError("candidate Lean report differs from the empty-axiom inventory")


def normalize(weights):
    mass = sum(weights)
    if not mass or any(x < 0 for x in weights):
        raise ValueError("invalid mass")
    return tuple(F(x, mass) for x in weights)


def mean(values, weights):
    return sum(x * p for x, p in zip(values, weights, strict=True))


def variance(values, weights):
    mu = mean(values, weights)
    return sum(p * (x - mu) ** 2 for x, p in zip(values, weights, strict=True))


def tv(p, q):
    return sum(abs(a - b) for a, b in zip(p, q, strict=True)) / 2


def binomial(n, p):
    return tuple(comb(n, k) * p**k * (1 - p)**(n-k) for k in range(n + 1))


def constant_on_fibers(labels, values):
    return all(x != y or u == v for x, u in zip(labels, values, strict=True)
               for y, v in zip(labels, values, strict=True))


class ExactChecks(unittest.TestCase):
    def test_stationarity_nonconsecutive_and_repeated_times(self):
        def counts(times, shift):
            return Counter(tuple("0011"[(phase + shift + t) % 4] for t in times)
                           for phase in range(4))
        for times in product(range(7), repeat=3):
            for shift in (1, 2, 3, 4, 17):
                self.assertEqual(counts(times, shift), counts(times, 0))

    def test_two_horizons_and_separation(self):
        for size in (1, 2, 3):
            periodic = Counter(("0011" * 2)[s:s + size] for s in range(4))
            fair = Counter("".join(word) for word in product("01", repeat=size))
            if size < 3:
                self.assertEqual({k: F(v, 4) for k, v in periodic.items()},
                                 {k: F(v, 2**size) for k, v in fair.items()})
            else:
                self.assertEqual((F(periodic["000"], 4), F(fair["000"], 8)), (0, F(1, 8)))

    def test_equal_means(self):
        p, q = normalize((0, 2, 0)), normalize((1, 0, 1))
        self.assertEqual((mean(range(3), p), mean(range(3), q)), (1, 1))
        self.assertEqual((variance(range(3), p), variance(range(3), q), tv(p, q)), (0, 1, 1))

    def test_common_likelihood_odds_and_variance(self):
        for a, b, k in product(range(1, 6), repeat=3):
            p, q = normalize((a * k, b * k))
            self.assertEqual(p / q, F(a, b))
            self.assertEqual(variance((0, 10), (p, q)), 100 * p * q)
            if a == b:
                self.assertEqual(100 * p * q, 25)
        with self.assertRaises(ValueError):
            normalize((0, 0))

    def test_finite_centered_energy(self):
        for rows in product(range(4), repeat=4):
            m = sum(rows)
            if m:
                s = sum(x*w for x, w in enumerate(rows))
                t = sum(x*x*w for x, w in enumerate(rows))
                self.assertEqual(sum(w*(m*x-s)**2 for x, w in enumerate(rows)), m*(m*t-s*s))

    def test_empirical_tails(self):
        for p, n in product((F(0), F(1, 7), F(1, 2), F(2, 3), F(1)), range(1, 20)):
            law = binomial(n, p)
            values = tuple(F(k, n) for k in range(n+1))
            self.assertEqual(sum(law), 1)
            self.assertEqual(mean(values, law), p)
            self.assertEqual(variance(values, law), p*(1-p)/n)
            for e in (F(1, 7), F(1, 4), F(1, 2), F(3, 4)):
                tail = sum(w for x, w in zip(values, law, strict=True) if abs(x-p) >= e)
                self.assertLessEqual(tail*e*e, p*(1-p)/n)

    def test_identifiability_after_summary(self):
        for laws, summary in product(product(range(3), repeat=3), product(range(3), repeat=3)):
            encoded = tuple(summary[i] for i in laws)
            safe = all(constant_on_fibers(encoded, q) for q in product(range(3), repeat=3)
                       if constant_on_fibers(laws, q))
            self.assertEqual(safe, len(set(laws)) == len(set(encoded)))

    def test_sample_threshold(self):
        for epsilon, delta in product((F(1, 2), F(1, 4), F(1, 5)), (F(1, 2), F(1, 5))):
            threshold = F(1, 4) / (delta * epsilon**2)
            n = -(-threshold.numerator // threshold.denominator)
            self.assertTrue(n-1 < threshold <= n)
            for p in (F(0), F(1, 3), F(1, 2), F(1)):
                tail = sum(w for k, w in enumerate(binomial(n, p)) if abs(F(k, n)-p) >= epsilon)
                self.assertLessEqual(tail, delta)

    def test_two_point_obstruction(self):
        for n in range(1, 10):
            for e in (F(1, 8*n), F(1, 5), F(2, 5)):
                a, b = F(1, 2) - e, F(1, 2) + e
                p, q = binomial(n, a), binomial(n, b)
                overlap = sum(min(x, y) for x, y in zip(p, q, strict=True))
                self.assertEqual(overlap, 1 - tv(p, q))
                self.assertLessEqual(tv(p, q)**2, 1 - (1-4*e*e)**n)
                # The empirical proportion is one example of a common estimator.
                risks = [sum(w for k, w in enumerate(law) if abs(F(k, n)-theta) >= e)
                         for theta, law in ((a, p), (b, q))]
                self.assertGreaterEqual(sum(risks), overlap)

    def test_discarded_mass_transport(self):
        for raw in product(range(3), repeat=3):
            if not sum(raw):
                continue
            p = normalize(raw)
            for mask in product((0, 1), repeat=3):
                kept = [v*mask[i] for i, v in enumerate(raw)]
                if not sum(kept):
                    with self.assertRaises(ValueError):
                        normalize(kept)
                    continue
                q = normalize(kept)
                discarded = 1 - mean(mask, p)
                self.assertEqual(tv(p, q), discarded)
                for f in product((-2, 0, 3), repeat=3):
                    self.assertLessEqual(abs(mean(f, p)-mean(f, q)), (max(f)-min(f))*discarded)

    def test_weight_perturbation(self):
        choices = [x for x in product(range(3), repeat=3) if sum(x)]
        for a, b in product(choices, repeat=2):
            distance = sum(abs(x-y) for x, y in zip(a, b, strict=True))
            bound = F(distance + abs(sum(a)-sum(b)), 2 * max(sum(a), sum(b)))
            self.assertLessEqual(tv(normalize(a), normalize(b)), bound)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", action="store_true", help="also compile and audit the staged candidate")
    args = parser.parse_args()
    src, reports = check_sources()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(ExactChecks)
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        sys.exit(1)
    if args.lean:
        compile_candidate(src, reports)
    else:
        print("Source and expected reports matched. Lean compilation was not requested.")
