"""Integrity checks for the staged research distribution. No network required."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import candidate as c


class DistributionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_exact_frozen_contract(self):
        spec = c.contract()
        self.assertEqual(c.LOCK.read_bytes(), c.canonical(spec))
        self.assertEqual(spec["source_files"], 1693 + len(spec["additions"]))
        self.assertFalse(spec["release_authorized"] or spec["independent_acceptance"])

    def test_stored_package_evidence(self):
        evidence = c.HERE / "evidence"
        local = json.loads((evidence / "candidate.json").read_bytes())
        self.assertEqual(local["source"], json.loads(c.LOCK.read_bytes()))
        self.assertEqual(local["runner_sha256"], c.digest(c.HERE / "candidate.py"))
        self.assertEqual(local["archive_checker_sha256"], c.digest(c.HERE / "archive_review.py"))
        self.assertEqual(local["build"]["runner_sha256"], c.digest(Path(c.dist.__file__)))
        for key in ("independent_acceptance", "release_authorized", "redistribution_approved"):
            self.assertIs(local[key], False)
        for name in ("installed", "installed-witnesses", "sbom.cdx", "notices", "profiles",
                     "archive-review", "schema-validation"):
            file = evidence / (name + ".json")
            self.assertEqual(c.digest(file), local["records"][file.name])
        installed = json.loads((evidence / "installed.json").read_bytes())
        self.assertEqual(installed["wheel_sha256"], local["build"]["wheel_sha256"])
        self.assertEqual(installed["wheel_sha256"], local["sbom"]["wheel_sha256"])
        self.assertEqual(installed["version"], c.VERSION)
        self.assertTrue(installed["checkpoint_parity"])
        sbom = json.loads((evidence / "sbom.cdx.json").read_bytes())
        validation = json.loads((evidence / "schema-validation.json").read_bytes())
        self.assertTrue(validation["validated"])
        self.assertEqual(validation["sbom_sha256"], c.digest(evidence / "sbom.cdx.json"))
        self.assertEqual(validation["schema_sha256"], c.dist.SCHEMA_PINS)
        self.assertEqual(len(sbom["components"]), local["sbom"]["components"])
        self.assertEqual(sum(len(x["dependsOn"]) for x in sbom["dependencies"]),
                         local["sbom"]["dependency_edges"])

    def test_source_is_derived_without_modifying_any_existing_runtime_logic(self):
        stage = self.root / "staged"
        spec = c.contract()
        c.materialize(stage, spec)
        expected = c.inventory(c.SOURCE)
        actual = c.inventory(stage)
        self.assertEqual(actual.keys(), expected.keys() | spec["additions"].keys())
        self.assertEqual({name for name, old in expected.items() if old != actual[name]},
                         {"ffbbp/__init__.py", "pyproject.toml"})
        for name in c.VERSION_FILES:
            raw = (stage / name).read_bytes().replace(c.VERSION.encode(), c.PARENT_VERSION.encode())
            self.assertEqual(raw, (c.SOURCE / name).read_bytes())

    def test_unreviewed_manifest_fails_before_copy(self):
        with self.assertRaisesRegex(ValueError, "frozen source contract"):
            c.materialize(self.root / "staged", {"release_authorized": True})
        self.assertFalse((self.root / "staged").exists())

    def test_ambiguous_version_patch_refused(self):
        for raw in (b"", c.PARENT_VERSION.encode() * 2):
            with self.assertRaisesRegex(ValueError, "version marker"):
                c.version_bytes(raw)

    def test_staged_inputs_cannot_mask_existing_modules_or_add_unrelated_data(self):
        target = self.root / "ffbbp"
        target.mkdir()
        for file in ("__init__.py", "dev59_budget.py", "dev60_model.bin", "dev60.zip"):
            (target / file).write_bytes(b"")
            with self.assertRaisesRegex(ValueError, "unexpected overlay"):
                c.overlay_files(self.root)
            (target / file).unlink()

    def test_linked_source_refused(self):
        (self.root / "ffbbp").mkdir()
        (self.root / "ffbbp/dev60_alias.py").symlink_to(c.LOCK)
        with self.assertRaisesRegex(ValueError, "linked source"):
            c.overlay_files(self.root)

    def test_native_lock_cannot_be_flattened_into_verify(self):
        native = c.native_profile(c.NATIVE)
        verify = c.dist.lock_versions([c.BUILD, c.REPLAY, c.EXTENDED])
        self.assertEqual(len(native), 40)
        self.assertEqual(native["torch"]["tags"], ["cp312-cp312-manylinux_2_28_x86_64"])
        self.assertEqual({n for n, row in native.items() if n in verify and verify[n] != row["version"]},
                         {"pluggy", "iniconfig"})

    def test_unpinned_duplicate_mutable_or_mismatched_requirements_are_refused(self):
        path = self.root / "native"
        suffix = " --hash=sha256:" + "5" * 64 + "\n"
        for content in ("numpy==1.0", "numpy>=1.0" + suffix, ("numpy==1.0" + suffix) * 2,
                        "torch @ https://example.invalid/other-1.0-py3-none-any.whl" + suffix):
            path.write_text(content)
            with self.assertRaises(ValueError):
                c.native_profile(path)

    def test_missing_extra_or_duplicate_wheel_refused(self):
        wanted = {"a": "2"}
        with self.assertRaisesRegex(ValueError, "incomplete wheelhouse"):
            c.check_wheelhouse(self.root, wanted)
        valid = self.root / "a-2-py3-none-any.whl"
        valid.write_bytes(b"sample")
        self.assertEqual(c.check_wheelhouse(self.root, wanted)["a"]["sha256"], c.sha(b"sample"))
        with self.assertRaisesRegex(ValueError, "unmatched dependency"):
            c.check_wheelhouse(self.root, {"a": "3"})
        (self.root / "a-2-py2-none-any.whl").touch()
        with self.assertRaisesRegex(ValueError, "unmatched dependency"):
            c.check_wheelhouse(self.root, wanted)

    def test_optional_imports_are_visible_even_inside_guarded_functions(self):
        file = self.root / "example.whl"
        with ZipFile(file, "w") as archive:
            archive.writestr("ffbbp/example.py",
                             "from . import sibling\nimport sys\ndef f():\n    import torch, numpy\n")
        self.assertEqual(c.surface(file), {"torch": [["ffbbp/example.py", 4]],
                                           "numpy": [["ffbbp/example.py", 4]]})


if __name__ == "__main__":
    unittest.main()
