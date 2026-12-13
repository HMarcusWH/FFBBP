"""Public integrity controls for the separately measured DEV56 profiles."""
from collections import Counter
from hashlib import sha256
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dev56_profiles as profiles
import dev56_native as native


class Profiles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ledger = profiles.inputs()[1]
        cls.rows = {r["frozen_identity_sha256"]: r for r in cls.ledger}

    def test_public_receipt_recomputed(self):
        report = profiles.reconcile(profiles.SAVED)
        self.assertEqual((profiles.SAVED / "report.json").read_bytes(), profiles.sweep.canonical(report))
        self.assertEqual(report["modules"]["u06"]["counts"], {"passed": 23})
        self.assertEqual(report["modules"]["n17"]["counts"], {"passed": 19, "error": 5})
        self.assertEqual([self.rows[k]["reason_key"] for k in report["passed_sha256"]], ["TORCH_PROFILE"] * 2)
        moved, = report["owner_blocked_sha256"]
        self.assertEqual(self.rows[moved]["reason_key"], "N17_ORIGINAL_ABI")
        self.assertNotIn(moved, report["passed_sha256"])

    def test_refuse_changed_junit_even_if_rehashed(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "n17"
            shutil.copytree(profiles.SAVED / "n17", path)
            xml, = path.glob("*.xml")
            xml.write_bytes(xml.read_bytes().replace(b"original-source lock mismatch", b"unrelated error"))
            receipt = path / "receipt.json"
            data = json.loads(receipt.read_bytes())
            data["files"][xml.name] = sha256(xml.read_bytes()).hexdigest()
            receipt.write_bytes(profiles.sweep.canonical(data))
            with self.assertRaisesRegex(ValueError, "owner diagnosis"):
                profiles.validate("n17", path, self.ledger)

    def test_refuse_wrong_archive_member(self):
        with ZipFile(io.BytesIO(), "w") as archive:
            archive.writestr("data", b"sample")
            with self.assertRaisesRegex(ValueError, "unrecognized member"):
                native.read(archive, "data", "0" * 64)
            with self.assertRaisesRegex(ValueError, "unexpected archive member"):
                native.read(archive, "missing", "0" * 64)

    def test_native_module_receipts(self):
        raw = (profiles.SAVED / "native/report.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), "7861ef9ff5a1b028dfb74fa38604367da8dea4c7086898ddca3142bbada4c64d")
        data = json.loads(raw)
        self.assertEqual(data["runner_sha256"], native.file_digest(native.__file__))
        self.assertEqual(data["sweep_sha256"], profiles.sweep.RUNNER_SHA256)
        self.assertEqual(data["source_inventory_sha256"], profiles.MANIFEST)
        self.assertEqual(data["sweep_ledger_sha256"], profiles.LEDGER)
        self.assertEqual(data["image_protocol_sha256"], native.PROTOCOL)
        self.assertFalse(data["host_qualified"] or data["release_authorized"])
        lock = json.loads((profiles.sweep.SOURCE / "release/R02_DETECTOR_LOCK.json").read_bytes())
        expected = lock["host_versions"]
        self.assertEqual({name: data["packages"][name] for name in expected}, expected)
        regular = data["campaigns"]["native"]
        strict = data["campaigns"]["warnings_error"]
        for modules, expected_counts in ((regular, {"passed": 272}),
                                         (strict, {"passed": 227, "failed": 36, "error": 9})):
            counts = Counter(v for row in modules.values() for v in row["outcomes"].values())
            self.assertEqual(dict(counts), expected_counts)
        passed = native.selected(self.ledger, regular)
        strict_passed = native.selected(self.ledger, strict)
        self.assertEqual(strict_passed, data["warnings_error_passed_sha256"])
        self.assertEqual(len(strict_passed), 24)
        self.assertTrue(set(strict_passed) <= set(passed))
        for key, group, count in (("passed_sha256", "DEPENDENCY_PROFILE", 52),
                                  ("native_passed_sha256", "MISSING_ORIGINAL_INPUTS", 17)):
            self.assertEqual(data[key], [k for k in passed if self.rows[k]["classification"] == group])
            self.assertEqual(len(data[key]), count)
        self.assertEqual(len(passed), 69)

    def test_refuse_substituted_test_identity(self):
        modules = json.loads((profiles.SAVED / "native/report.json").read_bytes())["campaigns"]["native"]
        outcomes = modules[native.MODULES[0]]["outcomes"]
        outcomes["0" * 64] = outcomes.pop(next(iter(outcomes)))
        with self.assertRaisesRegex(ValueError, "inexact identity"):
            native.selected(self.ledger, modules)


if __name__ == "__main__":
    unittest.main()
