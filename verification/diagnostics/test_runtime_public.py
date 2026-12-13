"""Standard-library controls for the public entry point, outside the 192 solver tests."""
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch


ENTRY = Path(__file__).resolve().parents[2] / "runtime" / "ffbbp_build.py"
spec = importlib.util.spec_from_file_location("public_build", ENTRY)
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


class PublicInventory(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.entry = Path(tmp.name) / ENTRY.name
        self.entry.write_bytes(ENTRY.read_bytes())
        self.path = self.entry.with_name("PUBLIC_MANIFEST.json")
        self.manifest = dict(schema="FFBBP_PUBLIC_RUNTIME_SHA256_V1",
                             files={ENTRY.name: hashlib.sha256(self.entry.read_bytes()).hexdigest()})
        self.path.write_text(json.dumps(self.manifest))

    def command(self, name):
        return subprocess.run([sys.executable, "-I", "-B", str(self.entry), name],
                              text=True, capture_output=True, timeout=20)

    def test_denial_is_distinct_from_argument_or_inventory_errors(self):
        denial = self.command("require-release")
        self.assertEqual(denial.returncode, 2)
        self.assertTrue(denial.stderr.startswith("DENY_FULL_RELEASE."))
        self.assertEqual(denial.stdout, "")
        self.entry.with_name("unexpected").write_text("extra")
        refused = self.command("require-release")
        self.assertEqual(refused.returncode, 1)
        self.assertIn("unexpected files", refused.stderr)

    def test_schema_checked_before_inventory(self):
        for changed in ({"files": self.manifest["files"]}, dict(self.manifest, schema="future"),
                        dict(self.manifest, release_authorized=True)):
            with self.subTest(fields=list(changed)):
                self.path.write_text(json.dumps(changed))
                result = self.command("check")
                self.assertEqual(result.returncode, 1)
                self.assertIn("manifest schema", result.stderr)


class Programme(unittest.TestCase):
    def test_frozen_scope(self):
        status = build.status()
        self.assertEqual(status["open_requirements"], 74)
        self.assertEqual(status["independent_acceptances"], 0)
        self.assertEqual(status["public_test_count"], 192)
        self.assertFalse(status["full_private_build_verified"])

    def test_disposition_changes_refused(self):
        plan = build.read("programme")
        substituted = copy.deepcopy(plan)
        substituted["tasks"][0]["id"] = substituted["remaining"][0] = "F007"
        promoted = copy.deepcopy(plan)
        promoted["gates"]["E0"]["status"] = "PASS"
        accepted = copy.deepcopy(plan)
        accepted["math"]["M14"]["status"] = "PASS"
        for changed in (dict(plan, schema="future"), dict(plan, policy="other"),
                        dict(plan, independent_acceptances=False), dict(plan, task_count=74.0),
                        dict(plan, remaining=plan["remaining"] + ["B001"]), substituted,
                        promoted, accepted):
            with self.subTest(policy=changed["policy"]), patch.object(build, "read", return_value=changed):
                with self.assertRaisesRegex(ValueError, "programme disposition"):
                    build.status()

    def test_incomplete_or_misattributed_subtasks_refused(self):
        plan = build.read("programme")
        missing = copy.deepcopy(plan)
        missing["tasks"][0]["subtasks"].pop()
        duplicate = copy.deepcopy(plan)
        duplicate["tasks"][0]["subtasks"][0]["id"] = "B002.1"
        for changed in (dict(plan, subtask_count=369), missing, duplicate):
            with patch.object(build, "read", return_value=changed):
                with self.assertRaisesRegex(ValueError, "subtask inventory"):
                    build.status()


class PrivacyComparison(unittest.TestCase):
    def setUp(self):
        # Use JSON-only fixtures without importing the solver or NumPy on the inventory host.
        common = types.ModuleType("ffbbp.common")
        common.canonical = lambda data: json.dumps(
            data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
        self.enterContext(patch.dict(sys.modules, {"ffbbp.common": common}))
        self.actual = build.read("privacy_audit")
        self.enterContext(patch.object(build, "calculate", return_value=self.actual))

    def test_equal_record(self):
        host = build.privacy_on_host()
        self.assertIs(host["exact_privacy_replay"], True)
        with contextlib.redirect_stderr(io.StringIO()):
            exact = build.replay(["privacy_audit"])
        self.assertEqual(host["audit_sha256"], exact["canonical_sha256"]["privacy_audit"])

    def test_host_difference_does_not_change_exact_replay(self):
        for mount in ("READ_ONLY", "RW_MOUNT_ONLY_UNTESTED"):
            self.actual["preflight"]["local_mount"] = mount
            host = build.privacy_on_host()
            self.assertEqual(host["observed_mount"], mount)
            self.assertIs(host["exact_privacy_replay"], False)
            with contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaisesRegex(ValueError, "privacy_audit differs"):
                    build.replay(["privacy_audit"])

    def test_unknown_mount_and_other_differences_refused(self):
        self.actual["preflight"]["local_mount"] = "UNKNOWN"
        with self.assertRaisesRegex(ValueError, "unrecognized"):
            build.privacy_on_host()
        self.actual["preflight"]["local_mount"] = "READ_ONLY"
        self.actual["preflight"]["host_admitted"] = True
        with self.assertRaisesRegex(ValueError, "outside the host mount field"):
            build.privacy_on_host()


if __name__ == "__main__":
    unittest.main()
