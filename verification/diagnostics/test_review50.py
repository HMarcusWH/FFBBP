"""Public mathematical review checks with synthetic reviewer answers and evidence."""
import copy
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("check_review50", Path(__file__).with_name("check_review50.py"))
review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(review)
kit = review.kit


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = kit.inputs()
        _, _, trees, _, _ = cls.inputs
        cls.blank = review.template(trees, {"synthetic": True}, [{"file": "fixture", "sha256": "a" * 64}],
                                    {"strict/compiler.txt": "fixture compiler"})

    def answered(self):
        sheet = copy.deepcopy(self.blank)
        sheet["reviewer"] = {"identifier": "test fixture", "signed_at_utc": "2026-12-12T12:00:00Z",
                             "signoff": "Synthetic test answers only"}
        sheet["independence"] = {"independent_of_authors": True, "reviewer_controlled_host": True,
                                 "statement": "Synthetic test claims only"}
        for k, v in sheet["environment"].items():
            if v is None:
                sheet["environment"][k] = "test " + k
        for row in sheet["rows"]:
            row.update(hypotheses_checked=True, counterexamples="fixture boundary",
                       review_disposition="MATCH_WITHIN_SCOPE", reasons="synthetic row " + row["record"]["id"])
        return sheet

    def test_scoped_reports(self):
        result = review.pinned_index(self.inputs)
        views = result["views"]
        self.assertEqual(views["strict"]["summary"]["named_reports"], 1102)
        self.assertEqual(views["strict"]["summary"]["explicit_declarations"], 1678)
        self.assertEqual(views["analytical"]["summary"]["named_reports"], 144)
        self.assertEqual(views["analytical"]["admission"], "REVIEW_ONLY")
        self.assertEqual(views["analytical"]["summary"]["axiom_distribution"],
                         self.inputs[1]["analytical"]["axiom_distribution"])
        for branch, view in views.items():
            for record in view["declarations"]:
                path, line = record["path"], record["line"]
                self.assertIn(record["name"].split(".")[-1],
                              self.inputs[2][branch][path].decode().splitlines()[line - 1])
                if record["private"]:
                    self.assertIsNone(record["reported_axioms"])
        self.assertFalse(result["analytical_promotion"])

    def test_scoped_form(self):
        result = review.validate_review(self.answered(), self.blank)
        self.assertEqual(result["reviewer_dispositions"], {"MATCH_WITHIN_SCOPE": 51})
        self.assertEqual(result["rows_requiring_attention"], 0)
        self.assertTrue(result["form_complete"])
        for k in review.NO_APPROVAL:
            self.assertIs(result[k], False)

    def test_negative_findings_are_preserved(self):
        sheet = self.answered()
        sheet["rows"][2]["review_disposition"] = "MISMATCH"
        sheet["rows"][3]["review_disposition"] = "UNRESOLVED"
        result = review.validate_review(sheet, self.blank)
        self.assertEqual(result["rows_requiring_attention"], 2)
        self.assertEqual(result["reviewer_dispositions"]["UNRESOLVED"], 1)

    def test_blank_or_missing_fields(self):
        with self.assertRaises(ValueError):
            review.validate_review(self.blank, self.blank)
        for key in ("reviewer", "scope", "environment", "independence", "evidence_digests", "rows"):
            with self.subTest(key=key):
                sheet = self.answered()
                del sheet[key]
                with self.assertRaises(ValueError):
                    review.validate_review(sheet, self.blank)

    def test_exact_pins_and_review_integrity(self):
        for path, replacement in [
            (["scope", "strict"], kit.ANALYTICAL),
            (["scope", "review_baseline"], "f" * 40),
            (["scope", "release_authorized"], 0),
            (["scope", "submitted_native_outputs", "synthetic"], 1),
            (["scope", "fresh_native_run"], True),
            (["scope", "statement_rows"], 51.0),
            (["independence", "reviewer_controlled_host"], 1),
            (["independence", "independent_of_authors"], False),
            (["reviewer", "signed_at_utc"], "2026-02-31T23:59:59Z"),
            (["reviewer", "signoff"], " "),
            (["environment", "tools"], {}),
            (["environment", "commands_and_flags"], "TODO"),
            (["evidence_digests"], []),
            (["evidence_digests", 0, "sha256"], "0" * 64),
            (["rows", 0, "record", "current_boundary"], "Changed"),
            (["rows", -1, "record", "id"], "M01.01"),
            (["rows", 0, "record", "added_analytical_reports"], ["injected"]),
            (["rows", 0, "review_disposition"], "APPROVED"),
            (["rows", 0, "hypotheses_checked"], 1),
            (["rows", -1, "counterexamples"], None),
            (["rows", -1, "reasons"], "pending"),
            (["rows", -1, "promoted"], True),
            (["release_authorized"], True),
        ]:
            with self.subTest(path=path):
                sheet = self.answered()
                target = sheet
                for k in path[:-1]:
                    target = target[k]
                target[path[-1]] = replacement
                with self.assertRaises(ValueError):
                    review.validate_review(sheet, self.blank)

    def test_review_population(self):
        for change in (lambda rows: rows.pop(), lambda rows: rows.append(rows[0]), lambda rows: rows.reverse(),
                       lambda rows: rows.__setitem__(2, rows[1])):
            sheet = self.answered()
            change(sheet["rows"])
            with self.assertRaises(ValueError):
                review.validate_review(sheet, self.blank)

    def test_json_and_write_guards(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sheet.json"
            review.write_new(path, self.blank)
            self.assertEqual(review.read_review(path), self.blank)
            with self.assertRaises(FileExistsError):
                review.write_new(path, self.answered())
            for bad in ['{"scope":{"k":1,"k":2}}', '{"scope":NaN}', '{"scope":1e9999}']:
                path.write_text(bad)
                with self.assertRaises(ValueError):
                    review.read_review(path)

    def test_source_comparison(self):
        text = """namespace Example
variable (n : Nat)
/- theorem spoof : True := by trivial -/
def f (x : Nat) := x
theorem test (h : f (x := n) = n) : n = n := by rfl
end Example
"""
        for before, after, name, category in [
            ("by rfl", "rfl", "test", "proof"),
            ("= n) : n", "= 0) : n", "test", "header_or_hypotheses"),
            ("(n : Nat)", "(n : Int)", "test", "scope_or_imports"),
            (":= x", ":= 0", "f", "definition"),
            ("theorem test", "private theorem test", "test", "visibility"),
            ("theorem test", "theorem extra", "test", "removed"),
            ("theorem test", "theorem extra", "extra", "added"),
        ]:
            with self.subTest(category=category):
                edits = review.compare_file("X.lean", text.encode(), text.replace(before, after).encode())
                changes = {r["name"]: r["changes"] for r in edits}
                self.assertIn(category, changes["Example." + name])
                self.assertNotIn("Example.spoof", changes)
        self.assertEqual(review.compare_file("X.lean", text.encode(), text.encode()), [])
        self.assertEqual(len(review.compare_file("X.lean", None, text.encode())), 2)
        self.assertEqual(len(review.compare_file("X.lean", text.encode(), None)), 2)
        with self.assertRaisesRegex(ValueError, "ambiguous declaration"):
            review.source_spans("X.lean", (text + text).encode())

    def test_pinned_let_propositions(self):
        # Independently locate the proof delimiters in the two frozen source trees.
        # Mutate the conclusion after all local bindings, leaving each proof intact.
        for scope, path, first, last in [
            ("strict", "FFBBP.lean", 314, 323),
            ("strict", "FFBBP.lean", 339, 345),
            ("strict", "FFBBP.lean", 422, 428),
            ("strict", "FFBBP.lean", 611, 622),
            ("strict", "FFBBP.lean", 2465, 2470),
            ("strict", "FFBBP/Foundations/BinaryDecisionBounds.lean", 124, 130),
            ("strict", "FFBBP/Foundations/FiniteProbability.lean", 363, 368),
            ("analytical", "verification/analytical-residual/Batch12_45E.lean", 169, 179),
            ("analytical", "verification/analytical/CommonLimit.lean", 360, 365),
        ]:
            with self.subTest(scope=scope, path=path, first=first):
                original = self.inputs[2][scope][path]
                lines = original.decode().splitlines(keepends=True)
                header, marker, suffix = "".join(lines[first - 1:last]).rpartition(" :=")
                self.assertEqual(marker, " :=")
                self.assertIn("let ", header)
                changed = header + " ∧ True"
                lines[first - 1:last] = [changed + marker + suffix]
                edit, = review.compare_file(path, original, "".join(lines).encode())
                self.assertEqual(edit["before"]["line"], first)
                self.assertEqual(edit["before"]["source_header"], header)
                self.assertEqual(edit["after"]["source_header"], changed)
                self.assertEqual(edit["changes"], ["header_or_hypotheses"])
                self.assertEqual(edit["before"]["body_sha256"], edit["after"]["body_sha256"])

    def test_let_statement_and_proof_edits(self):
        text = """theorem test (f : (x : Nat) → Nat) (n : Nat) :
    let a := (let b := n; b)
    let c := f (x := a) /- let fake := -/
    c = c := by rfl
"""
        for before, after, expected in [
            ("b := n", "b := 0", "header_or_hypotheses"),
            ("x := a", "x := n", "header_or_hypotheses"),
            ("c = c", "c = n", "header_or_hypotheses"),
            ("by rfl", "rfl", "proof"),
        ]:
            with self.subTest(edit=before):
                edit, = review.compare_file("X.lean", text.encode(), text.replace(before, after).encode())
                self.assertEqual(edit["changes"], [expected])

    def test_ambiguous_local_match_keeps_whole_statement(self):
        text = """theorem test (n : Nat) :
    let a := match n with
      | 0 => 1
      | _ => 2
    a = a := by rfl
"""
        edit, = review.compare_file("X.lean", text.encode(), text.replace("a = a", "a = n").encode())
        self.assertEqual(edit["before"]["source_header"], text.rstrip())
        self.assertEqual(edit["changes"], ["header_or_hypotheses"])

    def test_candidate_pin(self):
        diff = review.candidate_diff("strict", kit.REVIEW, self.inputs[2]["strict"])
        self.assertEqual(diff["candidate_axioms"], "REQUIRES_FRESH_NATIVE_REPORTS")
        self.assertEqual(diff["baseline"], kit.STRICT)
        self.assertFalse(diff["baseline_changed"])
        self.assertEqual(diff["review_metadata_drift"], [])
        self.assertTrue(kit.CAPTURE in diff["changed_inputs"])
        self.assertEqual(diff["changed_inputs"][kit.CAPTURE]["after_sha256"], kit.sha(kit.reviewed_bytes(kit.CAPTURE)))
        for invalid in ("HEAD", kit.REVIEW + ":FFBBP.lean", kit.STRICT, kit.ANALYTICAL[:10]):
            with self.assertRaises(ValueError):
                review.candidate_diff("strict", invalid, self.inputs[2]["strict"])

    def test_redirected_or_changed_evidence(self):
        metadata = self.inputs[-1]
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            for role in kit.SUITES:
                branch = work / role
                branch.mkdir()
                for name in ("compiler.txt", "lake.txt", "lake-manifest.json", "build.log"):
                    (branch / name).write_bytes(b"fixture")
            strict = work / "strict"
            for name in ["environment-audit.log", "lean-smoke.log", "integrated-extension-report.txt", *kit.PRIMITIVES]:
                (strict / name).write_bytes(b"fixture")
            (strict / "diagnostic-build.log").write_bytes(b"Build completed successfully (12 jobs).\n")
            logs = work / "analytical" / "analytical-logs"
            logs.mkdir()
            for row in metadata["records"]:
                (logs / (Path(row["source"]).stem + ".log")).write_bytes(b"fixture")
            for role in "bcde":
                (logs.parent / f"batch12-45{role}-lean.log").write_bytes(b"fixture")
            before, _ = review.native_receipts(work, metadata)
            self.assertEqual(len(before), 34)
            path = strict / "lean-smoke.log"
            with patch.object(kit, "compare_native", side_effect=lambda *a: path.write_bytes(b"changed")):
                with self.assertRaisesRegex(ValueError, "evidence changed"):
                    review.review_template(self.inputs, work)
            path.unlink()
            path.symlink_to(strict / "compiler.txt")
            with self.assertRaisesRegex(ValueError, "redirected"):
                review.native_receipts(work, metadata)


if __name__ == "__main__":
    unittest.main()
