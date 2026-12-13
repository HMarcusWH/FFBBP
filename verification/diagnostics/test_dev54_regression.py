"""Receipt integrity controls for the public current-source sweep."""
import hashlib
import os
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("dev54_regression", HERE / "dev54_regression.py")
sweep = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sweep)


def xml(cases, tests, failures=0, errors=0, skipped=0):
    return (f'<testsuites><testsuite tests="{tests}" failures="{failures}" errors="{errors}" skipped="{skipped}">{cases}</testsuite></testsuites>').encode()


class Receipts(unittest.TestCase):
    def test_exact_frozen_census_and_guest_selection(self):
        rows = sweep.historical()
        self.assertEqual(len(rows), 8028)
        strict = sweep.strict_identities()
        self.assertEqual(len(strict), 18)
        self.assertEqual(strict, {r["frozen_identity_sha256"] for r in rows if r["selection"] == "strict"})
        self.assertEqual(sum(sweep.module_path(r["test_identity"]) is not None for r in rows), 7879)

    def test_reject_duplicate_and_inconsistent_junit(self):
        case = '<testcase classname="tests.test_one" name="test_one"/>'
        with self.assertRaisesRegex(ValueError, "duplicate"):
            sweep.junit(xml(case + case, 2))
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            sweep.junit(xml(case, 2))

    def test_reject_ambiguous_junit(self):
        case = '<testcase classname="tests.test_one" name="test_one"><failure/><skipped/></testcase>'
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            sweep.junit(xml(case, 1, failures=1, skipped=1))

    def test_reject_nested_testcase_and_xml_declarations(self):
        case = '<testcase classname="tests.test_one" name="test_one"><properties><testcase/></properties></testcase>'
        with self.assertRaisesRegex(ValueError, "nested"):
            sweep.junit(xml(case, 1))
        with self.assertRaisesRegex(ValueError, "unsupported"):
            sweep.junit(b'<!DOCTYPE testsuite><testsuite/>')

    def test_unqualified_observation_does_not_count_as_current_pass(self):
        identity = "tests.test_one::test_one"
        rows = [{"test_identity": identity, "frozen_identity_sha256": sweep.sha(identity.encode()), "selection": "ordinary"}]
        run = {"outcomes": {identity: {"outcome": "passed", "detail": ""}}, "receipt_valid": False}
        with patch.object(sweep, "strict_identities", return_value=set()):
            covered, extra = sweep.coverage(rows, {"tests/test_one.py": run})
        self.assertEqual(covered[0]["current_outcome"], "unqualified_observation")
        self.assertEqual(covered[0]["observed_outcome"], "passed")
        self.assertEqual(extra, [])

    def test_new_identity_cannot_fill_historical_gap(self):
        rows = [{"test_identity": "tests.test_one::test_old", "frozen_identity_sha256": sweep.sha(b"tests.test_one::test_old"), "selection": "ordinary"}]
        run = {"outcomes": {"tests.test_one::test_new": {"outcome": "passed", "detail": ""}}, "receipt_valid": True}
        with patch.object(sweep, "strict_identities", return_value=set()):
            covered, extra = sweep.coverage(rows, {"tests/test_one.py": run})
        self.assertEqual(covered[0]["current_outcome"], "unobserved")
        self.assertEqual(len(extra), 1)

    def test_child_environment_keeps_only_declared_execution_and_fixture_keys(self):
        environment = {"PATH": "/bin", "OPENBLAS_CORETYPE": "Haswell", "R02_NATIVE_ROOT": "/fixture",
                       "GITHUB_TOKEN": "dummy-secret", "FFBBP_U04_TOKEN": "dummy-auth",
                       "HTTPS_PROXY": "dummy-proxy", "UNRELATED_SERVICE": "dummy-credential",
                       "PYTEST_ADDOPTS": "-k skip_everything", "PYTHONPATH": "/unexpected"}
        with patch.dict(os.environ, environment, clear=True):
            child = sweep.child_environment(Path("/source"), Path("/helper"), Path("/out/collection.json"))
        self.assertEqual(child["PATH"], "/bin")
        self.assertEqual(child["R02_NATIVE_ROOT"], "/fixture")
        self.assertEqual(child["OPENBLAS_CORETYPE"], "Haswell")
        self.assertEqual(child["D24BT_PHASE2_SOURCE_ROOT"], "/source")
        self.assertEqual(child["PYTHONPATH"], os.pathsep.join(("/source", "/helper")))
        self.assertTrue({"GITHUB_TOKEN", "FFBBP_U04_TOKEN", "HTTPS_PROXY", "UNRELATED_SERVICE", "PYTEST_ADDOPTS"}.isdisjoint(child))

    def test_refuse_source_symlinks(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "real.py").write_text("pass\n")
            (root / "alias.py").symlink_to(root / "real.py")
            with self.assertRaisesRegex(ValueError, "linked"):
                sweep.inventory(root)


class ActualSubprocess(unittest.TestCase):
    def run_fixture(self, content, timeout=30):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, out = root / "source", root / "out"
            (source / "tests").mkdir(parents=True)
            out.mkdir()
            (source / "tests/test_fixture.py").write_text(content)
            return sweep.run_module("tests/test_fixture.py", source, sweep.inventory(source), out, timeout, True)

    def test_passing_parameterized_identities_accounted(self):
        row = self.run_fixture('import pytest\n@pytest.mark.parametrize("x", [1,2])\ndef test_positive(x):\n assert x>0\n')
        self.assertTrue(row["all_passed"])
        self.assertEqual(len(row["outcomes"]), 2)
        self.assertTrue(row["receipt_valid"])

    def test_failed_and_skipped_tests_remain_nonpasses(self):
        row = self.run_fixture('import pytest\ndef test_fail():\n assert False\n@pytest.mark.skip(reason="missing input")\ndef test_skip():\n pass\n')
        self.assertTrue(row["complete"])
        self.assertFalse(row["all_passed"])
        self.assertEqual({r["outcome"] for r in row["outcomes"].values()}, {"failed", "skipped"})

    def test_collection_error_is_incomplete(self):
        row = self.run_fixture('raise ImportError("missing original manifest")\ndef test_never_run():\n pass\n')
        self.assertFalse(row["complete"])
        self.assertFalse(row["all_passed"])
        self.assertEqual(row["collection_errors"], 1)

    def test_timeout_remains_incomplete(self):
        row = self.run_fixture('import time\ndef test_long():\n time.sleep(20)\n', timeout=1)
        self.assertTrue(row["timed_out"])
        self.assertFalse(row["complete"])
        self.assertFalse(row["all_passed"])

    def test_source_mutation_invalidates_pass(self):
        row = self.run_fixture('from pathlib import Path\ndef test_modify_source():\n Path(__file__).write_text("# changed\\n")\n')
        self.assertEqual([r["outcome"] for r in row["outcomes"].values()], ["passed"])
        self.assertFalse(row["source_unchanged"])
        self.assertFalse(row["receipt_valid"])
        self.assertFalse(row["all_passed"])


if __name__ == "__main__":
    unittest.main()
