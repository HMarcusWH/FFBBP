"""Exact replay, separately versioned numerical tolerance and install gates."""
from __future__ import annotations

import copy
from fractions import Fraction as F
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dev59_portability as p


class PortabilityControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.receipt = p.collect()

    def test_two_fresh_processes_exactly_replay(self):
        self.assertEqual(len(self.receipt["probes"]), 2)
        self.assertTrue(self.receipt["fresh_process_comparison"]["exact_core_equal"])
        self.assertTrue(p.check(self.receipt)["valid"])
        self.assertFalse(self.receipt["independent_acceptance"])

    def test_exact_fraction_reference_handles_non_diagonal_system(self):
        a = [[F(3), F(1)], [F(1), F(2)]]
        self.assertEqual(p.exact_solve(a, [F(1), F(0)]), [F(2, 5), F(-1, 5)])
        with self.assertRaisesRegex(ValueError, "singular"):
            p.exact_solve([[1, 1], [1, 1]], [1, 1])

    def test_unavailable_native_does_not_inherit_numpy_pass(self):
        left = copy.deepcopy(self.receipt["probes"][0]["result"])
        right = copy.deepcopy(left)
        right["native"] = dict(contract=p.NATIVE_CONTRACT, status="NOT_EXECUTED", missing=["torch"],
                               default_admission_changed=False)
        comparison = p.compare(left, right)
        self.assertEqual(comparison["native"]["status"], "NOT_COMPARABLE")
        self.assertFalse(comparison["historical_acceptance_changed"])

    def test_numeric_tolerance_is_distinct_from_exact_hash(self):
        a = dict(contract=p.NUMERIC_CONTRACT, status="PASS", input_sha256="input", rational_reference_sha256="reference",
                 values=dict(solution=[float(1.).hex()], inverse=[[float(1.).hex()]]))
        a["exact_float_sha256"] = p.digest(a["values"])
        b = copy.deepcopy(a)
        b["values"]["solution"][0] = math.nextafter(1., 2.).hex()
        b["exact_float_sha256"] = p.digest(b["values"])
        comparison = p.compare_numeric(dict(numerical=a), dict(numerical=b))
        self.assertEqual(comparison["status"], "PASS")
        self.assertFalse(comparison["exact_hash_equal"])
        self.assertTrue(comparison["original_exact_verdict_preserved"])
        b["values"]["solution"][0] = float(1.1).hex()
        b["exact_float_sha256"] = p.digest(b["values"])
        self.assertEqual(p.compare_numeric(dict(numerical=a), dict(numerical=b))["status"], "FAIL")

    def test_cross_source_cannot_be_a_portability_pair(self):
        a = self.receipt["probes"][0]["result"]
        b = copy.deepcopy(a)
        b["source_sha256"]["ffbbp.dev59_budget"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "different runtime source"):
            p.compare(a, b)

    def test_receipt_mutations_do_not_promote_profiles_or_wheel(self):
        changes = [lambda r: r.__setitem__("release_authorized", True),
                   lambda r: r.__setitem__("historical_receipts_modified", True),
                   lambda r: r.__setitem__("exact_acceptance_replaced_by_tolerance", True),
                   lambda r: r["fresh_process_comparison"].__setitem__("exact_core_equal", False),
                   lambda r: r["probes"][0]["result"].__setitem__("exact_core_sha256", "0" * 64),
                   lambda r: r["probes"][0]["result"]["exact_core"]["finite_certificates"][0].__setitem__("logical_budget", 0),
                   lambda r: r.__setitem__("cold_install", dict(status="QUALIFIED")),
                   lambda r: r["required_profiles"].__setitem__("numpy", "optional")]
        for change in changes:
            bad = copy.deepcopy(self.receipt)
            change(bad)
            with self.assertRaises((ValueError, KeyError)):
                p.check(bad)

    def test_unexecuted_required_profile_must_be_reported_false(self):
        report = copy.deepcopy(self.receipt)
        for row in report["probes"]:
            row["result"]["native"] = dict(contract=p.NATIVE_CONTRACT, status="NOT_EXECUTED", missing=["torch"],
                                           default_admission_changed=False)
        report["fresh_process_comparison"] = p.compare(report["probes"][0]["result"], report["probes"][1]["result"])
        report["required_profiles"]["native"] = True
        report["required_profiles_executed"] = False
        self.assertTrue(p.check(report)["valid"])
        self.assertFalse(p.check(report)["required_profiles_executed"])
        report["required_profiles_executed"] = True
        with self.assertRaisesRegex(ValueError, "unexecuted required profile"):
            p.check(report)


if __name__ == "__main__":
    unittest.main()
