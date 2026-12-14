"""Integrity and scope controls for the DEV58 N21--N23 renewal envelope."""
import copy
import json
from pathlib import Path
import sys
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dev58_certificates as campaign


class CertificateChainTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.originals = campaign.baseline()
        cls.report = json.loads((campaign.DATA / "DEV58_CERTIFICATES.json").read_bytes())
        with zipfile.ZipFile(campaign.DATA / "DEV58_CERTIFICATES.zip") as z:
            cls.members = {name: z.read(name) for name in z.namelist()}

    def check_rejected(self, change, reason):
        report = copy.deepcopy(self.report)
        change(report)
        with self.assertRaisesRegex(ValueError, reason):
            campaign.validate_report(report, self.members, self.originals)

    def test_published_chain_and_complete_observations(self):
        result = campaign.check()
        self.assertEqual(result["fresh_numerical_pairs_recorded"], 3)
        self.assertEqual(result["derived_tests_passed"], 66)
        self.assertEqual(result["intended_rejection_reasons_checked"], 23)
        self.assertFalse(result["full_numerical_recomputation_performed_by_this_check"])

    def test_inherited_evidence_cannot_be_relabelled_fresh(self):
        self.check_rejected(lambda x: x.update(inherited_certificates_reexecuted_in_DEV58=True),
                            "inherited computation relabelled")

    def test_fresh_native_output_requires_exact_frozen_case_agreement(self):
        old = json.loads(self.members["historical-native.json"])
        fresh = json.loads(self.members["source/" + campaign.NATIVE])
        campaign.check_native(fresh, old)
        first = next(iter(fresh["cases"].values()))
        first["native"]["posterior_live_binary64"] = 0.5
        with self.assertRaisesRegex(ValueError, "differs from the frozen"):
            campaign.check_native(fresh, old)

    def test_native_source_substitution_is_rejected(self):
        old = json.loads(self.members["historical-native.json"])
        fresh = json.loads(self.members["source/" + campaign.NATIVE])
        fresh["source_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "source identity drift"):
            campaign.check_native(fresh, old)

    def test_scope_and_historical_credit_cannot_be_promoted(self):
        for field in ("continuous_to_atomic_TV_certified", "independent_scientific_acceptance", "release_authorized"):
            with self.subTest(field=field):
                self.check_rejected(lambda x: x.update({field: True}), "unsupported scope promotion")
        self.check_rejected(lambda x: x.update(historical_ledger_additional_passes=49),
                            "unsupported scope promotion")

    def test_process_failure_cannot_be_hidden_by_passing_test_summary(self):
        self.check_rejected(lambda x: x["processes"][2].update(returncode=1),
                            "failed or invalid observed process")

    def test_wrong_early_refusal_never_satisfies_a_mathematical_negative_control(self):
        expected = campaign.expected_observations()
        campaign.validate_causes(expected)
        for key in expected:
            changed = copy.deepcopy(expected)
            changed[key] = ["N16 independent original-source lock mismatch ffbbp/common.py"]
            with self.subTest(selector=key), self.assertRaisesRegex(ValueError, "wrong or ambiguous"):
                campaign.validate_causes(changed)

    def test_missing_or_ambiguous_refusal_is_rejected(self):
        expected = campaign.expected_observations()
        key = next(iter(expected))
        for value in ([], [expected[key][0], "another cause"]):
            changed = copy.deepcopy(expected)
            changed[key] = value
            with self.assertRaisesRegex(ValueError, "wrong or ambiguous"):
                campaign.validate_causes(changed)
        del expected[key]
        with self.assertRaisesRegex(ValueError, "selector census"):
            campaign.validate_causes(expected)

    def test_producer_or_checker_bytes_cannot_be_replaced(self):
        changed = dict(self.members)
        name = "source/ffbbp/b017_native_d4_n22.py"
        changed[name] += b"\n# substituted implementation\n"
        report = copy.deepcopy(self.report)
        report["members"][name] = campaign.sha256(changed[name]).hexdigest()
        with self.assertRaisesRegex(ValueError, "undeclared numerical body change"):
            campaign.validate_report(report, changed, self.originals)

    def test_new_certificate_cannot_reference_the_old_review(self):
        self.check_rejected(lambda x: x["steps"][0].update(certificate_sha256="0" * 64),
                            "new certificate identity")


if __name__ == "__main__":
    unittest.main()
