"""Frozen protocol, actual resource refusals and benchmark evidence controls."""
from __future__ import annotations

import copy
from fractions import Fraction as F
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dev59_benchmark as b


class BenchmarkControls(unittest.TestCase):
    def test_protocol_change_requires_a_new_version(self):
        value = b.protocol()
        value["dynamic"]["wall_seconds"] = 2.0
        with TemporaryDirectory() as folder:
            path = Path(folder) / "changed.json"
            path.write_text(json.dumps(value))
            with patch.object(b, "PROTOCOL", path):
                with self.assertRaisesRegex(ValueError, "frozen version"):
                    b.protocol()

    def test_frozen_fixtures_are_admissible_and_oracles_exact(self):
        from ffbbp.dev58_certified_inference import partition_bounds
        p = b.protocol()
        for n in p["cache"]["cell_counts"]:
            value = partition_bounds(*b.cache_fixture(n), steps=8)
            self.assertGreater(value["evidence"][0], 0)
        expected = {"linear": F(3, 5), "quadratic": F(173, 295), "signed": F(0), "low_evidence": F(9, 16)}
        for case in p["polynomial"]["cases"]:
            self.assertEqual(b.poly_exact(case), expected[case["name"]])
        q, callback, exact = b.portfolio_fixture(p["evaluation_seeds"][0], p["portfolio"])
        self.assertEqual(len(q), 4)
        self.assertEqual(len(exact), 4)
        self.assertEqual(callback(q[0], 0).target_sha256, q[0].target_sha256)

    def test_nearest_rank_summary_and_no_silent_nonfinite_drop(self):
        value = b.stats([6., 1., 5., 2., 4., 3.])
        self.assertEqual(value["median"], 3.5)
        self.assertEqual(value["p95_nearest_rank"], 6.)
        self.assertEqual(value["maximum"], 6.)
        self.assertEqual(value["count"], 6)
        self.assertIsNone(b.stats([]))
        with self.assertRaises(ValueError):
            b.stats([1., float("nan")])

    def test_dynamic_supervisor_records_completed_physical_work(self):
        p = b.protocol()
        request = dict(case="intermittent", algorithm="graph", particles=8,
                       seed=590114, warmup_seed=p["dynamic"]["initial_warmup_seed"])
        result = b.supervised_dynamic(request)
        self.assertEqual(result["status"], "OK")
        work = result["result"]["work"]
        self.assertEqual(work["target_evaluations"], 64)
        self.assertEqual(work["target_evaluations"], work["physical_target_evaluations"] + work["target_cache_hits"])
        self.assertGreater(result["peak_observed_rss_bytes"], 0)
        self.assertGreater(result["setup_seconds"], 0)
        self.assertGreater(result["warmup_seconds"], 0)

    def test_dynamic_supervisor_time_and_rss_nonpasses_are_retained(self):
        request = dict(case="intermittent", algorithm="bootstrap", particles=8, seed=590115, warmup_seed=900001)
        time_row = b.supervised_dynamic(request, wall_seconds=1e-12)
        self.assertEqual(time_row["status"], "TIME_LIMIT")
        self.assertNotIn("result", time_row)
        memory_row = b.supervised_dynamic(request, rss_bytes=1)
        self.assertEqual(memory_row["status"], "MEMORY_LIMIT")
        self.assertNotIn("result", memory_row)
        self.assertGreater(memory_row["peak_observed_rss_bytes"], memory_row["rss_bytes_limit"])

    def test_checker_rejects_source_protocol_and_qualification_changes(self):
        report = b.run([])
        self.assertTrue(b.check(report)["valid"])
        for change in (lambda r: r.__setitem__("protocol_sha256", "0" * 64),
                       lambda r: r["source_sha256"].__setitem__("runtime/source/ffbbp/dev59_budget.py", "0" * 64),
                       lambda r: r.__setitem__("all_planned_sections_executed", True),
                       lambda r: r["limits"].__setitem__("independent_study", True),
                       lambda r: r["measurement_environment"].__setitem__("dedicated_idle_host", True)):
            bad = copy.deepcopy(report)
            change(bad)
            with self.assertRaises(ValueError):
                b.check(bad)

    def test_missing_polynomial_and_dynamic_identities_are_not_completion(self):
        for section in ("polynomial", "dynamic"):
            report = b.run([])
            report["requested_sections"] = [section]
            report["sections"][section] = dict(trials=[])
            with self.assertRaisesRegex(ValueError, "incomplete"):
                b.check(report)


if __name__ == "__main__":
    unittest.main()
