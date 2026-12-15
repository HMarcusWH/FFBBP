"""Adversarial tests for current-source certificate and refusal verification."""
from pathlib import Path
import json
import sys
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from certificates import replay


class CertificateReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base, cls.current = replay.inputs()
        with zipfile.ZipFile(replay.DATA / "DEV57_CERTIFICATES.zip") as archive:
            cls.xml = archive.read("observations/tests.xml")
            cls.observed = json.loads(archive.read("observations/refusals.json"))
            cls.saved = {name[7:]: archive.read(name) for name in archive.namelist()
                         if name.startswith("source/")}
            cls.saved.update({label + ".review.json": archive.read("reviews/" + label + ".json")
                              for label, *_ in replay.STEPS})
        cls.renewed = replay.projected_witnesses("3.12.16")

    def test_exact_inputs_include_newer_modules(self):
        self.assertEqual(self.current.keys() - self.base.keys(), replay.ADDITIONS)
        later = "ffbbp/dev59_budget.py"
        wrong = dict(self.current, **{later: "0" * 64})
        extraneous = dict(self.current, **{"unlisted.py": "0" * 64})
        for altered in (self.base, wrong, extraneous):
            with patch.object(replay.history, "inventory", return_value=altered):
                with self.assertRaisesRegex(ValueError, "checkout differs"):
                    replay.inputs()

    def test_original_profile_yields_original_bytes(self):
        self.assertEqual(replay.projected_witnesses("3.13.5"), self.saved)
        with self.assertRaisesRegex(ValueError, "unsupported Python"):
            replay.projected_witnesses("2.7.18")

    def test_interpreter_and_downstream_digests_are_bound(self):
        self.assertEqual(self.renewed.keys(), self.saved.keys())
        paths = {label: "evidence/" + cert for label, _, _, _, cert, _ in replay.STEPS}
        cert = {label: json.loads(self.renewed[path]) for label, path in paths.items()}
        self.assertEqual(cert["N17"]["binary64_runtime"]["python"], "3.12.16")
        for label in ("N15", "N16", "N23"):
            self.assertEqual(self.renewed[paths[label]], self.saved[paths[label]])
        for label, parent in (("N18", "N17"), ("N19", "N18")):
            path = paths[parent]
            field = "N17_parent_certificate_sha256" if label == "N18" else "parent_N18_certificate_sha256"
            self.assertEqual(cert[label][field], replay.sha(self.renewed[path]))
            self.assertNotEqual(cert[label][field], replay.sha(self.saved[path]))
        for path, data in self.renewed.items():
            if path.endswith(".py"):
                self.assertEqual(replay.original.normalized_ast((replay.SOURCE / path).read_bytes()),
                                 replay.original.normalized_ast(data))

    def test_exact_positive_and_negative_controls(self):
        self.assertEqual(replay.check_observations(self.xml, self.observed),
                         {"passed": 175, "owner_counterparts_passed": 35, "intended_refusals": 52})

    def test_every_mutation_must_reach_its_reason(self):
        for name in replay.original.expected_reasons() | replay.EXTRA_REASONS:
            observed = self.observed[name]
            for bad in ([], ["runtime/ABI identity mismatch"],
                        ["N16 independent original-source lock mismatch ffbbp/common.py"],
                        ["earlier refusal", *observed]):
                with self.subTest(selector=name, wrong=bad), self.assertRaises(ValueError):
                    replay.check_reasons({**self.observed, name: bad})

    def test_missing_duplicated_skipped_and_failed_cases(self):
        for change in ("drop", "duplicate", "skipped", "failure", "error"):
            root = ET.fromstring(self.xml)
            suite = root.find("testsuite")
            if change == "drop":
                suite.remove(suite[0])
            elif change == "duplicate":
                suite[1].attrib.update(suite[0].attrib)
            else:
                ET.SubElement(suite[0], change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                replay.check_observations(ET.tostring(root), self.observed)

    def test_require_dev61_rejects_relabelled_canonical_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out / "receipt.json").write_text('{"edition":"canonical"}')
            with self.assertRaisesRegex(ValueError, "expected a DEV61 replay"):
                replay.check(out, require_edition=True)

    def test_receipt_reconstruction_with_saved_observations(self):
        # Use the checked-in DEV57 fixtures to test the readback logic only.
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            for path, data in self.saved.items():
                target = (out / "overlay" if "/" in path else out) / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
            with zipfile.ZipFile(replay.DATA / "DEV57_CERTIFICATES.zip") as archive:
                for name in archive.namelist():
                    if name.startswith("observations/"):
                        target = Path(name).name.replace("producer.log", "produce.log")
                        (out / target).write_bytes(archive.read(name))
            (out / "pytest.log").write_bytes(b"fixture for receipt validation")
            profile = {"python": "3.13.5", "glibc": "glibc 2.41", "mpfr": "4.2.2"}
            binding = {"edition": "canonical", "lock_sha256": replay.SOURCE_SHA}
            report = replay.manifest(out, profile, self.saved, self.current, binding)
            self.assertEqual(report["edition"], "canonical")
            self.assertEqual(report["source_sha256"], replay.SOURCE_SHA)
            self.assertEqual(report["positive_arithmetic_reviews"], 7)
            self.assertEqual(report["historical_ledger_additional_passes"], 0)
            self.assertEqual(len(report["derived_files"]), 24)
            self.assertFalse(report["independent_acceptance"])
            (out / "N20.review.log").write_bytes((out / "N19.review.log").read_bytes())
            with self.assertRaisesRegex(ValueError, "invalid process record"):
                replay.manifest(out, profile, self.saved, self.current, binding)

    def test_refuse_runtime_and_review_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            for path, data in self.renewed.items():
                target = (out / "overlay" if "/" in path else out) / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
            code = out / "overlay/ffbbp/b017_native_population_n18.py"
            raw = code.read_bytes()
            code.write_bytes(raw + b"\n# changed\n")
            with self.assertRaisesRegex(ValueError, "programs or certificates"):
                replay.manifest(out, {}, self.renewed, self.current, {})
            code.write_bytes(raw)
            (out / "N15.review.json").write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "arithmetic review"):
                replay.manifest(out, {}, self.renewed, self.current, {})


if __name__ == "__main__":
    unittest.main()
