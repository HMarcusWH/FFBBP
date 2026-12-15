"""Mutation checks for public evidence categories, completeness and execution scope."""
from collections import Counter
from fractions import Fraction
from math import ceil
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import register as reg
from replay import checked_counts


class RegisterTests(unittest.TestCase):
    def setUp(self):
        self.law = json.loads((reg.ROOT / "runtime/records/programme.json").read_bytes())
        self.review = reg.rows("review.tsv")
        self.tasks = {r["id"]: r for r in self.law["tasks"]}

    def test_graph_coverage(self):
        self.assertEqual(reg.outside_b068(self.law["tasks"]), reg.OUTSIDE)
        self.tasks["B068"]["original_dependencies"].append("B009")
        with self.assertRaisesRegex(ValueError, "original B068"):
            reg.outside_b068(self.law["tasks"])

    def test_lost_final_gate(self):
        self.tasks["B068"]["additional_dependencies"].clear()
        with self.assertRaisesRegex(ValueError, "integrated dependencies"):
            reg.outside_b068(self.law["tasks"])

    def test_duplicate_requirement_and_missing_criterion(self):
        self.review[1] = self.review[0]
        with self.assertRaisesRegex(ValueError, "ID inventory"):
            reg.requirements(self.law, self.review)

    def test_original_subtask_loss(self):
        self.tasks["F005"]["subtasks"].pop()
        with self.assertRaisesRegex(ValueError, "F005 subtasks"):
            reg.requirements(self.law, self.review)

    def test_unqualified_evidence_cannot_be_promoted(self):
        self.tasks["B053"]["independent_acceptance"] = True
        with self.assertRaisesRegex(ValueError, "B053 decision"):
            reg.requirements(self.law, self.review)

    def test_unexecuted_study_with_unrelated_example(self):
        self.review[43]["examples"] = "@audit"
        with self.assertRaisesRegex(ValueError, "B044 unsupported scope"):
            reg.requirements(self.law, self.review)

    def test_claim_ids_and_limitations(self):
        table = reg.rows("families.tsv")
        with self.assertRaisesRegex(ValueError, "claim ID inventory"):
            reg.claims(table[:-1])
        table[0]["limitation"] = " "
        with self.assertRaisesRegex(ValueError, "C01 scope"):
            reg.claims(table)

    def test_missing_source_and_unknown_requirement(self):
        table = reg.rows("families.tsv")
        table[0]["sources"] = "not-a-public-source"
        with self.assertRaisesRegex(ValueError, "invalid evidence path"):
            reg.claims(table)
        table[0]["requirements"] = "B069"
        with self.assertRaisesRegex(ValueError, "C01 requirement"):
            reg.claims(table)

    def test_claims_bound_to_actual_sources(self):
        # A source change invalidates the register even if row counts still match.
        claims = json.loads((reg.HERE / "claims.json").read_bytes())
        claims["claims"][0]["sources"] = {"docs/CURRENT_ARCHITECTURE.md": "0" * 64}
        with self.assertRaisesRegex(ValueError, "claims.json differs"):
            reg.emit({"claims.json": reg.audit.encode(claims)})

    def test_genuine_test_declaration_required(self):
        with self.assertRaises(ValueError):
            reg.example("test_bounds::Bounds::test_missing")
        with self.assertRaises(ValueError):
            reg.example("test_native_dev60::ComparatorTests")

    def test_replay_rejects_partial_duplicate_or_substituted_results(self):
        good = ["setup", "call", "teardown"]
        expected = Counter({"test[one]": 1})
        checked_counts([("test[one]", good)], expected)
        for errors in ([], [("test[one]", good[:2])], [("test[one]", good)] * 2,
                       [("test[one]", ["setup", "teardown"])], [("test[two]", good)]):
            with self.subTest(errors=errors), self.assertRaises(ValueError):
                checked_counts(errors, expected)

    def test_all_subtask_references_resolve_to_exact_utf8(self):
        items = json.loads((reg.HERE / "requirements.json").read_bytes())["requirements"]
        seen = set()
        for row in items:
            for ref in row["subtasks"]:
                node = self.law
                for field in ref["pointer"].split("/")[1:]:
                    node = node[int(field)] if isinstance(node, list) else node[field]
                self.assertEqual(node["id"], ref["id"])
                self.assertEqual(reg.sha256(node["action"].encode()).hexdigest(), ref["action_sha256"])
                seen.add(ref["id"])
        self.assertEqual(len(seen), 370)


class ScientificRecords(unittest.TestCase):
    """Check selected report values directly from the files bound to the claim."""

    @classmethod
    def setUpClass(cls):
        data = json.loads((reg.HERE / "claims.json").read_bytes())
        cls.sources = {r["id"]: r["sources"] for r in data["claims"]}

    def read(self, claim, name):
        [(path, digest)] = [(k, v) for k, v in self.sources[claim].items() if Path(k).name == name]
        self.assertEqual(reg.digest(path), digest)
        return json.loads((reg.ROOT / path).read_bytes())

    def test_c12_same_model_distinct_width_decisions(self):
        old = self.read("C12", "precision_b15.json")
        new = self.read("C12", "precision.json")
        self.assertEqual(old["frozen_model_digest"], new["model_digest"])
        self.assertEqual(old["frozen_contract_sha256"], new["contract_sha256"])
        target = Fraction(1, 1000)
        self.assertEqual(Fraction(old["evidence_target"]), target)
        self.assertGreater(Fraction(old["evidence_interval_width"]), target)
        for key in ("b16_mpfr_evidence_width", "b16_decimal_evidence_width"):
            self.assertLessEqual(Fraction(new[key]), target)

    def test_c21_c22_c40_generated_constants(self):
        baseline = self.read("C21", "DEV59_MATHEMATICS.json")
        self.assertEqual(baseline["candidate_modules"], 58)
        self.assertEqual(baseline["new_native_constants"], 135)
        declarations = baseline["new_declaration_counts"].values()
        self.assertEqual(sum(sum(row.values()) for row in declarations), 89)
        self.assertEqual(sum(row["theorem"] for row in declarations), 67)
        extra = self.read("C22", "DEV59_MATHEMATICS.json")
        self.assertEqual(extra["extra_native_empty_axioms"], extra["extra_native_constants"])
        joint = self.read("C40", "DEV60_JOINT_KERNEL.json")
        self.assertEqual(joint["candidate_modules"], 59)
        self.assertEqual(joint["inherited_native_constants"], baseline["native_constants"])
        self.assertEqual(baseline["native_constants"], 2650)
        self.assertTrue(joint["inherited_constants_and_dependencies_equal"])
        self.assertEqual(len(joint["new_native_rows"]), 24)
        self.assertTrue(all(r["axioms"] == [] for r in joint["new_native_rows"]))
        self.assertFalse(joint["formal_python_equivalence"])

    def test_c23_to_c27_conditional_numerical_evidence(self):
        counts = self.read("C23", "DEV59_CORRESPONDENCE.json")["counts"]
        self.assertEqual(counts["likelihood_floor_refusals"], 81)
        self.assertEqual(counts["outward_rounding_cases"], 2240)
        cases = self.read("C24", "DEV59_NUMERICAL.json")["polynomial_cases"]
        self.assertTrue(all(r["report"]["certificate_valid"] for r in cases))
        self.assertEqual(Counter(r["report"]["status"] for r in cases),
                         {"CERTIFIED_TOLERANCE_MET": 7, "CERTIFIED_BUDGET_EXHAUSTED": 5})
        [history] = self.read("C25", "DEV59_NUMERICAL.json")["finite_histories"]
        self.assertEqual(history["witnesses"], dict(target_histories=128, intermediate_marginals=896,
                                                    event_projections=768))
        [cell] = self.read("C26", "DEV59_NUMERICAL.json")["continuous_cell_histories"]
        ref = cell["reference"]
        self.assertEqual(ref["transition_entries_from_exact_density_integrals"], 18)
        self.assertEqual(ref["pointwise_likelihood_envelopes"], 6)
        self.assertEqual(ref["intermediate_continuous_cell_marginals"], 7)
        [cell] = self.read("C27", "DEV59_NUMERICAL.json")["continuous_cell_histories"]
        last = cell["reference"]["epochs"][-1]
        tv, upper = Fraction(last["actual_cell_tv"]), Fraction(last["certified_cell_tv_upper"])
        self.assertLess(tv, upper)
        self.assertEqual(round(tv * 100000), 1264)
        self.assertEqual(ceil(upper * 100000), 8609)
        self.assertFalse(cell["report"]["continuous_to_atomic_tv_certified"])

    def test_c28_to_c32_costs_failures_and_ties(self):
        def section(claim, key):
            return self.read(claim, "DEV59_BENCHMARK.json")["sections"][key]
        caches = section("C28", "cache")["rows"]
        self.assertTrue(caches)
        for row in caches:
            self.assertTrue(row["exact_output_identical"])
            self.assertEqual(row["cache"]["logical_requests"], 8)
            self.assertEqual(row["cache"]["physical_solver_calls"], 1)
        self.assertEqual(Counter(r["status"] for r in section("C29", "dynamic")["trials"]),
                         {"OK": 178, "TIME_LIMIT": 2})
        self.assertEqual(Counter(r["axis"] for r in section("C30", "dynamic")["trials"]),
                         {"evaluations": 108, "memory": 36, "wall_time": 36})
        for code, key, base, expected in (("C31", "portfolio", "fixed_width", (18, 6)),
                                          ("C32", "polynomial", "uniform_width", (3, 9))):
            widths = [Fraction(r[base]) - Fraction(r["adaptive_width"])
                      for r in section(code, key)["comparisons"]]
            self.assertTrue(all(w >= 0 for w in widths))
            self.assertEqual((sum(w > 0 for w in widths), widths.count(0)), expected)

    def test_c35_c36_historical_denominators(self):
        past = self.read("C35", "DEV59_REGRESSION.json")["counts"]
        self.assertEqual((past["cumulative_distinct_passes"], past["frozen_identities"]), (7989, 8028))
        build = self.read("C36", "DEV59_DISTRIBUTION.json")
        self.assertEqual((build["source_files"], build["wheel_members"]), (1693, 413))


if __name__ == "__main__":
    unittest.main()
