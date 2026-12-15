"""Public controls for DEV61. No private files, detector or Torch required."""
import hashlib
import os
import re
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import admission
import replay as runner


class NativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name).resolve()
        source = cls.root / "source"
        for name in (admission.ADAPTER, admission.CONFORMANCE, "ffbbp/__init__.py",
                     "ffbbp/common.py", "ffbbp/u08_mot_native.py", "release/FULL_BACKLOG_CANONICAL.json"):
            (source / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(admission.FROZEN / name, source / name)
        admission.apply(source)
        stage = Path(os.environ.get("FFBBP_DEV61_SOURCE", source))
        for name in (admission.ADAPTER, admission.CONFORMANCE):
            if (stage / name).read_bytes() != (source / name).read_bytes():
                raise AssertionError(f"candidate differs from tested DEV61 version: {name}")
        sys.path.insert(0, str(stage))
        cls.addClassCleanup(sys.path.remove, str(stage))
        from ffbbp import u08c_bytetrack, advance_conformance
        cls.subject = u08c_bytetrack
        cls.conformance = advance_conformance
        if not Path(cls.subject.__file__).samefile(stage / admission.ADAPTER):
            raise AssertionError("incorrect adapter import")
        cls.roots = {}
        for name in ("lap", "bbox", "thop", "bytetrack"):
            root = cls.root / name
            root.mkdir()
            cls.roots[name] = root
        cls.env = {f"U08C_{k.upper()}_ROOT": str(v) for k, v in cls.roots.items()}
        cls.env["U08C_NATIVE_PROCESS"] = "1"

    def test_staged_conformance_checks_new_adapter_digest(self):
        actual = hashlib.sha256(Path(self.subject.__file__).read_bytes()).hexdigest()
        self.assertNotEqual(actual, admission.ORIGINAL)
        self.assertEqual(self.conformance.PINS[admission.ADAPTER], actual)
        self.assertEqual(len(self.conformance.run()["tasks"]), 5)
        with patch.dict(self.conformance.PINS, {admission.ADAPTER: admission.ORIGINAL}):
            with self.assertRaisesRegex(self.subject.Refusal, "^changed conformance input$"):
                self.conformance.contracts()

    def test_exact_refusal_for_each_missing_and_empty_root(self):
        with patch.dict(os.environ, self.env):
            self.assertEqual(self.subject._native_roots(), self.roots)
            for name in self.roots:
                for value in (None, ""):
                    with self.subTest(root=name, value=value), patch.dict(os.environ):
                        key = f"U08C_{name.upper()}_ROOT"
                        if value is None:
                            del os.environ[key]
                        else:
                            os.environ[key] = value
                        with self.assertRaisesRegex(self.subject.Refusal, "^U08C_NATIVE_ENVIRONMENT_REQUIRED$"):
                            self.subject.admit_bytetrack(allow_native_research=True)
                self.assertEqual(self.subject._native_roots(), self.roots)

    def test_permission_and_dedicated_process_still_first(self):
        with patch.dict(os.environ):
            os.environ.pop("U08C_NATIVE_PROCESS", None)
            os.environ.pop("U08C_LAP_ROOT", None)
            with self.assertRaisesRegex(self.subject.Refusal, "^U08C_EXPLICIT_NATIVE_RESEARCH_ADMISSION$"):
                self.subject.admit_bytetrack()
            with self.assertRaisesRegex(self.subject.Refusal, "^U08C_DEDICATED_SEQUENTIAL_PROCESS_REQUIRED$"):
                self.subject.admit_bytetrack(allow_native_research=True)

    def test_valid_source_tree_and_substitution(self):
        root = self.root / "tree"
        root.mkdir()
        (root / "worker.py").write_bytes(b"pass\n")
        expected = {"worker.py": hashlib.sha256(b"pass\n").hexdigest()}
        self.assertEqual(self.subject.check_native_tree(root, expected), self.subject.digest(expected))
        (root / "worker.py").write_bytes(b"pass\npass\n")
        with self.assertRaisesRegex(self.subject.Refusal, "^U08C_DEPENDENCY_IDENTITY$"):
            self.subject.check_native_tree(root, expected)

    def test_immutable_sources(self):
        with self.assertRaisesRegex(ValueError, "new U08C build copy"):
            admission.apply(admission.FROZEN)
        for f, path in [(admission.revised_adapter, admission.ADAPTER),
                        (admission.revised_test, admission.TEST)]:
            raw = (admission.FROZEN / path).read_bytes()
            compile(f(raw), path, "exec")
            for changed in (raw + b"\n", f(raw)):
                with self.assertRaisesRegex(ValueError, "unrecognized U08C"):
                    f(changed)

    def test_relocated_stage_requires_fresh_metadata_and_matching_files(self):
        root = self.root / "stage"
        tracker = root / "tracker"
        tracker.mkdir(parents=True)
        receipt = tracker / "ENVIRONMENT.json"
        receipt.write_bytes(runner.tracker_metadata(self.root / "other"))
        with self.assertRaisesRegex(ValueError, "tracker environment differs"):
            runner.verify_inventory(root, "ordinary")
        receipt.write_bytes(runner.tracker_metadata(root))
        with self.assertRaisesRegex(ValueError, "native payload differs"):
            runner.verify_inventory(root, "ordinary")

    def test_private_host_explicit_selection(self):
        for name in (None, "default", runner.prior.PROFILE):
            args = runner.argparse.Namespace(assets_only=False, profile=name)
            with self.assertRaisesRegex(ValueError, "explicit native research profile"):
                runner.execute(args)

    def test_hashed_worker_inputs_match_both_indexes_and_original_profile(self):
        packages = {}
        for index in ("pypi", "torch"):
            lines = (HERE / f"requirements-{index}.txt").read_text().splitlines()
            for line in lines:
                if line.startswith("#"):
                    continue
                pin = re.fullmatch(r"([A-Za-z0-9._-]+)==([^ ]+) --hash=sha256:[a-f0-9]{64}", line)
                self.assertIsNotNone(pin, line)
                name, version = pin.groups()
                self.assertNotIn(name, packages)
                self.assertEqual(name in {"torch", "torchvision"}, index == "torch")
                packages[name] = version
        self.assertEqual(packages, runner.prior.parent()["packages"])

    def test_native_identity_sets_and_version_pins(self):
        receipt = runner.prior.parent()
        self.assertEqual(receipt["packages"]["torch"], "2.10.0+cpu")
        self.assertEqual(len(receipt["packages"]), 43)
        campaigns = receipt["campaigns"]
        self.assertEqual(set(campaigns), {"historical_dependencies", "compatibility_warnings_error"})
        for modules in campaigns.values():
            self.assertEqual(set(modules), set(runner.stage.MODULES))
            self.assertEqual(sum(len(m["outcomes"]) for m in modules.values()), 272)
            for m in modules.values():
                self.assertEqual(set(m["outcomes"].values()), {"passed"})


if __name__ == "__main__":
    unittest.main()
