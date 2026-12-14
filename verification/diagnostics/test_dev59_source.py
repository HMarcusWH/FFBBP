"""Source membership, byte ownership and evidence refusal controls."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dev59_source as subject


class SourceTests(unittest.TestCase):
    def test_exact_current_membership(self):
        result = subject.check_current()
        self.assertEqual(result["source_files"], 1691 + len(subject.ADDED))
        self.assertTrue(result["existing_runtime_files_unchanged"])
        self.assertFalse(result["default_runtime_route_changed"])
        self.assertFalse(result["release_authorized"])

    def test_membership_and_historical_bytes_are_enforced(self):
        actual = subject.current_inventory()
        for kind in ("extra", "missing", "changed", "missing-new"):
            modified = dict(actual)
            if kind == "extra":
                modified["ffbbp/unreviewed.py"] = "0" * 64
            elif kind == "missing":
                del modified["ffbbp/common.py"]
            elif kind == "changed":
                modified["ffbbp/common.py"] = "0" * 64
            else:
                del modified[next(iter(subject.ADDED))]
            with self.subTest(kind=kind), patch.object(subject.sweep, "inventory", return_value=modified), self.assertRaises(ValueError):
                subject.check_current()

    def test_new_source_change_requires_new_receipt(self):
        modified = dict(subject.current_inventory())
        modified[next(iter(subject.ADDED))] = "0" * 64
        with patch.object(subject.sweep, "inventory", return_value=modified), self.assertRaisesRegex(ValueError, "recorded source"):
            subject.check_current()

    def test_parent_map_substitution_refused(self):
        original = Path.read_bytes
        def altered(path):
            return b"{}\n" if path.name == "DEV58_SOURCE.json" else original(path)
        with patch.object(Path, "read_bytes", altered), self.assertRaisesRegex(ValueError, "DEV58 source"):
            subject.check_current()


if __name__ == "__main__":
    unittest.main()
