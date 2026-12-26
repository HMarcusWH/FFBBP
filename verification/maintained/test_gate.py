"""Mutation tests for the case and artifact gates."""
import copy
import csv
import json
import tempfile
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plan
import publish
import run


class Coverage(unittest.TestCase):
    def setUp(self):
        self.rows = {plan.fingerprint("case"): dict(module="test", profile="example", external="", historical=True),
                     plan.fingerprint("external"): dict(module="test", profile="example", external="vendor", historical=True)}
        self.events = dict(collected={plan.fingerprint(name): name for name in ("case", "external")},
                           problems=[], phases={"case": copy.deepcopy(run.PASS)})
        self.junit = {"case": {"outcome": "passed"}}
        self.results = run.verify(self.rows, self.events, self.junit, 0)
        self.receipt = dict(profile="example", commit="head", source=plan.SOURCE, python="3.12.16",
                            platform="Linux-x86_64", blas="Haswell", counts=plan.counts(self.rows),
                            modules={"test": {"results": self.results}}, errors=[])

    def test_map(self):
        rows = plan.manifest()
        self.assertEqual(plan.counts(rows), dict(maintained=7949, additional=73, external=79))
        self.assertEqual(sum(r["historical"] and r["primary"] != "passed" and not r["external"]
                             for r in rows.values()), 821)
        self.assertEqual(len(plan.selection(rows, "host")), 113)
        self.assertEqual(len(plan.selection(rows, "native")), 58)
        self.assertEqual({row["profile"] for row in rows.values()}, set(plan.PROFILES))

    def test_export_preserves_original_results(self):
        rows = plan.manifest()
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            plan.write_maps(folder, rows, {})
            for name, count in (("map", 8028), ("external", 79), ("additional", 73)):
                with (folder / (name + ".csv")).open(newline="") as stream:
                    exported = list(csv.DictReader(stream))
                self.assertEqual(len(exported), count)
                self.assertEqual(len({r["identity_sha256"] for r in exported}), count)
                for entry in exported:
                    row = rows[entry["identity_sha256"]]
                    self.assertEqual(entry["r8_selected_outcome"], row["r8"])
                    self.assertEqual(entry["corrected_primary"], row["primary"])
                    self.assertEqual(entry["maintained_outcome"], "unverified")
                    self.assertEqual(bool(entry["prerequisite"]), bool(row["external"]))

    def test_arithmetic(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            history = dict(source_sha256=plan.SOURCE, rejections=list(range(28)),
                           regenerated_sha256=list(range(22)))
            cert = dict(source_sha256=plan.SOURCE, output_sha256=list(range(14)), positive_arithmetic_reviews=7,
                        owner_counterparts_passed=35, intended_refusals=52, passed=175)
            (folder / "history.json").write_text(json.dumps(history))
            (folder / "cert.json").write_text(json.dumps(cert))
            self.assertEqual(publish.review(folder), {"B017": cert, "D24": history})
            for k, v in (("source_sha256", "other"), ("positive_arithmetic_reviews", 6),
                         ("owner_counterparts_passed", 34), ("intended_refusals", 51), ("passed", 174)):
                (folder / "cert.json").write_text(json.dumps(cert | {k: v}))
                with self.assertRaises(ValueError):
                    publish.review(folder)

    def test_aggregate(self):
        self.assertEqual(publish.check(self.rows, "example", "head", self.receipt), self.results)
        for k, v in (("commit", "other"), ("profile", "other"), ("modules", {}), ("source", "other"),
                     ("errors", ["test"]), ("python", "other")):
            with self.assertRaises(ValueError):
                publish.check(self.rows, "example", "head", self.receipt | {k: v})
        for result in self.results.values():
            old = result["status"]
            result["status"] = "passed" if old == "external" else "external"
            with self.assertRaises(ValueError):
                publish.check(self.rows, "example", "head", self.receipt)
            result["status"] = old
        del self.results[plan.fingerprint("external")]
        with self.assertRaises(ValueError):
            publish.check(self.rows, "example", "head", self.receipt)
        with self.assertRaises(ValueError):
            publish.distinct([("id", "ok"), ("id", "ok")])

    def test_events(self):
        for verdict in ("skipped", "failed", "error"):
            with self.assertRaises(ValueError):
                run.verify(self.rows, self.events, {"case": {"outcome": verdict}}, 0)
        for key, value in (("collected", {}), ("problems", ["skipped"]), ("phases", {}),
                           ("phases", {"case": run.PASS[:2]}), ("phases", {"case": run.PASS + run.PASS})):
            with self.assertRaises(ValueError):
                run.verify(self.rows, self.events | {key: value}, self.junit, 0)
        for junit, status in ((self.junit, 1), ({}, 0), (self.junit | {"extra": {}}, 0)):
            with self.assertRaises(ValueError):
                run.verify(self.rows, self.events, junit, status)
        self.events["phases"]["case"][1][2] = True
        with self.assertRaises(ValueError):
            run.verify(self.rows, self.events, self.junit, 0)


if __name__ == "__main__":
    unittest.main()
