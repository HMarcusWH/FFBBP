"""Public native-profile lineage, selection and authority refusal controls."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dev59_native as subject


class NativeAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.report = json.loads(subject.SAVED.read_bytes())

    def test_recorded_two_complete_campaigns(self):
        result = subject.validate(self.report)
        self.assertEqual(result["ordinary_passed"], 272)
        self.assertEqual(result["strict_passed"], 272)
        self.assertFalse(result["fresh_execution_in_check"])

    def test_default_or_unversioned_selection_refuses_before_filesystem(self):
        for profile in (None, "default", "FFBBP_DEV59_NATIVE_RESEARCH_V2", subject.previous.PROFILE):
            with self.subTest(profile=profile), self.assertRaises(ValueError):
                subject.admitted_locks(Path("/not-an-input"), Path("/not-an-output"), profile)

    def test_authority_cannot_expand(self):
        for key in ("default_runtime_admission", "host_qualified", "independent_acceptance",
                    "release_authorized", "universal_input_equivalence"):
            changed = copy.deepcopy(self.report)
            changed[key] = True
            with self.subTest(key=key), self.assertRaises(ValueError):
                subject.validate(changed)

    def test_missing_case_or_module_refuses(self):
        for change in ("case", "module", "failure"):
            report = copy.deepcopy(self.report)
            campaign = report["campaigns"]["explicit_profile_strict"]
            module = next(iter(campaign))
            if change == "module":
                del campaign[module]
            elif change == "case":
                campaign[module]["outcomes"].pop(next(iter(campaign[module]["outcomes"])))
            else:
                campaign[module]["outcomes"][next(iter(campaign[module]["outcomes"]))] = "skipped"
            with self.subTest(change=change), self.assertRaises(ValueError):
                subject.validate(report)

    def test_lock_or_asset_identity_changes_refuse(self):
        for key in ("parent_receipt_sha256", "source_inventory_sha256", "derived_source_inventory_sha256",
                    "fixture_inventory_sha256", "derived_fixture_inventory_sha256", "runner_sha256"):
            report = copy.deepcopy(self.report)
            report[key] = "0" * 64
            with self.subTest(key=key), self.assertRaises(ValueError):
                subject.validate(report)
        report = copy.deepcopy(self.report)
        report["admitted_lock_sha256"]["R02_DETECTOR_LOCK.json"] = "0" * 64
        with self.assertRaises(ValueError):
            subject.validate(report)

    def test_changed_numerical_trace_cannot_reuse_old_parity(self):
        report = copy.deepcopy(self.report)
        report["numerical_comparison"]["tracker"]["cases"][0]["output_sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            subject.validate(report)

    def test_optional_extension_refusals_remain_required(self):
        report = copy.deepcopy(self.report)
        report["compatibility_controls"]["optional_platform_exports_refused"] = 4
        with self.assertRaises(ValueError):
            subject.validate(report)


if __name__ == "__main__":
    unittest.main()
