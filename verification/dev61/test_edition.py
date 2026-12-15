"""Integrity checks for the checkout build entry point."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import edition


class Edition(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.work = Path(temporary.name)
        self.stage = self.work / "source"

    def test_derivation_and_frozen_tests(self):
        spec = edition.materialize(self.stage)
        self.assertFalse(spec["release_authorized"] or spec["independent_acceptance"])
        files = edition.inventory(self.stage)
        original = edition.inventory(edition.ROOT / "runtime/source")
        self.assertEqual(len(files), 1699)
        self.assertEqual(sha256(edition.canonical(files)).hexdigest(), spec["source_sha256"])
        self.assertEqual(files.keys() - original.keys(), spec["additions"].keys())
        previous = self.work / "dev60"
        edition.parent.materialize(previous, edition.parent.contract())
        before = edition.inventory(previous)
        self.assertEqual(spec["changed"], {p: {"before": sha, "after": files[p]}
                                           for p, sha in before.items() if sha != files[p]})
        self.assertEqual(spec["additions"], {p: files[p] for p in files.keys() - original.keys()})
        for path, digest in original.items():
            if path.startswith(("tests/", "tests_subset/")):
                self.assertEqual(files[path], digest)

    def test_refuse_mutated_manifest_without_partial_output(self):
        lock = json.loads(edition.LOCK.read_bytes())
        lock["source_sha256"] = "0" * 64
        path = self.work / "lock.json"
        path.write_bytes(edition.canonical(lock))
        with patch.object(edition, "LOCK", path), self.assertRaisesRegex(ValueError, "lock mismatch"):
            edition.materialize(self.stage)
        self.assertEqual([path], list(self.work.iterdir()))

    def test_refuse_existing_and_checkout_destinations(self):
        self.stage.mkdir()
        for path in (self.stage, edition.ROOT / "unwanted-stage"):
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, "outside the checkout"):
                edition.materialize(path)

    def test_refuse_unreviewed_paths_and_replacements(self):
        package = self.work / "ffbbp"
        package.mkdir()
        module = package / "other.py"
        module.write_bytes(b"")
        with self.assertRaisesRegex(ValueError, "Unexpected module"):
            edition.additions(self.work, {})
        module.rename(package / "dev61_other.py")
        with self.assertRaisesRegex(ValueError, "Unexpected module"):
            edition.additions(self.work, {"ffbbp/dev61_other.py": "prior"})


if __name__ == "__main__":
    unittest.main()
