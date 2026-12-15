"""Refuse contradictory custody observations and campaign context promotion."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dev59_campaigns as subject


class CampaignControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with ZipFile(subject.ARCHIVE) as archive:
            cls.members = {name: json.loads(archive.read(name)) for name in archive.namelist()}
        cls.context = subject.source.check_current()
        rows, _, cls.frozen = subject.ledger.frozen()
        cls.expected = {row["frozen_identity_sha256"] for row in rows
                        if row["reason_key"] == "CUSTODY40_SEPARATE_CONTEXT"}
        cls.expected_gp = {row["frozen_identity_sha256"] for row in rows
                           if row["source_module"] == "tests/test_u06_gp_graph_contract.py"}

    def synthetic_gp_validation_fixture(self):
        """Old process metadata with current context, solely a validator fixture.

        This synthetic object is never exported and records no new test run.
        It must not be used to add saved GP pass credit.
        """
        record = deepcopy(self.frozen["u06.json"])
        record.update(self.context)
        record.update(schema="FFBBP_DEV59_U06_V1",
                      runner_sha256=subject.file_digest(subject.HERE / "dev59_source.py"))
        return record

    def assert_custody_refused(self, changes):
        record = deepcopy(self.members["custody.json"])
        record.update(changes)
        with self.assertRaises((ValueError, KeyError)):
            subject.validate_custody(record, self.expected, self.context)

    def test_retained_custody_observation_validates(self):
        observed = subject.validate_custody(self.members["custody.json"], self.expected, self.context)
        self.assertEqual(len(observed), 40)
        self.assertEqual(set(observed.values()), {"passed"})

    def test_nonzero_exit_and_incomplete_collection_refuse(self):
        for key, value in (("exit_code", 1), ("exit_code", False), ("collected", 0),
                           ("collected", True), ("executed", 39), ("executed", 40.0)):
            with self.subTest(key=key, value=value):
                self.assert_custody_refused({key: value})

    def test_original_test_fixture_and_identity_pins_cannot_change(self):
        for key, value in (("schema", "OTHER"), ("test_path", "tests/derived.py"),
                           ("test_sha256", "0" * 64), ("fixture_sha256", {}),
                           ("r8_identities_sha256", "0" * 64)):
            with self.subTest(key=key):
                self.assert_custody_refused({key: value})

    def test_warning_execution_and_postrun_conditions_are_required(self):
        for key, value in (("warnings", "ignore"), ("timeout_seconds", 1), ("command", []),
                           ("source_unchanged_after_tests", False), ("disposable_test_tree_removed", False),
                           ("receipt_valid", False), ("status", "FAIL")):
            with self.subTest(key=key):
                self.assert_custody_refused({key: value})

    def test_custody_scope_cannot_be_promoted(self):
        for key in ("source_sweep_overlay_count_changed", "original_8028_requalification",
                    "strict_guest_receipt", "host_qualification", "independent_acceptance", "release_authorized"):
            for value in (True, 0):
                with self.subTest(key=key, value=value):
                    self.assert_custody_refused({key: value})

    def test_missing_outcome_and_raw_evidence_bindings_refuse(self):
        outcomes = dict(self.members["custody.json"]["outcomes"])
        outcomes.pop(next(iter(outcomes)))
        evidence = dict(self.members["custody.json"]["evidence_sha256"])
        evidence.pop("pytest.log")
        for changes in ({"outcomes": outcomes}, {"counts": {"passed": 39}},
                        {"evidence_sha256": evidence}, {"raw_report_sha256": "unbound"}):
            self.assert_custody_refused(changes)

    def test_public_and_restored_context_fields_are_complete_and_exact(self):
        for name in ("public.json", "restored.json"):
            subject.validate_context(self.members[name], self.context)
            for key, value in self.context.items():
                changed = deepcopy(self.members[name])
                changed[key] = (not value if type(value) is bool else
                                value + 1 if type(value) is int else [] if type(value) is list else "changed")
                with self.subTest(member=name, key=key), self.assertRaises(ValueError):
                    subject.validate_context(changed, self.context)
                missing = deepcopy(self.members[name])
                del missing[key]
                with self.subTest(member=name, missing=key), self.assertRaises(ValueError):
                    subject.validate_context(missing, self.context)

    def test_custody_context_rejects_contradictory_optional_parent_fields(self):
        subject.validate_context(self.members["custody.json"], self.context, full_context=False)
        for key, value in (("parent_commit", "0" * 40), ("source_files", 0),
                           ("independent_acceptance", True), ("release_authorized", True)):
            changed = deepcopy(self.members["custody.json"])
            changed[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                subject.validate_context(changed, self.context, full_context=False)

    def test_reconciliation_cannot_credit_contradictory_custody_exit(self):
        changed = deepcopy(self.members)
        changed["custody.json"]["exit_code"] = 1
        with self.assertRaisesRegex(ValueError, "custody process or collection incomplete"):
            subject.reconcile(changed)

    def test_synthetic_optional_gp_fixture_matches_the_current_pinned_profile(self):
        reference = self.frozen["u06.json"]
        original_profile = json.loads((subject.HERE.parent / "evidence/DEV54_BACKENDS.json").read_bytes())["profile"]
        self.assertEqual(reference["profile"], original_profile)
        observed = subject.validate_gp(self.synthetic_gp_validation_fixture(), self.expected_gp,
                                       self.context, reference)
        self.assertEqual(len(observed), 23)
        self.assertEqual(set(observed.values()), {"passed"})

    def test_optional_gp_profile_and_native_comparison_mutations_refuse(self):
        for field in ("profile", "original_admission_comparison"):
            for value in (None, {}, {"unreviewed": True}):
                record = self.synthetic_gp_validation_fixture()
                record[field] = value
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    subject.validate_gp(record, self.expected_gp, self.context, self.frozen["u06.json"])
        for field, value in (("python", "3.11.0"), ("distributions", {}), ("machine", "aarch64"),
                             ("requirements_sha256", "0" * 64), ("wheels_sha256", "0" * 64),
                             ("independently_administered", 0), ("wheel_hashes_must_be_checked_at_install", False)):
            record = self.synthetic_gp_validation_fixture()
            record["profile"][field] = value
            with self.subTest(profile_field=field), self.assertRaises(ValueError):
                subject.validate_gp(record, self.expected_gp, self.context, self.frozen["u06.json"])
        record = self.synthetic_gp_validation_fixture()
        record["original_admission_comparison"]["xxhash"]["changed"] = False
        with self.assertRaises(ValueError):
            subject.validate_gp(record, self.expected_gp, self.context, self.frozen["u06.json"])

    def test_optional_gp_incomplete_or_unsuccessful_process_cannot_receive_credit(self):
        for field, value in (("returncode", 1), ("source_unchanged", False), ("timed_out", True),
                             ("receipt_valid", False), ("collection_errors", 1), ("collected", [])):
            record = self.synthetic_gp_validation_fixture()
            record["execution"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                subject.validate_gp(record, self.expected_gp, self.context, self.frozen["u06.json"])
        for value in ("failed", "skipped"):
            record = self.synthetic_gp_validation_fixture()
            execution = record["execution"]
            execution["outcomes"][next(iter(execution["outcomes"]))] = value
            execution["returncode"] = int(value == "failed")
            with self.subTest(outcome=value), self.assertRaisesRegex(ValueError, "incomplete U06 campaign"):
                subject.validate_gp(record, self.expected_gp, self.context, self.frozen["u06.json"])


if __name__ == "__main__":
    unittest.main()
