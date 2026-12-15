"""Public controls for the historical comparison. No private inputs needed."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

spec = spec_from_file_location("dev61_archive_replay", Path(__file__).with_name("replay.py"))
audit = module_from_spec(spec)
spec.loader.exec_module(audit)


class ArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.expected, cls.report = audit.public_check()
        cls.parent = dict.fromkeys(cls.expected, "passed")
        cls.current = cls.parent | dict.fromkeys(audit.DISPUTED, "failed")

    def test_public_snapshot(self):
        self.assertEqual(len(self.expected), 135)
        self.assertEqual(sum(name.startswith(audit.U01) for name in self.expected), 26)
        self.assertFalse(self.report["private_replay_executed"])
        self.assertFalse(self.report["release_authorized"])
        self.assertEqual(self.report["passes_transferred"], 0)
        self.assertEqual(self.report["matched_changed_missing"]["r91_parent"], [2874, 36, 1])
        self.assertEqual(self.report["saved_restored_comparison"]["counts"],
                         {"passed": 130, "failed": 4, "skipped": 1})
        self.assertEqual(set(self.report["saved_restored_comparison"]["disputed"]), {
            "7de0e81356f04669f6ce2c869348b0c6c84dd46752cb4b8e6d89be1629470641",
            "31ba4a535c7b1979880457047de1b12a844f9c935b4361d84557f7dd0725333f",
            "37676bd97f8ac9aae5523bc2d88fb37ba83d8fbd240da4b5565cd627a90c1096",
            "358c7d3088c7bbf32db95cc83bbc256294425743ffd02d814c0a0fce6211eadc",
        })

    def test_exact_or_predeclared_host_skip(self):
        self.assertEqual(audit.validate(self.parent, self.expected, True)["counts"], {"passed": 135})
        skipped = self.parent | {audit.HOST: "skipped"}
        self.assertEqual(audit.validate(skipped, self.expected, True)["counts"], {"passed": 134, "skipped": 1})
        self.assertEqual(audit.validate(self.current, self.expected, False)["counts"], {"passed": 131, "failed": 4})

    def test_counts_cannot_replace_identities(self):
        replaced = self.parent.copy()
        del replaced[audit.HOST]
        replaced["different"] = "passed"
        with self.assertRaisesRegex(ValueError, "identity"):
            audit.validate(replaced, self.expected, True)
        target = next(iter(audit.DISPUTED))
        swapped = self.current | {target: "passed", audit.HOST: "failed"}
        with self.assertRaisesRegex(ValueError, "disposition"):
            audit.validate(swapped, self.expected, False)

    def test_no_pass_transfer_or_unrelated_skip(self):
        for outcomes, parent in ((self.parent, False), (self.current, True),
                                 (self.parent | {next(iter(audit.DISPUTED)): "skipped"}, True)):
            with self.assertRaisesRegex(ValueError, "disposition"):
                audit.validate(outcomes, self.expected, parent)

    def test_skip_reason_is_checked(self):
        data = {"r93_differences_before": {}, "r93_differences_after": {}, "variant": "R93_EXACT_2918",
                "all_identities_accounted_for": True, "run": 109, "expected": 109,
                "original_source_hashes_checked_before_and_after": 2918,
                "identities": {audit.HOST.removeprefix(audit.LEGACY): {"outcome": "skipped", "reason": "other"}}}
        stub = subprocess.CompletedProcess([], 0, stdout=audit.baseline.canonical(data))
        with patch.object(audit, "run", return_value=stub), self.assertRaisesRegex(ValueError, "skip reason"):
            audit.legacy(Path("."), True)

    def test_partial_or_wrong_archives_never_execute(self):
        with patch.object(audit, "run") as child:
            with self.assertRaisesRegex(ValueError, "all five"):
                audit.replay({"r6": Path(__file__)})
            with self.assertRaisesRegex(ValueError, "incorrect original"):
                audit.replay(dict.fromkeys(audit.owners.ARCHIVES, Path(__file__)))
            child.assert_not_called()

    def test_source_change_rejected(self):
        with patch.object(audit.restored.current, "check_current", return_value={"source_sha256": "0"*64}):
            with self.assertRaisesRegex(ValueError, "source changed"):
                audit.public_check()


if __name__ == "__main__":
    unittest.main()
