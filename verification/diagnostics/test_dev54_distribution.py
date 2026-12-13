"""Controls for reproducible packaging and honest dependency evidence."""
import base64
import csv
from email.parser import Parser
import hashlib
import importlib.util
import io
import os
from pathlib import Path
import tarfile
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[2]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


pack = load("dev54_distribution", ROOT / "verification/diagnostics/dev54_distribution.py")
builder = load("runtime_wheel_build", ROOT / "runtime/source/wheel_build.py")


def make_wheel(path, members, *, corrupt=False, extra=False):
    rows = []
    for name, raw in members.items():
        digest = base64.urlsafe_b64encode(hashlib.sha256(raw).digest()).rstrip(b"=").decode()
        rows.append([name, "sha256=" + digest, str(len(raw))])
    record = "example-1.dist-info/RECORD"
    rows.append([record, "", ""])
    buf = io.StringIO(newline="")
    csv.writer(buf, lineterminator="\n").writerows(rows)
    with zipfile.ZipFile(path, "w") as archive:
        for name, raw in members.items():
            archive.writestr(name, raw + b"corrupt" if corrupt else raw)
        archive.writestr(record, buf.getvalue())
        if extra:
            archive.writestr("unlisted.py", b"extra")


class Packaging(unittest.TestCase):
    def test_sdist_reproducible_despite_mtime_and_mode_changes(self):
        from setuptools import Distribution
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, {}, clear=False):
            os.environ.pop("SOURCE_DATE_EPOCH", None)
            root = Path(temp)
            stage = root / "example-1"
            stage.mkdir()
            payload = stage / "data.txt"
            payload.write_text("same bytes\n")
            command = builder.RuntimeSdist(Distribution())
            first = Path(command.make_archive(root / "a", "gztar", root, stage.name)).read_bytes()
            os.utime(payload, (1797120000, 1797120000))
            payload.chmod(0o600)
            second = Path(command.make_archive(root / "b", "gztar", root, stage.name)).read_bytes()
            self.assertEqual(first, second)
            with tarfile.open(fileobj=io.BytesIO(first)) as archive:
                self.assertEqual({m.mtime for m in archive.getmembers()}, {315532800})
                self.assertTrue(all(m.uid == m.gid == 0 and not m.uname and not m.gname for m in archive.getmembers()))
                self.assertEqual(archive.extractfile("example-1/data.txt").read(), b"same bytes\n")

    def test_explicit_archive_epoch_and_environment_restoration(self):
        with patch.dict(os.environ, {"SOURCE_DATE_EPOCH": "1797120000"}):
            with self.assertRaises(RuntimeError):
                with builder.reproducible_epoch():
                    self.assertEqual(builder.archive_epoch(), 1797120000)
                    raise RuntimeError("failed build")
            self.assertEqual(os.environ["SOURCE_DATE_EPOCH"], "1797120000")

    def test_invalid_archive_epoch_refused(self):
        for value in ("-1", "1.5", "nan", "", "4294967296", "+1"):
            with self.subTest(value=value), patch.dict(os.environ, {"SOURCE_DATE_EPOCH": value}):
                with self.assertRaises(ValueError):
                    builder.archive_epoch()

    def test_source_links_refused(self):
        from setuptools import Distribution
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            stage = root / "example-1"
            stage.mkdir()
            (stage / "original").write_text("data")
            (stage / "alias").symlink_to(stage / "original")
            with self.assertRaisesRegex(ValueError, "linked"):
                builder.RuntimeSdist(Distribution()).make_archive(root / "archive", "gztar", root, stage.name)

    def test_wheel_record_membership_and_digests(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "test.whl"
            make_wheel(path, {"example.py": b"pass\n"})
            self.assertEqual(len(pack.wheel_members(path)), 2)
            make_wheel(path, {"example.py": b"pass\n"}, corrupt=True)
            with self.assertRaisesRegex(ValueError, "digest"):
                pack.wheel_members(path)
            make_wheel(path, {"example.py": b"pass\n"}, extra=True)
            with self.assertRaisesRegex(ValueError, "incomplete"):
                pack.wheel_members(path)

    def test_unpinned_or_conflicting_lock_refused(self):
        with tempfile.TemporaryDirectory() as temp:
            first, second = Path(temp) / "a.txt", Path(temp) / "b.txt"
            first.write_text("numpy>=2\n")
            with self.assertRaisesRegex(ValueError, "exact"):
                pack.lock_versions([first])
            first.write_text("typing_extensions==4.16.0\n")
            second.write_text("typing-extensions==4.15.0\n")
            with self.assertRaisesRegex(ValueError, "conflicting"):
                pack.lock_versions([first, second])
            second.write_text("typing-extensions==4.16.0 # matching spelling alias\n")
            self.assertEqual(pack.lock_versions([first, second]), {"typing-extensions": "4.16.0"})

    def test_source_payload_mismatch_prevents_sbom_binding(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            wheel = root / "wrong.whl"
            make_wheel(wheel, {"example.py": b"pass\n"})
            with patch.object(pack, "expected_payload", return_value={"example.py": "0" * 64}):
                with self.assertRaisesRegex(ValueError, "payload differs"):
                    pack.sbom(root, wheel, [], root)

    def test_installed_version_mismatch_is_not_attested(self):
        with self.assertRaisesRegex(ValueError, "differs from lock"):
            pack.installed_component("setuptools", "0.0.0")

    def test_wheel_dependency_metadata_must_match_source(self):
        project = {"name": "example", "version": "1", "requires-python": ">=3.11",
                   "dependencies": ["a>=1"], "optional-dependencies": {"verify": ["b>=2"]}}
        raw = 'Name: example\nVersion: 1\nRequires-Python: >=3.11\nProvides-Extra: verify\nRequires-Dist: a>=1\nRequires-Dist: b>=2; extra == "verify"\n'
        pack.verify_project_metadata(project, Parser().parsestr(raw))
        for changed in (raw.replace("a>=1", "a>=9"), raw.replace(">=3.11", ">=3.12"),
                        raw.replace("Provides-Extra: verify", "Provides-Extra: unlisted")):
            with self.subTest(changed=changed), self.assertRaisesRegex(ValueError, "differ"):
                pack.verify_project_metadata(project, Parser().parsestr(changed))

    def test_dependency_graph_closure_markers_and_extra_propagation(self):
        requirements = {"a": ["b>=1", "c==2; extra == 'feature'", "d; python_version < '3.0'"],
                        "b": [], "c": [], "d": []}
        project = {"dependencies": ["a[feature]>=1"]}
        with patch.object(pack.metadata, "distribution", side_effect=lambda name: SimpleNamespace(requires=requirements[name])):
            roots, edges, environment, extras = pack.dependency_graph(project, {"a": "1", "b": "1", "c": "2", "d": "1"})
        self.assertEqual(roots, {"a"})
        self.assertEqual(edges, {"a": {"b", "c"}, "b": set(), "c": set(), "d": set()})
        self.assertEqual(extras, {"a": ["feature"]})
        self.assertIn("python_version", environment)

    def test_dependency_graph_refuses_missing_and_conflicting_requirements(self):
        with patch.object(pack.metadata, "distribution", return_value=SimpleNamespace(requires=["b>=2"])):
            with self.assertRaisesRegex(ValueError, "omits an active"):
                pack.dependency_graph({"dependencies": ["a"]}, {"a": "1"})
            with self.assertRaisesRegex(ValueError, "violates metadata"):
                pack.dependency_graph({"dependencies": ["a"]}, {"a": "1", "b": "1"})
        with self.assertRaisesRegex(ValueError, "unknown"):
            pack.dependency_graph({"dependencies": []}, {}, ["unlisted"])

    def test_expected_payload_contains_only_declared_helpers(self):
        payload = pack.expected_payload(ROOT / "runtime/source")
        self.assertIn("ffbbp/_commands/advance_runtime.py", payload)
        self.assertIn("ffbbp/__init__.py", payload)
        self.assertIn("release/FULL_BACKLOG_CANONICAL.json", payload)
        self.assertNotIn("scripts/advance_programme.py", payload)
        self.assertFalse(any(name.startswith("tests/") for name in payload))


if __name__ == "__main__":
    unittest.main()
