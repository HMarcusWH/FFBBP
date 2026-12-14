"""CLI regression checks for the public runtime, separate from the frozen test sets."""
from contextlib import chdir, redirect_stderr, redirect_stdout
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[2] / "runtime" / "source"
sys.path.insert(0, str(SOURCE))
from ffbbp import cli, common


DEMO = ("demo", "--family", "finite-state", "--steps", "1")
FINITE = ("--engine", "finite", "--seed", "8")
INPUTS = {"model.json", "observations.jsonl", "oracle_only_truth.json"}
RESULTS = {"posterior.json", "decision.json", "run.json"}


def replay_from(source):
    return ("infer", "--model", source / "model.json",
            "--observations", source / "observations.jsonl")


def snapshot(directory):
    return {file.name: file.read_bytes() for file in directory.iterdir()}


class CliOutputs(unittest.TestCase):
    def setUp(self):
        self.work = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def invoke(self, *args, out, refuse=False):
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = cli.main([*map(str, args), "--out", str(out)])
        self.assertEqual(code, 2 if refuse else 0, stderr.getvalue())
        if refuse:
            self.assertEqual(stdout.getvalue(), "")
            error = json.loads(stderr.getvalue())
            self.assertEqual(error["status"], "REFUSED")
            self.assertTrue(error["reason"])
            return error["reason"]
        self.assertEqual(stderr.getvalue(), "")
        return json.loads(stdout.getvalue())

    def test_demo_and_infer_in_new_and_existing_empty_directories(self):
        for create_first in (False, True):
            with self.subTest(existing=create_first):
                parent = self.work / str(create_first)
                demo, replay = parent / "demo", parent / "infer"
                if create_first:
                    demo.mkdir(parents=True)
                    replay.mkdir()
                initial = self.invoke(*DEMO, *FINITE, out=demo)
                result = self.invoke(*replay_from(demo), *FINITE, out=replay)
                self.assertEqual(initial["output"], str(demo))
                self.assertEqual(result["output"], str(replay))
                self.assertEqual(initial["log_evidence"], result["log_evidence"])
                self.assertEqual(set(snapshot(demo)), INPUTS | RESULTS | {"checkpoint.json"})
                self.assertEqual(set(snapshot(replay)), RESULTS | {"checkpoint.json"})
                for name in ("posterior.json", "decision.json", "checkpoint.json"):
                    self.assertEqual((demo / name).read_bytes(), (replay / name).read_bytes())
                self.assertEqual(set(parent.iterdir()), {demo, replay})

    def test_demo_and_infer_preserve_working_directory(self):
        demo, replay = self.work / "demo", self.work / "infer"
        for target, args in ((demo, DEMO), (replay, replay_from(demo))):
            target.mkdir()
            before = target.stat()
            with chdir(target):
                summary = self.invoke(*args, *FINITE, out=".")
                self.assertEqual(summary["output"], ".")
                self.assertTrue(Path.cwd().samefile(target))
                self.assertTrue(os.path.samestat(before, Path(".").stat()))
                saved = snapshot(Path("."))
                self.assertEqual(set(saved), RESULTS | {"checkpoint.json"} |
                                 (INPUTS if target == demo else set()))
                self.invoke(*args, *FINITE, out=".", refuse=True)
                self.assertEqual(snapshot(Path(".")), saved)
                self.assertTrue(Path.cwd().samefile(target))
                self.assertTrue(os.path.samestat(before, Path(".").stat()))
        for name in ("posterior.json", "decision.json", "checkpoint.json"):
            self.assertEqual((demo / name).read_bytes(), (replay / name).read_bytes())
        self.assertEqual(set(self.work.iterdir()), {demo, replay})

    def test_absolute_cwd_publication_preserves_competing_file_and_rolls_back(self):
        target = self.work / "working"
        target.mkdir()
        before = target.stat()
        link = os.link
        calls = []

        def conflict_at_commit(source, destination):
            calls.append(destination.name)
            if destination.name == "run.json":
                self.assertEqual(set(snapshot(target)), INPUTS | {"posterior.json", "decision.json", "checkpoint.json"})
                destination.write_bytes(b"claimed")
            link(source, destination)

        with chdir(target), patch.object(os, "link", conflict_at_commit):
            self.invoke(*DEMO, *FINITE, out=target, refuse=True)
            self.assertTrue(Path.cwd().samefile(target))
            self.assertTrue(os.path.samestat(before, Path(".").stat()))
            self.assertEqual(snapshot(Path(".")), {"run.json": b"claimed"})
        self.assertEqual((calls[0], calls[-1]), ("posterior.json", "run.json"))
        self.assertEqual(list(self.work.iterdir()), [target])

    def test_directory_identity_accepts_alias_but_not_different_directory(self):
        target, other = self.work / "working", self.work / "different"
        target.mkdir()
        other.mkdir()
        alias = target / ".." / target.name
        self.assertNotEqual(alias, target)
        with chdir(target):
            self.assertTrue(Path.cwd().samefile(alias))
            self.assertFalse(Path.cwd().samefile(other))
            self.assertFalse(os.path.samestat(target.stat(), other.stat()))

    def test_symlink_to_an_empty_working_directory_is_refused(self):
        target, alias = self.work / "working", self.work / "alias"
        target.mkdir()
        alias.symlink_to(target, target_is_directory=True)
        with chdir(target):
            self.invoke(*DEMO, *FINITE, out=alias, refuse=True)
        self.assertTrue(alias.is_symlink())
        self.assertEqual(snapshot(target), {})

    def test_nonempty_refused_before_simulation_or_reading_inputs(self):
        out = self.work / "run"
        self.invoke(*DEMO, *FINITE, out=out)
        before = snapshot(out)
        with patch("ffbbp.simulate.simulate") as simulate, patch.object(cli, "load_model") as load:
            for args in ((*DEMO, "--engine", "finite", "--seed", "7", "--compare"),
                         (*replay_from(out), *FINITE)):
                reason = self.invoke(*args, out=out, refuse=True)
                self.assertIn("empty directory", reason)
                self.assertEqual(snapshot(out), before)
            simulate.assert_not_called()
            load.assert_not_called()
        self.assertEqual(list(self.work.iterdir()), [out])

    def test_unrelated_files_and_regular_file_destinations_survive(self):
        out = self.work / "empty-looking"
        out.mkdir()
        marker = out / ".reserved"
        marker.write_bytes(b"preserve")
        for dest in (out, marker):
            self.invoke(*DEMO, *FINITE, out=dest, refuse=True)
            self.assertEqual(snapshot(out), {".reserved": b"preserve"})

    def test_optional_results_are_exclusive_to_their_own_runs(self):
        for compare, optional in ((True, "comparison.json"), (False, "checkpoint.json")):
            out = self.work / str(compare)
            args = (*DEMO, "--particles", "4", "--seed", "7")
            self.invoke(*args, *(["--compare"] if compare else []), out=out)
            before = snapshot(out)
            self.assertEqual(set(before), INPUTS | RESULTS | {optional})
            self.invoke(*args, *([] if compare else ["--compare"]), out=out, refuse=True)
            self.assertEqual(snapshot(out), before)

    def test_rejected_analysis_publishes_no_demo_inputs(self):
        for create_first in (False, True):
            out = self.work / str(create_first)
            if create_first:
                out.mkdir()
            reason = self.invoke(*DEMO, "--engine", "finite", "--seed", "7", "--compare",
                                 out=out, refuse=True)
            self.assertIn("finite engine", reason)
            self.assertEqual(out.exists(), create_first)
            if create_first:
                self.assertEqual(snapshot(out), {})

    def test_failed_last_write_publishes_nothing_and_cleans_staging(self):
        source = self.work / "source"
        self.invoke(*DEMO, *FINITE, out=source)
        write = common.write_json
        for args in (DEMO, replay_from(source)):
            out = self.work / args[0]
            out.mkdir()

            def fail_metadata(path, value):
                if path.name == "run.json":
                    self.assertEqual(snapshot(out), {})
                    self.assertTrue((path.parent / "posterior.json").is_file())
                    raise OSError("interrupted metadata write")
                return write(path, value)

            with patch.object(common, "write_json", fail_metadata):
                reason = self.invoke(*args, *FINITE, out=out, refuse=True)
            self.assertEqual(reason, "interrupted metadata write")
            self.assertEqual(snapshot(out), {})
            out.rmdir()
            self.assertEqual(list(self.work.iterdir()), [source])

    def test_concurrent_nonempty_destination_is_preserved(self):
        out = self.work / "claimed"
        write = common.write_json

        def claim_during_staging(path, value):
            write(path, value)
            if path.name == "run.json":
                out.mkdir()
                (out / "other").write_bytes(b"concurrent run")

        with patch.object(common, "write_json", claim_during_staging):
            self.invoke(*DEMO, *FINITE, out=out, refuse=True)
        self.assertEqual(snapshot(out), {"other": b"concurrent run"})
        self.assertEqual(list(self.work.iterdir()), [out])

    def test_invalid_model_types_return_structured_refusals(self):
        model, out = self.work / "model.json", self.work / "out"
        commands = (("infer", "--observations", "unused"), ("reference", "--observations", "unused"),
                    ("epoch-infer", "--epochs-json", "unused"), ("e3-g-joint-history", "--epochs-json", "unused"))
        for spec in ([], None, "model", 17, True):
            model.write_text(json.dumps(spec))
            for args in commands:
                with self.subTest(command=args[0], spec=spec):
                    reason = self.invoke(*args, "--model", model, out=out, refuse=True)
                    self.assertIn("model must be a JSON object", reason)
                    self.assertFalse(out.exists())

    def test_invalid_nested_model_fields_leave_empty_destination_untouched(self):
        out = self.work / "run"
        out.mkdir()
        model = self.work / "model.json"
        for name in ("finite_model.json", "continuous_model.json"):
            spec = json.loads((SOURCE / "examples" / name).read_text())
            for bad in ({"field_prior": []}, {"clutter_rate": {}}, {"clutter_rate": 10 ** 500}):
                with self.subTest(model=name, field=list(bad)):
                    model.write_text(json.dumps(spec | bad))
                    reason = self.invoke("infer", "--model", model, "--observations", "unused",
                                         out=out, refuse=True)
                    self.assertIn("invalid model fields", reason)
                    self.assertEqual(snapshot(out), {})


if __name__ == "__main__":
    unittest.main()
