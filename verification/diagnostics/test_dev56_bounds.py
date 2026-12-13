"""Conditional B017 posterior, four-node controls and exact receipt replay."""
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dev56_bounds as bounds


CASES = ("C06_B1_unavailable_unscheduled", "C08_B1_shift_minus025")


class InputTests(unittest.TestCase):
    def test_event_prior_from_all_partitions(self):
        # P(Y < 1/2)^2 = 81/512 for Beta(5/2,2). Test entirely in rationals.
        for n in bounds.LEVELS:
            cells = list(bounds.partition(n))
            self.assertEqual(len(cells), n*n)
            self.assertEqual(len({b for b, _, _ in cells}), n*n)
            lower = upper = F(0)
            for (_, (a, b)), (lo, hi), event in cells:
                self.assertLessEqual(lo, hi)
                self.assertGreater(lo, 0)
                if event:
                    self.assertGreaterEqual(a, F(1, 2))
                else:
                    self.assertLessEqual(b, F(1, 2))
                    lower += lo
                    upper += hi
            self.assertLessEqual(lower**2, F(81, 512))
            self.assertGreaterEqual(upper**2, F(81, 512))
            self.assertLess(upper-lower, F(1, 10**60))

    def test_unaligned_partition_and_unknown_field_refused(self):
        for n in (1, 3, 32, True, 2.0):
            with self.assertRaises(ValueError):
                list(bounds.partition(n))
        for field in (True, 0.0, 2):
            with self.assertRaises(ValueError):
                bounds.evaluate(CASES[0], field)

    def test_protocol_drift_refused(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "protocol.json"
            path.write_bytes(bounds.PROTOCOL.read_bytes() + b" ")
            with self.assertRaisesRegex(ValueError, "source bytes"):
                bounds.evaluate(CASES[0], 0, path)

    def test_node_membership_and_weight_refusals(self):
        _, model, _, _ = bounds.admitted_case(bounds.PROTOCOL, CASES[0])
        original = bounds.beta_quantiles(model, None, 0, 2)
        for changed in (original[:-1], original + original[:1],
                        original[:1] * 4, ((original[0][0], 0.2),) + original[1:]):
            with patch.object(bounds, "beta_quantiles", return_value=changed):
                with self.assertRaises(ValueError):
                    bounds.nodes(model)

    def test_false_evidence_and_posterior_refused(self):
        p = [(F(1, 2), F(1, 2))] * 2
        f = [(1, 1), (3, 3)]
        g = [(0, 0), (1, 1)]
        true = bounds.checked_bounds(p, f, g)
        for forged in (dict(true, evidence=(F(1), F(2))),
                       dict(true, posterior=(F(4, 5), F(1))),
                       dict(true, posterior=(F(0), F(2, 3)))):
            with patch.object(bounds, "posterior_bounds", return_value=forged):
                with self.assertRaises(ValueError):
                    bounds.checked_bounds(p, f, g)

    def test_absolute_error_intervals(self):
        self.assertEqual(bounds.distance((1, 2), (3, 5)), (1, 4))
        self.assertEqual(bounds.distance((3, 5), (1, 2)), (1, 4))
        self.assertEqual(bounds.distance((1, 4), (2, 3)), (0, 2))
        self.assertEqual(bounds.distance((1, 3), (3, 5)), (0, 4))


class ReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(bounds, "selected_epoch_likelihood",
                          wraps=bounds.selected_epoch_likelihood) as calls:
            cls.report = bounds.replay()
            cls.calls = calls.call_count

    def test_same_nodes_and_likelihoods(self):
        rows = self.report["results"]
        self.assertEqual([(r["case"], r["field"]) for r in rows],
                         list(product(CASES, (0, 1))))
        # Cases x fields x routes x nodes x sites x extents. No doubling for reweighting.
        self.assertEqual(self.calls, 2 * 2 * 2 * 4 * 2 * 2)
        for row in rows:
            for rule in row["rules"].values():
                self.assertEqual(set(rule["native_display"]), {"A", "B"})
                self.assertEqual(rule["native_display"]["A"], rule["native_display"]["B"])

    def test_strict_refinements_and_positive_floors(self):
        for row in self.report["results"]:
            steps = row["continuous"]
            self.assertEqual([s["cells"] for s in steps], [4, 16, 64, 256])
            for key in ("evidence", "posterior"):
                a, b = F(0), F(1)
                for step in steps:
                    lower, upper = map(F, step[key])
                    self.assertLess(a, lower)
                    self.assertLess(lower, upper)
                    self.assertLess(upper, b)
                    a, b = lower, upper

    def test_event_error_separation(self):
        for row in self.report["results"]:
            lo, hi = map(F, row["continuous"][-1]["posterior"])
            q2, half = row["rules"]["Q2"], row["rules"]["half_cell"]
            self.assertGreater(lo - F(q2["posterior"][1]), F(75, 1000))
            self.assertLess(F(half["posterior"][1]) - lo, F(28, 1000))
            self.assertLess(hi - F(half["posterior"][0]), F(28, 1000))
            self.assertGreater(F(q2["absolute_error"][0]), F(75, 1000))
            self.assertLess(F(half["absolute_error"][1]), F(28, 1000))

    def test_same_nodes_odds_identity(self):
        # Half-cell reweighting multiplies the Q2 event odds by the Beta prior odds.
        # Independent direct formula, using a rational outer interval for the CDF.
        below, above = F(3977475644, 10**10), F(3977475645, 10**10)
        self.assertLess(below**2, F(81, 512))
        self.assertGreater(above**2, F(81, 512))

        def update(q, low_mass):
            return q * (1-low_mass) / (q * (1-low_mass) + (1-q)*low_mass)

        for row in self.report["results"]:
            rules = row["rules"]
            lo, hi = map(F, rules["Q2"]["posterior"])
            a, b = map(F, rules["half_cell"]["posterior"])
            self.assertLessEqual(update(lo, above), a)
            self.assertGreaterEqual(update(hi, below), b)

    def test_replay_bytes_and_scope(self):
        self.assertIs(self.report["conditional_on_source_envelopes"], True)
        self.assertIs(self.report["continuous_to_atomic_tv_certified"], False)
        self.assertIs(self.report["scientific_qualification"], False)
        self.assertEqual(self.report["programme_release"], "DENY_FULL_RELEASE")
        receipt = bounds.ROOT / "verification/evidence/DEV56_BOUNDS.json"
        actual = json.dumps(self.report, allow_nan=False, sort_keys=True, indent=2) + "\n"
        self.assertEqual(receipt.read_bytes(), actual.encode("utf-8"))


if __name__ == "__main__":
    unittest.main()
