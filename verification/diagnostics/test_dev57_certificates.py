"""Integrity tests for separately versioned numerical witness reissuance."""
import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dev57_certificates as campaign


class CertificateDerivationTests(unittest.TestCase):
    def test_only_complete_digest_literals_can_change(self):
        old, new = "a" * 64, "b" * 64
        source = ("# " + old + "\nLOCK={'source.py':'" + old + "'}\n"
                  "def result(x):\n    return x * 2 + 1\n").encode()
        derived, changed = campaign.derive(source, {old: new})
        self.assertIn(("# " + old).encode(), derived)
        self.assertIn(("'" + new + "'").encode(), derived)
        self.assertEqual(changed, {old: 1})
        self.assertEqual(campaign.normalized_ast(source), campaign.normalized_ast(derived))

    def test_nonbinding_literal_rewrite_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "non-SHA binding"):
            campaign.derive(b"THRESHOLD='1/100'\n", {"1/100": "b" * 64})

    def test_numerical_and_control_changes_remain_visible(self):
        self.assertNotEqual(campaign.normalized_ast(b"def f(x): return x / 2\n"),
                            campaign.normalized_ast(b"def f(x): return x / 3\n"))
        self.assertNotEqual(campaign.normalized_ast(b"assert status == 'PASS'\n"),
                            campaign.normalized_ast(b"assert status != 'PASS'\n"))

    def test_each_of_fifty_expected_causes_is_required(self):
        expected = campaign.expected_reasons()
        observed = {name: [reason] for name, reason in expected.items()}
        campaign.check_refusals(observed)
        self.assertEqual(len(expected), 50)
        for name in expected:
            altered = copy.deepcopy(observed)
            altered[name] = ["N16 independent original-source lock mismatch ffbbp/common.py"]
            with self.subTest(selector=name), self.assertRaises(ValueError):
                campaign.check_refusals(altered)

    def test_missing_and_ambiguous_refusals_do_not_pass(self):
        expected = {name: [reason] for name, reason in campaign.expected_reasons().items()}
        name = next(iter(expected))
        for value in ([], [expected[name][0], "another refusal"]):
            changed = copy.deepcopy(expected)
            changed[name] = value
            with self.assertRaisesRegex(ValueError, "missing or ambiguous"):
                campaign.check_refusals(changed)
        del expected[name]
        with self.assertRaisesRegex(ValueError, "census"):
            campaign.check_refusals(expected)

    def test_published_witness_chain_and_observations(self):
        result = campaign.check()
        self.assertEqual(result["derived_counterparts_passed"], 175)
        self.assertEqual(result["intended_rejection_reasons_checked"], 50)
        self.assertEqual(result["historical_ledger_additional_passes"], 0)
        self.assertFalse(result["independent_scientific_acceptance"])


if __name__ == "__main__":
    unittest.main()
