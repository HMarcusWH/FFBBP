"""Standard-library tests. Set FFBBP_ARCHIVES to include the six real hosted captures."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import stat
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zipfile

spec = importlib.util.spec_from_file_location("check_batch12_47", Path(__file__).with_name("check_batch12_47.py"))
kit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kit)


class Inputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta, cls.ledger, cls.trees, cls.ordered, cls.original = kit.inputs()

    def test_exact_pins(self):
        self.assertEqual(len(self.trees["strict"]), 281)
        self.assertEqual(len(self.trees["analytical"]), 275)
        self.assertEqual(len(kit.reports(b"".join(self.ordered))), 1102)

    def test_changed_tree_digest(self):
        with self.assertRaisesRegex(ValueError, "listing digest"):
            kit.frozen(dict(self.meta["strict"], ls_tree_sha256="0" * 64))

    def test_edition_preserves_all_original_bytes(self):
        edition = self.trees["strict"][kit.EDITION].decode()
        baseline = kit.frozen(kit.RC1)
        kit.verify_edition(edition, baseline)
        original = baseline["README.md"]
        baseline["README.md"] = bytes([original[0] ^ 1]) + original[1:]
        with self.assertRaisesRegex(ValueError, "RC1 member README"):
            kit.verify_edition(edition, baseline)

    def test_toolchain_pair(self):
        compiler = f"Lean (version 4.35.0, x86_64-unknown-linux-gnu, commit {kit.COMPILER}, Release)\n".encode()
        lake = b"Lake version 5.0.0-src+eb6cafb (Lean version 4.35.0)\n"
        kit.check_toolchain(compiler, lake)
        for bad in [b"", b"error: " + compiler, compiler.replace(b"4.35.0", b"4.35.01")]:
            with self.assertRaisesRegex(ValueError, "compiler identity"):
                kit.check_toolchain(bad, lake)
        with self.assertRaisesRegex(ValueError, "Lake identity"):
            kit.check_toolchain(compiler, lake.replace(b"eb6cafb", b"0000000"))

    def test_build_must_finish_successfully(self):
        ok = b"Build completed successfully (210 jobs).\n"
        kit.check_build(ok, "strict")
        for data in (b"", ok + ok, b"error: broken\n" + ok, ok + b"Build failed\n",
                     b"Build completed successfully (0 jobs).\n"):
            with self.assertRaisesRegex(ValueError, "build log"):
                kit.check_build(data, "strict")

    def test_unexpected_analytical_diagnostic(self):
        record = {"source": "Example.lean", "reports": [{"declaration": "X", "axioms": []}]}
        data = b"'X' does not depend on any axioms\n"
        kit.original_output(record, data)
        with self.assertRaisesRegex(ValueError, "unexpected analytical"):
            kit.original_output(record, data + b"error: invalid input\n")

    def test_substituted_primitive_log(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work) / "strict"
            kit.materialize(root, self.trees["strict"])
            logs = {"lean-smoke.log": b"".join(self.ordered),
                    "integrated-extension-report.txt": b"".join(self.ordered[1:]),
                    "int-primitive-audit.log": b"altered"}
            with self.assertRaisesRegex(ValueError, "primitive diagnostic"):
                kit.strict_replay(root, logs, self.ordered, self.ledger)

    def test_real_dependency_checkout(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            pkg = root / ".lake/packages/sample"
            pkg.mkdir(parents=True)
            def git(*args):
                return subprocess.check_output(["git", *args], cwd=pkg).decode().strip()
            git("init", "-q")
            source = pkg / "Example.lean"
            source.write_text("def exampleValue := 1\n")
            git("add", "Example.lean")
            git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                "-c", "commit.gpgsign=false", "commit", "-qm", "Fixture")
            lock = json.dumps({"packages": [{"name": "sample", "rev": git("rev-parse", "HEAD")}]}).encode()
            (root / "lake-manifest.json").write_bytes(lock)
            kit.check_dependencies(root, lock)
            with self.assertRaisesRegex(ValueError, "changed Lake manifest"):
                kit.check_dependencies(root, lock + b" ")
            extra = pkg / "Untracked.lean"
            extra.write_text("def other := 1\n")
            with self.assertRaisesRegex(ValueError, "dirty or mismatched"):
                kit.check_dependencies(root, lock)
            extra.unlink()
            source.write_text("def exampleValue := 2\n")
            with self.assertRaisesRegex(ValueError, "dirty or mismatched"):
                kit.check_dependencies(root, lock)

    def test_changed_manifest(self):
        trees = self.trees.copy()
        trees["analytical"] = dict(trees["analytical"], **{"lake-manifest.json": b"{}"})
        with self.assertRaisesRegex(ValueError, "dependency input"):
            kit.dependencies(self.meta, **trees)

    def test_changed_tool(self):
        meta = copy.deepcopy(self.meta)
        meta["source_license_observations"]["checkout"]["rev"] = "0" * 40
        with self.assertRaisesRegex(ValueError, "tool pin"):
            kit.dependencies(meta, **self.trees)

    def test_changed_license_reference(self):
        meta = copy.deepcopy(self.meta)
        meta["source_license_observations"]["mathlib"]["license_sha"] = "9" * 40
        with self.assertRaisesRegex(ValueError, "historical license"):
            kit.dependencies(meta, **self.trees)

    def test_unmatched_replay(self):
        ledger = copy.deepcopy(self.ledger)
        ledger["final_analytical_post_merge"]["runs"][0]["status"] = "queued"
        with self.assertRaisesRegex(ValueError, "replay ledger"):
            kit.check_metadata(self.meta, ledger, **self.trees)

    def test_swapped_job_ids(self):
        meta = copy.deepcopy(self.meta)
        left, right = meta["archives"][0]["jobs"]
        left["id"], right["id"] = right["id"], left["id"]
        with self.assertRaisesRegex(ValueError, "PR archive join"):
            kit.check_metadata(meta, self.ledger, **self.trees)

    def test_failure_retained(self):
        meta = copy.deepcopy(self.meta)
        meta["archives"][2]["jobs"][0]["conclusion"] = "failure"
        with self.assertRaisesRegex(ValueError, "job result"):
            kit.check_metadata(meta, self.ledger, **self.trees)

    def test_duplicate_role(self):
        meta = copy.deepcopy(self.meta)
        meta["archives"][2]["role"] = "original"
        with self.assertRaisesRegex(ValueError, "archive roles"):
            kit.check_metadata(meta, self.ledger, **self.trees)

    def test_wrong_analytical_law(self):
        t = self.trees["strict"].copy()
        k = kit.REGISTER + "BATCH12_46_STATEMENT_RECONCILIATION.json"
        reg = json.loads(t[k])
        reg["historical_groups"][0]["analytical_reports"].append("FFBBP.Nonexistent")
        t[k] = json.dumps(reg).encode()
        with self.assertRaisesRegex(ValueError, "M01.01"):
            kit.scope(self.ledger, t, self.trees["analytical"])

    def test_reject_extra_dependency(self):
        ledger = copy.deepcopy(self.ledger)
        ledger["analytical"]["batches"][-1]["reports"][0]["axioms"].append("sorryAx")
        with self.assertRaisesRegex(ValueError, "axiom distribution"):
            kit.scope(ledger, **self.trees)

    def test_missing_native_input(self):
        with tempfile.TemporaryDirectory() as work:
            kit.materialize(Path(work) / "strict", self.trees["strict"])
            with self.assertRaises(FileNotFoundError):
                kit.compare_native(Path(work), self.trees, self.ordered, self.original, self.ledger)

    def test_strict_payload(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "strict.zip"
            path.write_bytes(kit.git("archive", "--format=zip", kit.STRICT))
            kit.source_zip(path, self.trees["strict"])
            with zipfile.ZipFile(path, "a") as z:
                z.writestr("vendor/other.py", "test")
            with self.assertRaisesRegex(ValueError, "unexpected"):
                kit.source_zip(path, self.trees["strict"])

    def test_wrong_file(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "altered.zip"
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("README.md", "replacement")
            with self.assertRaisesRegex(ValueError, "source bytes"):
                kit.source_zip(path, self.trees["strict"])

    def test_symlink(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "link.zip"
            item = zipfile.ZipInfo("README.md")
            item.external_attr = (stat.S_IFLNK | 0o777) << 16
            with zipfile.ZipFile(path, "w") as z:
                z.writestr(item, self.trees["strict"]["README.md"])
            with self.assertRaisesRegex(ValueError, "non-file"):
                kit.source_zip(path, self.trees["strict"])

    def test_reject_altered_download(self):
        with tempfile.TemporaryDirectory() as work:
            entry = self.meta["archives"][0]
            (Path(work) / f"ci{entry['run']}.zip").write_bytes(b"0" * entry["bytes"])
            with self.assertRaisesRegex(ValueError, "archive digest"):
                kit.archives(Path(work), self.meta, b"")

    @unittest.skipUnless(os.environ.get("FFBBP_ARCHIVES"), "six original captures required")
    def test_archive_and_native_parsers(self):
        logs = kit.archives(Path(os.environ["FFBBP_ARCHIVES"]), self.meta, self.trees["strict"]["lake-manifest.json"])
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            for role, sources in self.trees.items():
                target = root / role
                kit.materialize(target, sources)
                output = logs["strict" if role == "strict" else "original"]
                for name, data in output.items():
                    (target / name).parent.mkdir(exist_ok=True)
                    (target / name).write_bytes(data)
                (target / "build.log").write_bytes(logs["strict"]["lean-build.log"])
                (target / "compiler.txt").write_bytes(logs["original"]["compiler.txt"])
                (target / "lake.txt").write_text("Lake version 5.0.0-src+eb6cafb (Lean version 4.35.0)\n")
                for dep in json.loads(sources["lake-manifest.json"])["packages"]:
                    (target / ".lake/packages" / dep["name"] / ".git").mkdir(parents=True)
            for role in "BCDE":
                name = "batch12-45" + role.lower() + "-lean.log"
                (root / "analytical" / name).write_bytes(logs[role][name])

            # Exercise the submitted-output parser using archived logs and simulated Git answers.
            # No compiler invocation or independent replay is implied.
            deps = {d["name"]: d["rev"] for d in json.loads(output["lake-manifest.json"])["packages"]}
            real = kit.run

            def package_git(cwd, *cmd):
                if cmd[0] == "git":
                    return deps[cwd.name].encode() if cmd[1] == "rev-parse" else b""
                return real(cwd, *cmd)

            with patch.object(kit, "run", package_git):
                result = kit.compare_native(root, self.trees, self.ordered, self.original, self.ledger)
                self.assertEqual(result["strict"]["constants"], 2435)
                self.assertEqual(result["analytical"]["review_only"], 144)
                extra = root / "strict" / "FFBBP" / "New.lean"
                extra.write_bytes(b"")
                with self.assertRaisesRegex(ValueError, "unexpected input"):
                    kit.compare_native(root, self.trees, self.ordered, self.original, self.ledger)
                extra.unlink()
                (root / "analytical" / "batch12-45e-lean.log").write_bytes(logs["C"]["batch12-45c-lean.log"])
                with self.assertRaisesRegex(ValueError, "residual reports E"):
                    kit.compare_native(root, self.trees, self.ordered, self.original, self.ledger)
                (root / "strict" / "lean-smoke.log").write_bytes(b"".join(reversed(self.ordered)))
                with self.assertRaisesRegex(ValueError, "strict order"):
                    kit.compare_native(root, self.trees, self.ordered, self.original, self.ledger)


if __name__ == "__main__":
    unittest.main()
