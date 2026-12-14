"""Corruption controls for host observation accounting; no host pass is simulated.

Synthetic JUnit records below exercise only the checker. Real host execution
and raw results belong to dev58_host.py --measure/--qualify.
"""
from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dev58_host as host


def xml(outcome="skipped", identity=host.LEGACY_IDENTITY):
    classname, name = identity.split("::")
    tag = {"skipped": '<skipped message="unit fixture; no execution"/>',
           "failed": '<failure message="unit failure"/>', "error": '<error message="unit setup error"/>',
           "passed": ""}[outcome]
    return (f'<testsuites><testsuite tests="1" failures="{int(outcome == "failed")}" '
            f'errors="{int(outcome == "error")}" skipped="{int(outcome == "skipped")}">'
            f'<testcase classname="{classname}" name="{name}">{tag}</testcase>'
            '</testsuite></testsuites>').encode()


class HostIntegrity(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="dev58-host-integrity-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.folder = self.root / "case-00"
        self.folder.mkdir()
        self.source = {"unit_fixture.py": host.sha(b"not executed")}
        # These patches are confined to checker unit tests. They avoid running
        # the numerical generator merely to test record-accounting corruption.
        self.observation = b"unit observation fixture; not a host result\n"
        self.fixture_patch = patch.object(host, "OBSERVATIONS_SHA", host.sha(self.observation))
        self.fixture_patch.start()
        self.addCleanup(self.fixture_patch.stop)
        self.inventory_patch = patch.object(host, "inventory", return_value=self.source)
        self.inventory_patch.start()
        self.addCleanup(self.inventory_patch.stop)
        (self.root / "source-manifest.json").write_bytes(host.canonical(self.source))
        (self.root / "N29_OBSERVATIONS_ONLY.json").write_bytes(self.observation)
        (self.root / "host.json").write_bytes(b'{"unit_fixture":true}\n')
        (self.root / "fixture.log").write_bytes(b"not executed\n")
        (self.folder / "collection.json").write_bytes(host.canonical({"collection_errors": 0, "collected": [
            {"identity": host.LEGACY_IDENTITY, "nodeid": host.nodeid(host.LEGACY_IDENTITY)}]}))
        (self.folder / "imports.json").write_bytes(host.canonical({"all_from_source": True,
                                                                     "paths": {"ffbbp": "ffbbp/__init__.py"}}))
        (self.folder / "process.log").write_bytes(b"unit checker fixture; no process executed\n")
        (self.folder / "tests.xml").write_bytes(xml())
        observed = host.parse_junit(xml())
        self.record = {
            "schema": host.SCHEMA, "group": "legacy", "selected_identities": [host.LEGACY_IDENTITY],
            "source_sha256": host.sha(host.canonical(self.source)), "source_files": len(self.source),
            "runner_sha256": host.file_sha(Path(host.__file__)), "protocol_sha256": host.PROTOCOL_SHA,
            "fixture_sha256": host.OBSERVATIONS_SHA, "fixture_log_sha256": host.file_sha(self.root / "fixture.log"),
            "fixture_reproduction": {"returncode": 0, "timed_out": False,
                                     "descendant_cleanup_complete": True, "lingering_descendants_killed": 0},
            "mocked_launcher_identity": host.PUBLIC_IDENTITIES[6], "non_skipped_nonmock_observations": 0,
            "test_source_pins": host.TEST_PINS, "legacy_input_pins": host.LEGACY_PINS,
            "host_sha256": host.file_sha(self.root / "host.json"), "source_unchanged_observed": True,
            "complete_observation_ledger": True, "all_selected_passed": False,
            "counts": {"skipped": 1}, "cases": [{**observed,
                "historical_identity_sha256": host.sha(host.LEGACY_IDENTITY.encode()),
                "collection_complete": True,
                "execution": {"returncode": 0, "timed_out": False,
                              "descendant_cleanup_complete": True, "lingering_descendants_killed": 0},
                "artifact_directory": "case-00",
                "artifacts": {p.name: host.file_sha(p) for p in self.folder.iterdir()}}], **host.FLAGS,
        }

    def write(self):
        target = self.root / "report.json"
        target.write_bytes(host.canonical(self.record))
        return target

    def rebound(self, name, data):
        (self.folder / name).write_bytes(data)
        self.record["cases"][0]["artifacts"][name] = host.file_sha(self.folder / name)

    def test_exact_frozen_identity_plan_and_unmodified_tests(self):
        host.validate_inputs()
        self.assertEqual(len(host.PUBLIC_IDENTITIES), 10)
        self.assertEqual(len(set(host.ALL_IDENTITIES)), 11)
        self.assertEqual(len([s for s in host.ALL_IDENTITIES if ".test_n32_" in s]), 6)
        self.assertIn("test_fail_closed_unavailable_namespace_launcher", host.PUBLIC_IDENTITIES[6])

    def test_skipped_outcome_stays_skipped(self):
        checked = host.validate_report(self.write())
        self.assertFalse(checked["all_selected_passed"])
        self.assertEqual(checked["counts"], {"skipped": 1})

    def test_junit_all_four_outcomes_are_distinct(self):
        for outcome in ("passed", "failed", "error", "skipped"):
            with self.subTest(outcome=outcome):
                self.assertEqual(host.parse_junit(xml(outcome))["outcome"], outcome)

    def test_junit_entity_declaration_refused(self):
        with self.assertRaisesRegex(ValueError, "declarations"):
            host.parse_junit(b'<!DOCTYPE testsuites [<!ENTITY x "a">]>' + xml())

    def test_duplicate_junit_identity_refused(self):
        data = xml().replace(b"</testsuite>", b'<testcase classname="x" name="y"/></testsuite>')
        with self.assertRaisesRegex(ValueError, "exactly one"):
            host.parse_junit(data)

    def test_junit_summary_cannot_hide_failure(self):
        with self.assertRaisesRegex(ValueError, "count mismatch"):
            host.parse_junit(xml("failed").replace(b'failures="1"', b'failures="0"'))

    def test_nonpass_cannot_be_promoted(self):
        self.record["all_selected_passed"] = True
        with self.assertRaisesRegex(ValueError, "pass promotion"):
            host.validate_report(self.write())

    def test_independent_host_release_flags_cannot_be_promoted(self):
        for key in host.FLAGS:
            with self.subTest(flag=key):
                self.record[key] = True
                with self.assertRaisesRegex(ValueError, "claim promotion"):
                    host.validate_report(self.write())
                self.record[key] = False

    def test_raw_log_tampering_refused(self):
        (self.folder / "process.log").write_bytes(b"different\n")
        with self.assertRaisesRegex(ValueError, "raw artifact"):
            host.validate_report(self.write())

    def test_rebound_junit_failure_still_disagrees_with_skip_receipt(self):
        self.rebound("tests.xml", xml("failed"))
        with self.assertRaisesRegex(ValueError, "JUnit mismatch"):
            host.validate_report(self.write())

    def test_collection_cannot_substitute_another_case(self):
        self.rebound("collection.json", host.canonical({"collection_errors": 0, "collected": [
            {"identity": host.PUBLIC_IDENTITIES[0], "nodeid": host.nodeid(host.PUBLIC_IDENTITIES[0])}]}))
        with self.assertRaisesRegex(ValueError, "collection mismatch"):
            host.validate_report(self.write())

    def test_missing_import_provenance_refused(self):
        self.rebound("imports.json", host.canonical({"all_from_source": True, "paths": {"ffbbp": None}}))
        with self.assertRaisesRegex(ValueError, "import provenance"):
            host.validate_report(self.write())

    def test_different_current_source_refused(self):
        with patch.object(host, "inventory", return_value={"new.py": "a" * 64}):
            with self.assertRaisesRegex(ValueError, "different current source"):
                host.validate_report(self.write())

    def test_timeout_and_unreaped_descendant_not_complete(self):
        for key, value in (("timed_out", True), ("descendant_cleanup_complete", False),
                           ("lingering_descendants_killed", 1), ("returncode", 1)):
            with self.subTest(field=key):
                original = self.record["cases"][0]["execution"][key]
                self.record["cases"][0]["execution"][key] = value
                with self.assertRaisesRegex(ValueError, "process mismatch"):
                    host.validate_report(self.write())
                self.record["cases"][0]["execution"][key] = original

    def test_incomplete_or_duplicate_aggregate_refused(self):
        path = self.write()
        with self.assertRaisesRegex(ValueError, "all eleven"):
            host.combine([path], False)
        with self.assertRaisesRegex(ValueError, "duplicate host"):
            host.combine([path, path], False)

    def test_fixture_log_change_refused(self):
        (self.root / "fixture.log").write_bytes(b"different reproduction\n")
        with self.assertRaisesRegex(ValueError, "fixture log binding"):
            host.validate_report(self.write())


if __name__ == "__main__":
    unittest.main()
