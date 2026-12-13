"""Reject incompatible native receipts without needing private vendor assets."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dev57_native as native


class NativeReceiptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.receipt = json.loads(native.SAVED.read_bytes())

    def test_complete_native_receipt(self):
        self.assertEqual(native.validate(self.receipt), {
            "historical_dependencies": {"passed": 272},
            "compatibility_warnings_error": {"passed": 272},
        })

    def test_numeric_probe_selection_is_exact(self):
        comparison = self.receipt["numerical_comparison"]
        tracker = comparison["tracker"]["cases"]
        self.assertEqual(len(tracker), 9)
        self.assertEqual({(case["length"], case["tracks"]) for case in tracker},
                         {(length, tracks) for length in (1, 3, 5) for tracks in (0, 1, 2)})
        self.assertEqual(sum(case["rows"] for case in tracker), 27)
        detector = comparison["detector"]["cases"]
        self.assertEqual([case["name"] for case in detector],
                         ["chelsea.png", "coffee.png", "astronaut.png", "camera.png"])
        self.assertEqual([case["detections"] for case in detector], [1, 3, 1, 1])

    def test_changed_vendor_bytes_are_not_a_profile(self):
        changed = copy.deepcopy(self.receipt)
        changed["derivation"]["vendor_changes"][native.PLATFORM_MEMBER]["after"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "derivation"):
            native.validate(changed)

    def test_unrelated_source_edit_is_refused(self):
        changed = copy.deepcopy(self.receipt)
        changed["source_delta"].append("ffbbp/common.py")
        with self.assertRaisesRegex(ValueError, "source changes"):
            native.validate(changed)

    def test_missing_and_substituted_identities_are_refused(self):
        for substitute in (False, True):
            with self.subTest(substitute=substitute):
                changed = copy.deepcopy(self.receipt)
                results = changed["campaigns"]["compatibility_warnings_error"][native.historical.MODULES[0]]["outcomes"]
                removed = next(iter(results))
                del results[removed]
                if substitute:
                    results["0" * 64] = "passed"
                with self.assertRaisesRegex(ValueError, "identity coverage"):
                    native.validate(changed)

    def test_failed_or_skipped_execution_cannot_qualify(self):
        for outcome in ("failed", "error", "skipped"):
            with self.subTest(outcome=outcome):
                changed = copy.deepcopy(self.receipt)
                module = changed["campaigns"]["compatibility_warnings_error"][native.historical.MODULES[0]]
                module["outcomes"][next(iter(module["outcomes"]))] = outcome
                module["returncode"] = int(outcome != "skipped")
                with self.assertRaisesRegex(ValueError, "qualification incomplete"):
                    native.validate(changed)

    def test_failed_process_cannot_pass_by_outcome_labels(self):
        changed = copy.deepcopy(self.receipt)
        changed["campaigns"]["compatibility_warnings_error"][native.historical.MODULES[0]]["returncode"] = 1
        with self.assertRaisesRegex(ValueError, "unexpected outcomes"):
            native.validate(changed)

    def test_artifact_names_and_hashes_are_exact(self):
        for change in ("missing", "extra", "hash"):
            with self.subTest(change=change):
                changed = copy.deepcopy(self.receipt)
                files = changed["campaigns"]["compatibility_warnings_error"][native.historical.MODULES[0]]["files"]
                key = next(iter(files))
                if change == "missing":
                    del files[key]
                elif change == "extra":
                    files["unrelated.xml"] = "0" * 64
                else:
                    files[key] = "not-a-sha256"
                with self.assertRaisesRegex(ValueError, "artifact bindings"):
                    native.validate(changed)

    def test_numerical_transcript_substitution_is_refused(self):
        changed = copy.deepcopy(self.receipt)
        changed["numerical_comparison"]["detector"]["cases"][0]["raw_boxes_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "transcript mismatch"):
            native.validate(changed)

    def test_old_lock_refusal_is_required(self):
        changed = copy.deepcopy(self.receipt)
        del changed["compatibility_controls"]["refusals"]["historical_tracker_lock"]
        with self.assertRaisesRegex(ValueError, "compatibility controls"):
            native.validate(changed)

    def test_default_admission_or_release_promotion_is_refused(self):
        for flag in ("host_qualified", "independent_acceptance", "release_authorized", "default_runtime_admission"):
            with self.subTest(flag=flag):
                changed = copy.deepcopy(self.receipt)
                changed[flag] = True
                with self.assertRaisesRegex(ValueError, "authority"):
                    native.validate(changed)

    def test_host_inventory_does_not_claim_execution(self):
        changed = copy.deepcopy(self.receipt)
        changed["host_prerequisites"]["kernel_tests_executed"] = True
        with self.assertRaisesRegex(ValueError, "host promotion"):
            native.validate(changed)

    def test_patch_requires_exactly_one_expected_input(self):
        for data in (b"unrelated", b"old old"):
            with self.subTest(data=data):
                with self.assertRaisesRegex(ValueError, "patch input"):
                    native.patched_text(data, "old", "new")


if __name__ == "__main__":
    unittest.main()
