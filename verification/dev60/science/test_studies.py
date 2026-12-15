"""Public synthetic controls. No data admission or external review occurs here."""

from copy import deepcopy
from fractions import Fraction as Q
import json
from pathlib import Path
import unittest

import opportunities as o
import studies as s


def proposal(profile):
    """Populate a blank proposal with deterministic, fictitious commitments."""
    plan = s.template(profile)
    for section in ("roles", "bindings", "model_sha256", "endpoints"):
        for key in plan[section]:
            plan[section][key] = s.digest(["synthetic", section, key])
    plan.update(budget_ms=1000, seeds=[0, 1], excluded_roots=[s.digest("development")])
    for stratum in s.DESIGNS[profile]["strata"]:
        plan["roster"].append({
            "stratum": stratum, "cluster_sha256": s.digest(["cluster", stratum]),
            "raw_sha256": s.digest(["input", stratum]),
            "label_seal_sha256": s.digest(["truth", stratum]),
        })
    return plan


def run_receipts(plan):
    binding = s.freeze(plan)
    out = []
    for unit in plan["roster"]:
        for arm, model in plan["model_sha256"].items():
            for seed in plan["seeds"]:
                key = [binding, unit["cluster_sha256"], arm, seed]
                out.append({
                    **{k: v for k, v in unit.items() if k != "stratum"},
                    "plan_sha256": binding, "arm": arm, "model_sha256": model,
                    "seed": seed, "receipt_sha256": s.digest(key),
                    "elapsed_ms": 1000, "outcome": "scored", "event_failed": False,
                    "prediction_seal_sha256": s.digest(["prediction", *key]),
                    "scores_sha256": {e: s.digest([e, *key]) for e in plan["endpoints"]},
                })
    return out


class OpportunityTests(unittest.TestCase):
    def test_exact_archive_replay(self):
        actual = o.replay()
        expected = json.loads(Path(__file__).with_name("synthetic.json").read_text())
        self.assertEqual(json.loads(json.dumps(actual, default=str)), expected)
        self.assertEqual(actual["r34_mass_entries"], 6912)
        self.assertEqual(actual["confounded_tv"], 0)
        self.assertGreater(actual["confounded_excess_brier"], 0)
        self.assertEqual(actual["small_shift_two_draw_tv"], Q(71704979, 80000000000))

    def test_informative_missingness(self):
        tables = o.count_operator_probe(Q(0), Q(0), Q(9, 10))
        passive = tables["O_ON__P_OFF"]
        self.assertEqual(passive["FIELD"], passive["NUISANCE"])
        self.assertNotEqual(passive["FIELD"], passive["INDEPENDENT_NULL"])
        self.assertEqual(passive["FIELD"]["ONE|MISSING|UNAVAILABLE"], Q(21, 200))
        self.assertEqual(tables["O_OFF__P_OFF"]["FIELD"]["ONE|UNAVAILABLE|UNAVAILABLE"], Q(3, 10))
        self.assertEqual(o.variation(tables["O_ON__P_ON"]), Q(13, 50))

    def test_schedule_gap(self):
        evidence = o.scheduled_gap()
        self.assertEqual(evidence["state_1_after_initial_empty"], Q(27, 713))
        self.assertEqual(evidence["full_both_empty"], Q(12042433, 150994944))
        self.assertEqual(evidence["both_high_counts_zero"], Q(31218542929, 154618822656))

    def test_invalid_probability(self):
        for params in [(Q(1, 9), Q(0), Q(1)), (Q(0), Q(1), 0.9), (Q(0), Q(-1), Q(1))]:
            with self.assertRaises(ValueError):
                o.count_operator_probe(*params)


class StudyTests(unittest.TestCase):
    def setUp(self):
        self.plan = proposal("B053")
        self.pin = s.freeze(self.plan)
        self.rows = run_receipts(self.plan)

    def test_all_profiles(self):
        for profile in s.DESIGNS:
            with self.subTest(profile=profile):
                plan = proposal(profile)
                report = s.reconcile(plan, s.freeze(plan), run_receipts(plan))
                self.assertFalse(report["scientific_acceptance"])
                self.assertEqual(sum(r["clusters"] for r in report["by_stratum"].values()),
                                 len(plan["roster"]))
                self.assertEqual(report["outcomes"]["scored"],
                                 len(plan["roster"]) * len(plan["model_sha256"]) * 2)
                with self.assertRaises(ValueError):
                    s.freeze(s.template(profile))

    def test_adverse_outcomes_count_once_per_cluster(self):
        for status in s.OUTCOMES[1:]:
            rows = deepcopy(self.rows)
            for row in rows[:2]:
                row.update(outcome=status, event_failed=True, scores_sha256=None,
                           prediction_seal_sha256=None, elapsed_ms=1100)
            report = s.reconcile(self.plan, self.pin, rows)
            self.assertEqual(report["outcomes"][status], 2)
            self.assertEqual(report["by_stratum"]["complete_scene"]["failed_clusters"]["ffbbp"], 1)
            rows[0]["event_failed"] = False
            with self.assertRaises(ValueError):
                s.reconcile(self.plan, self.pin, rows)

    def test_repeated_or_exposed_clusters_and_role_conflicts(self):
        for key in ("cluster_sha256", "raw_sha256", "label_seal_sha256"):
            plan = deepcopy(self.plan)
            plan["roster"][1][key] = plan["roster"][0][key]
            with self.assertRaises(ValueError):
                s.freeze(plan)
        self.plan["excluded_roots"].append(self.plan["roster"][1]["raw_sha256"])
        with self.assertRaises(ValueError):
            s.freeze(self.plan)
        plan = proposal("B054")
        plan["roles"]["evaluator"] = plan["roles"]["inference_operator"]
        with self.assertRaises(ValueError):
            s.freeze(plan)

    def test_missing_arms_strata_and_bindings(self):
        for profile in s.DESIGNS:
            for field in ("model_sha256", "endpoints", "bindings", "roster"):
                plan = proposal(profile)
                if field == "roster":
                    plan[field].pop()
                else:
                    plan[field].popitem()
                with self.assertRaises(ValueError):
                    s.freeze(plan)

    def test_missing_duplicate_or_reused_receipts(self):
        for bad in [self.rows[:-1], self.rows + [self.rows[0]], self.rows[1:] + [self.rows[1]]]:
            with self.assertRaises(ValueError):
                s.reconcile(self.plan, self.pin, bad)
        self.rows[1]["receipt_sha256"] = self.rows[0]["receipt_sha256"]
        with self.assertRaises(ValueError):
            s.reconcile(self.plan, self.pin, self.rows)

    def test_budget_and_commitment_changes(self):
        for key, value in (("seed", False), ("elapsed_ms", 1001), ("arm", "posthoc"),
                           ("scores_sha256", {}), ("event_failed", 0), ("label_seal_sha256", None),
                           ("raw_sha256", s.digest("changed")), ("model_sha256", s.digest("changed")),
                           ("prediction_seal_sha256", None), ("plan_sha256", "0" * 64)):
            rows = deepcopy(self.rows)
            rows[0][key] = value
            with self.assertRaises(ValueError, msg=key):
                s.reconcile(self.plan, self.pin, rows)
        self.plan["budget_ms"] = 1100
        with self.assertRaises(ValueError):
            s.reconcile(self.plan, self.pin, self.rows)

    def test_duplicate_json_keys(self):
        with self.assertRaises(ValueError):
            json.loads('{"receipt":1,"receipt":2}', object_pairs_hook=s.no_duplicates)

    def test_zero_failure_planning(self):
        for m in (1, 5, 50):
            n = s.zero_failure_design(Q(1, 20), Q(1, 20), m)
            self.assertLessEqual(m * Q(19, 20)**n, Q(1, 20))
            self.assertGreater(m * Q(19, 20)**(n-1), Q(1, 20))
        self.assertEqual(s.zero_failure_design(Q(1, 20), Q(1, 20), 1), 59)
        with self.assertRaises(ValueError):
            s.zero_failure_design(Q(0), Q(1, 20), 1)
