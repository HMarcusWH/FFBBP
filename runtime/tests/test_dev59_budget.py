"""Finite transcript, allocation, cache identity and resource controls."""
from __future__ import annotations

import copy
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
import random
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "source"))
from ffbbp import dev59_budget as b
from ffbbp import dev58_certified_inference as p


def query(name="a", *, costs=(1, 1, 1), weight=1):
    return b.FiniteQuery(name, sha256(name.encode()).hexdigest(),
                         (F(1, 2), F(1, 3), F(1, 6)),
                         ((1, 4), (2, 5), (1, 6)),
                         ((-2, 1), (-1, 3), (0, 4)), costs, weight)


def oracle(q, i):
    f = sum(q.likelihoods[i]) / 2
    g = sum(q.observables[i]) / 2
    return b.CellObservation(q.binding, q.target_sha256, i, f, g)


class Cache(unittest.TestCase):
    def test_exact_parity_and_no_mutable_alias(self):
        cache = b.PartitionBoundsCache()
        q = query()
        args = ([(v, v) for v in q.masses], q.likelihoods, q.observables)
        expected = p.partition_bounds(*args, steps=32)
        self.assertEqual(cache.compute(*args, steps=32), expected)
        self.assertEqual(cache.compute(*args, steps=32), expected)
        result = cache.compute(*args, steps=32)
        result["posterior"] = (F(0), F(0))
        self.assertEqual(cache.compute(*args, steps=32), expected)
        self.assertEqual(cache.stats()["physical_solver_calls"], 1)
        self.assertEqual(cache.stats()["hits"], 3)

    def test_every_precision_and_numeric_field_is_in_key(self):
        cache = b.PartitionBoundsCache()
        q = query()
        args = [[(v, v) for v in q.masses], list(q.likelihoods), list(q.observables)]
        cache.compute(*args, steps=20)
        cache.compute(*args, steps=21)
        args[1][0] = (1, 5)
        cache.compute(*args, steps=20)
        args[2][0] = (-3, 1)
        cache.compute(*args, steps=20)
        args[0] = [(F(1, 3), F(1, 3))] * 3
        cache.compute(*args, steps=20)
        self.assertEqual(cache.stats()["hits"], 0)
        self.assertEqual(cache.stats()["physical_solver_calls"], 5)

    def test_disabled_tiny_and_lru_caps(self):
        q = query()
        args = ([(v, v) for v in q.masses], q.likelihoods, q.observables)
        for kwargs in (dict(max_entries=0), dict(max_serialized_bytes=0), dict(max_serialized_bytes=1)):
            cache = b.PartitionBoundsCache(**kwargs)
            self.assertEqual(cache.compute(*args, steps=12), cache.compute(*args, steps=12))
            self.assertEqual(cache.stats()["entries"], 0)
            self.assertEqual(cache.stats()["hits"], 0)
        cache = b.PartitionBoundsCache(max_entries=1)
        for steps in (12, 13, 12):
            cache.compute(*args, steps=steps)
        self.assertEqual(cache.stats()["evictions"], 2)
        self.assertEqual(cache.stats()["entries"], 1)

    def test_forbidden_types_do_not_inherit_a_cache_hit(self):
        cache = b.PartitionBoundsCache()
        good = ([(1, 1)], [(1, 1)], [(0, 1)])
        cache.compute(*good)
        for bad in ([(1., 1)], [(True, 1)], [("1e0", 1)]):
            with self.assertRaises((b.AllocationRefusal, p.PartitionRefusal)):
                cache.compute(bad, good[1], good[2])
        self.assertEqual(cache.stats()["hits"], 0)

    def test_refusals_never_become_cached_certificates(self):
        cache = b.PartitionBoundsCache()
        for _ in range(2):
            with self.assertRaises(p.PartitionRefusal):
                cache.compute([(1, 1)], [(0, 1)], [(0, 1)])
        self.assertEqual(cache.stats()["entries"], 0)
        self.assertEqual(cache.stats()["physical_solver_calls"], 2)


class Allocation(unittest.TestCase):
    def test_zero_budget_and_exact_completion(self):
        qs = [query("a"), query("b", weight=2)]
        zero = b.allocate(qs, oracle, budget=0, steps=16)
        self.assertEqual(zero["status"], "BUDGET_EXHAUSTED")
        self.assertEqual(zero["callback_attempts"], 0)
        complete = b.allocate(qs, oracle, budget=6, steps=16)
        self.assertEqual(complete["status"], "COMPLETE")
        self.assertEqual(complete["weighted_width"], "0")
        self.assertTrue(b.verify_allocation(qs, complete))
        for q, result in zip(qs, complete["final"]):
            values = [oracle(q, i) for i in range(len(q.masses))]
            z = sum(m * v.likelihood for m, v in zip(q.masses, values))
            exact = sum(m * v.likelihood * v.observable for m, v in zip(q.masses, values)) / z
            self.assertEqual(result["posterior"], [str(exact)] * 2)

    def test_unequal_costs_never_overspend(self):
        qs = [query("a", costs=(5, 2, 3)), query("b", costs=(3, 1, 4))]
        for strategy in ("round_robin", "width_per_cost"):
            for budget in range(20):
                result = b.allocate(qs, oracle, budget=budget, strategy=strategy, steps=8)
                self.assertLessEqual(result["logical_units_spent"], budget)
                self.assertEqual(result["logical_units_spent"], sum(row["cost"] for row in result["transcript"]))
                self.assertTrue(b.verify_allocation(qs, result))

    def test_replay_preserves_all_intervals_and_target(self):
        qs = [query("a"), query("b"), query("c")]
        for strategy in ("round_robin", "width_per_cost"):
            a = b.allocate(qs, oracle, budget=7, strategy=strategy, steps=16)
            z = b.allocate(qs, oracle, budget=7, strategy=strategy, steps=16)
            self.assertEqual(a, z)
            self.assertEqual(a["target_sha256"], [q.target_sha256 for q in qs])

    def test_callback_identity_enclosure_and_exception_fail_closed(self):
        q = query()
        bad = [lambda qq, i: b.CellObservation("0" * 64, qq.target_sha256, i, 2, 0),
               lambda qq, i: b.CellObservation(qq.binding, "0" * 64, i, 2, 0),
               lambda qq, i: b.CellObservation(qq.binding, qq.target_sha256, i + 1, 2, 0),
               lambda qq, i: b.CellObservation(qq.binding, qq.target_sha256, i, 100, 0),
               lambda qq, i: b.CellObservation(qq.binding, qq.target_sha256, i, 2, 100),
               lambda qq, i: b.CellObservation(qq.binding, qq.target_sha256, i, 2., 0),
               lambda qq, i: None]
        def throws(qq, i):
            raise RuntimeError("synthetic callback refusal")
        for fn in bad + [throws]:
            result = b.allocate([q], fn, budget=3, steps=12)
            self.assertEqual(result["status"], "REFUSED")
            self.assertEqual(result["logical_units_spent"], 1)
            self.assertEqual(result["successful_callback_calls"], 0)
            self.assertTrue(b.verify_allocation([q], result))

    def test_invalid_queries_and_ood_are_refused(self):
        q = query()
        for change in (dict(masses=(1, 1, 1)), dict(masses=(True, 0, 0)),
                       dict(likelihoods=((0, 1),) * 3), dict(costs=(0, 1, 1)),
                       dict(costs=(1., 1, 1)), dict(weight=0), dict(target_sha256="unknown"),
                       dict(observables=((3, 2),) * 3)):
            attrs = dict(q.__dict__)
            attrs.update(change)
            with self.assertRaises(b.AllocationRefusal):
                b.FiniteQuery(**attrs)
        for kwargs in (dict(budget=True), dict(budget=-1), dict(budget=1048577),
                       dict(budget=3, strategy="trained_unknown_model"), dict(budget=3, steps=0)):
            with self.assertRaises(b.AllocationRefusal):
                b.allocate([q], oracle, **kwargs)
        with self.assertRaises(b.AllocationRefusal):
            b.allocate([q, q], oracle, budget=3)
        with self.assertRaises(b.AllocationRefusal):
            b.allocate([{}], oracle, budget=3)

    def test_refused_callback_must_be_the_actual_next_policy_selection(self):
        qs = [query("a"), query("b")]
        for strategy in ("round_robin", "width_per_cost"):
            def failing(q, i):
                raise RuntimeError("synthetic refusal")
            good = b.allocate(qs, failing, budget=3, strategy=strategy, steps=12)
            self.assertTrue(b.verify_allocation(qs, good))
            bad = copy.deepcopy(good)
            bad["refusal"]["query"] = 1 - bad["refusal"]["query"]
            with self.assertRaisesRegex(b.AllocationRefusal, "declared policy"):
                b.verify_allocation(qs, bad)

    def test_result_parser_rejects_noncanonical_notation_before_fraction(self):
        q = query()
        report = b.allocate([q], oracle, budget=0, steps=12)
        for text in ("1e2", "1.0", "00", "-0", "2/2", "+1", "1/01", " 1"):
            bad = copy.deepcopy(report)
            bad["initial"][0]["posterior"][0] = text
            with self.assertRaises(b.AllocationRefusal):
                b.verify_allocation([q], bad)

    def test_checker_detects_tampered_target_budget_values_and_scope(self):
        qs = [query("a"), query("b")]
        good = b.allocate(qs, oracle, budget=5, steps=12)
        mutations = [lambda r: r["target_sha256"].__setitem__(0, "0" * 64),
                     lambda r: r.__setitem__("logical_units_spent", 0),
                     lambda r: r.__setitem__("logical_budget", 4),
                     lambda r: r.__setitem__("physical_callback_calls", 0),
                     lambda r: r.__setitem__("weighted_width", "0"),
                     lambda r: r["limits"].__setitem__("independent_acceptance", True),
                     lambda r: r["transcript"][0].__setitem__("observable", "999"),
                     lambda r: r["transcript"][0].__setitem__("cost", 0),
                     lambda r: r["transcript"][0].__setitem__("certified_width_reduction", "999"),
                     lambda r: r["final"][0].__setitem__("posterior", ["999", "999"]),
                     lambda r: r["cache_delta"].__setitem__("logical_requests", 0),
                     lambda r: r.__setitem__("status", "COMPLETE")]
        for mutation in mutations:
            candidate = copy.deepcopy(good)
            mutation(candidate)
            with self.assertRaises((b.AllocationRefusal, p.PartitionRefusal)):
                b.verify_allocation(qs, candidate)

    def test_exhaustive_selected_cell_truth_inside_all_intervals(self):
        rng = random.Random(590108)
        for trial in range(24):
            qs = [query("a"), query("b", weight=F(3, 2))]
            truth = {}
            for q in qs:
                truth[q.binding] = [(F(rng.randint(0, 8), 8) * (f1 - f0) + f0,
                                     F(rng.randint(0, 8), 8) * (g1 - g0) + g0)
                                    for (f0, f1), (g0, g1) in zip(q.likelihoods, q.observables)]
            def reveal(q, i):
                ff, gg = truth[q.binding][i]
                return b.CellObservation(q.binding, q.target_sha256, i, ff, gg)
            for strategy in ("round_robin", "width_per_cost"):
                result = b.allocate(qs, reveal, budget=trial % 7, strategy=strategy, steps=12)
                for q, bound in zip(qs, result["final"]):
                    values = truth[q.binding]
                    exact = sum(m * ff * gg for m, (ff, gg) in zip(q.masses, values))
                    exact /= sum(m * ff for m, (ff, gg) in zip(q.masses, values))
                    self.assertLessEqual(F(bound["posterior"][0]), exact)
                    self.assertLessEqual(exact, F(bound["posterior"][1]))


if __name__ == "__main__":
    unittest.main()
