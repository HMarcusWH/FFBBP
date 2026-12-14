"""Controls for additions-only source admission and unmodified parent history."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dev58_source as subject


class SourceTests(unittest.TestCase):
    def test_exact_current_membership(self):
        result = subject.check_current()
        self.assertEqual(result["source_files"], 1691)
        self.assertTrue(result["existing_runtime_files_unchanged"])
        self.assertFalse(result["release_authorized"])

    def test_missing_extra_or_changed_old_source_refused(self):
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
                del modified["ffbbp/dev58_certified_inference.py"]
            with self.subTest(kind=kind), patch.object(subject.sweep, "inventory", return_value=modified), self.assertRaises(ValueError):
                subject.check_current()

    def test_added_source_change_needs_new_receipt(self):
        modified = dict(subject.current_inventory())
        modified["ffbbp/dev58_certified_inference.py"] = "0" * 64
        with patch.object(subject.sweep, "inventory", return_value=modified), self.assertRaisesRegex(ValueError, "recorded source"):
            subject.check_current()

    def test_parent_map_cannot_be_substituted(self):
        original = Path.read_bytes
        def altered(path):
            if path.name == "DEV57_SOURCE.json":
                return b"{}\n"
            return original(path)
        with patch.object(Path, "read_bytes", altered), self.assertRaisesRegex(ValueError, "DEV57 source map"):
            subject.check_current()


if __name__ == "__main__":
    unittest.main()
