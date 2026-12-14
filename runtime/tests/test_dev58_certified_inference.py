"""Independent exact oracles and refusal controls for the optional cell API."""
import copy
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "source"))
from ffbbp.dev58_certified_inference import (
    INPUT_SCHEMA, PartitionRefusal, certify_partition_inference, partition_bounds,
    verify_partition_result,
)


def example():
    return {
        "schema": INPUT_SCHEMA,
        "target": {"model": "synthetic-two-cells", "observation": "epoch-1", "partition": "left-right"},
        "cells": [
            {"label": "left", "prior_mass": ["1/4", "3/4"], "likelihood": [1, 2]},
            {"label": "right", "prior_mass": ["1/4", "3/4"], "likelihood": [2, 3]},
        ],
        "approximate_weights": [1, 2],
        "steps": [
            {"kind": "transition", "target_kernel": [["3/4", "1/4"], ["1/2", "1/2"]],
             "approximate_kernel": [["7/10", "3/10"], ["2/5", "3/5"]]},
            {"kind": "likelihood", "target_lower": [2, 3], "target_upper": [2, 3], "approximate": [2, "29/10"]},
            {"kind": "prune", "keep": [True, False]},
        ],
        "events": [{"name": "right", "members": ["right"]}, {"name": "all", "members": ["left", "right"]},
                   {"name": "empty", "members": []}],
    }


def normalize(values):
    return [v / sum(values) for v in values]


def contains(value, interval):
    lo, hi = map(F, interval)
    return lo <= value <= hi


class PartitionOracles(unittest.TestCase):
    def test_exact_finite_microstates_enclosed_without_within_cell_independence(self):
        # Two microstates per cell. Likelihood and observable may be maximally
        # positively or negatively correlated, so using midpoint products fails.
        checked = 0
        mass = [(F(1, 4), F(3, 4))] * 2
        likelihood = [(1, 3), (2, 4)]
        observable = [(-2, 1), (0, 3)]
        result = partition_bounds(mass, likelihood, observable)
        for p in (F(1, 4), F(1, 2), F(3, 4)):
            for split_a, split_b in product((F(0), F(1, 3), F(1)), repeat=2):
                weights = [p * split_a, p * (1-split_a), (1-p)*split_b, (1-p)*(1-split_b)]
                for f in product((1, 3), (1, 3), (2, 4), (2, 4)):
                    for g in product((-2, 1), (-2, 1), (0, 3), (0, 3)):
                        evidence = sum(w*l for w, l in zip(weights, f))
                        actual = sum(w*l*v for w, l, v in zip(weights, f, g)) / evidence
                        self.assertTrue(contains(evidence, result["evidence"]))
                        self.assertTrue(contains(actual, result["posterior"]))
                        checked += 1
        self.assertEqual(checked, 6912)

    def test_three_cell_simplex_grid_and_signed_observables(self):
        masses = [(F(0), F(1, 2)), (F(1, 4), F(3, 4)), (F(0), F(3, 4))]
        likes = [(1, 4), (2, 3), (1, 2)]
        observable = [(-3, -1), (0, 1), (2, 5)]
        result = partition_bounds(masses, likes, observable, steps=32)
        checked = 0
        for p in product((F(i, 4) for i in range(5)), repeat=3):
            if sum(p) != 1 or any(not a <= w <= b for w, (a, b) in zip(p, masses)):
                continue
            for f, g in product(product(*likes), product(*observable)):
                z = sum(w*l for w, l in zip(p, f))
                value = sum(w*l*x for w, l, x in zip(p, f, g)) / z
                self.assertTrue(contains(z, result["evidence"]))
                self.assertTrue(contains(value, result["posterior"]))
                checked += 1
        self.assertGreater(checked, 300)

    def test_normalization_recovers_positive_evidence_with_zero_coordinate_lowers(self):
        result = partition_bounds([(0, 1), (0, 1)], [(1, 2), (1, 2)], [(0, 0), (1, 1)])
        self.assertEqual(result["evidence"], (1, 2))
        self.assertEqual(result["posterior"], (0, 1))

    def test_point_law_and_constant_observable(self):
        for value in (F(-4, 3), F(0), F(1), F(13, 7)):
            result = partition_bounds([(F(1, 3), F(1, 3)), (F(2, 3), F(2, 3))],
                                      [(2, 2), (3, 3)], [(value, value)] * 2)
            self.assertEqual(result["evidence"], (F(8, 3), F(8, 3)))
            self.assertEqual(result["posterior"], (value, value))

    def test_pivot_checker_rejects_wrong_evidence_or_inward_endpoint(self):
        args = ([(F(1, 4), F(3, 4))] * 2, [(1, 1), (1, 1)], [(0, 0), (1, 1)])
        result = partition_bounds(*args)
        self.assertTrue(verify_partition_result(*args, result))
        for field, interval in (("evidence", (F(1, 2), F(1))), ("evidence", (F(1), F(2))),
                                ("posterior", (F(1, 3), F(3, 4))), ("posterior", (F(1, 4), F(2, 3)))):
            changed = copy.deepcopy(result)
            changed[field] = interval
            with self.subTest(field=field, interval=interval), self.assertRaises(PartitionRefusal):
                verify_partition_result(*args, changed)

    def test_invalid_boxes_and_unresolved_evidence_refuse(self):
        cases = [([], [], []), ([(0, 1)], [(0, 0)], [(0, 1)]),
                 ([(0, "1/2")], [(1, 2)], [(0, 1)]),
                 ([(1, 1)], [(2, 1)], [(0, 1)]),
                 ([(1, 1)], [(-1, 1)], [(0, 1)]),
                 ([(True, 1)], [(1, 2)], [(0, 1)]),
                 ([(1., 1)], [(1, 2)], [(0, 1)]),
                 ([(1, 1)], [(1 << 513, 1 << 514)], [(0, 1)]),
                 ([(1, 1)], [("1e100000", 2)], [(0, 1)]),
                 ([(1, 1)], [(1, 2)], [(0, 1)] * 2)]
        for args in cases:
            with self.subTest(args=repr(args)[:160]), self.assertRaises(PartitionRefusal):
                partition_bounds(*args)
        for steps in (True, 0, -1, 129, 2.5):
            with self.assertRaises(PartitionRefusal):
                partition_bounds([(1, 1)], [(1, 1)], [(0, 1)], steps=steps)


class InferenceBridge(unittest.TestCase):
    def test_actual_cell_laws_survive_transition_likelihood_and_pruning(self):
        payload = example()
        result = certify_partition_inference(payload)
        budget = result["finite_cell_budget"]
        checked = 0
        for p, f, g in product((F(1, 4), F(3, 8), F(1, 2), F(5, 8), F(3, 4)),
                               (F(1), F(3, 2), F(2)), (F(2), F(5, 2), F(3))):
            law = normalize([p*f, (1-p)*g])
            self.assertTrue(contains(law[1], result["initial_partition_events"][0]["posterior"]))
            for index, step in enumerate(payload["steps"]):
                if step["kind"] == "transition":
                    matrix = [[F(x) for x in row] for row in step["target_kernel"]]
                    law = [sum(law[i]*matrix[i][j] for i in range(2)) for j in range(2)]
                elif step["kind"] == "likelihood":
                    law = normalize([q*F(l) for q, l in zip(law, step["target_lower"])])
                # Pruning changes Q only; the true target law remains intact.
                recorded = budget["steps"][index]
                q = list(map(F, recorded["approximate_law"]))
                actual_tv = sum(abs(a-b) for a, b in zip(law, q)) / 2
                self.assertLessEqual(actual_tv, F(recorded["tv_upper"]))
            self.assertTrue(contains(law[1], budget["events"][0]["target_probability_interval"]))
            checked += 1
        self.assertEqual(checked, 45)

    def test_initial_normalized_cell_interval_can_be_tighter_than_relaxation(self):
        payload = example()
        payload["steps"] = []
        for cell in payload["cells"]:
            cell["likelihood"] = [1, 1]
        result = certify_partition_inference(payload)
        direct = list(map(F, result["initial_partition_events"][0]["posterior"]))
        finite = list(map(F, result["finite_cell_budget"]["events"][0]["target_probability_interval"]))
        self.assertEqual(direct, [F(1, 4), F(3, 4)])
        self.assertLessEqual(finite[0], direct[0])
        self.assertGreaterEqual(finite[1], direct[1])

    def test_bridge_has_separate_positive_floor_requirement(self):
        payload = example()
        for cell in payload["cells"]:
            cell["prior_mass"] = [0, 1]
        with self.assertRaisesRegex(PartitionRefusal, "rectangular evidence floor"):
            certify_partition_inference(payload)

    def test_outward_bridge_contains_every_original_weight_endpoint(self):
        payload = example()
        payload["steps"] = []
        result = certify_partition_inference(payload)
        bridge = result["finite_rectangle_bridge"]
        scale = F(bridge["common_positive_scale"])
        raw_lower = [F(c["prior_mass"][0]) * F(c["likelihood"][0]) for c in payload["cells"]]
        raw_upper = [F(c["prior_mass"][1]) * F(c["likelihood"][1]) for c in payload["cells"]]
        self.assertEqual(scale, sum(raw_upper))
        self.assertEqual(bridge["precision_bits"], 16)
        for lo, hi, raw_lo, raw_hi in zip(bridge["target_lower"], bridge["target_upper"], raw_lower, raw_upper):
            self.assertLessEqual(F(lo), raw_lo / scale)
            self.assertGreaterEqual(F(hi), raw_hi / scale)
            self.assertEqual((F(lo) * (1 << 16)).denominator, 1)
            self.assertEqual((F(hi) * (1 << 16)).denominator, 1)
        self.assertIs(bridge["rounded_rectangle_is_relaxation"], True)
        self.assertIs(bridge["direct_partition_intervals_rounded"], False)

    def test_outward_rounding_that_loses_positive_floor_refuses(self):
        payload = example()
        payload["cells"][0]["likelihood"] = [0, 1]
        payload["cells"][1]["likelihood"] = [str(F(1, 1 << 40))] * 2
        # The exact coupled and raw rectangular evidence floors are positive.
        # Every rounded lower endpoint becomes zero, so the bridge must refuse.
        with self.assertRaisesRegex(PartitionRefusal, "positive rounded evidence floor"):
            certify_partition_inference(payload)

    def test_64_and_128_cell_budgets_retain_target_and_bit_limit(self):
        for count in (64, 128):
            with self.subTest(cells=count):
                labels = [f"cell_{i}" for i in range(count)]
                likelihoods = [(1 + F(i, count+1), 2 + F(i*i, count*count+1)) for i in range(count)]
                payload = {"schema": INPUT_SCHEMA,
                           "target": {"model": "many-cells", "observation": "synthetic", "partition": str(count)},
                           "cells": [{"label": label, "prior_mass": [str(F(1, count))]*2,
                                      "likelihood": [str(a), str(b)]}
                                     for label, (a, b) in zip(labels, likelihoods)],
                           "approximate_weights": [str(F(1, i+1)) for i in range(count)],
                           "steps": [], "events": [{"name": "first_half", "members": labels[:count//2]}]}
                result = certify_partition_inference(payload)
                target = normalize([(a+b)/2 for a, b in likelihoods])
                finite = result["finite_cell_budget"]
                approximate = list(map(F, finite["final_approximate_law"]))
                bound = F(finite["final_tv_upper"])
                self.assertLessEqual(sum(abs(a-b) for a, b in zip(target, approximate))/2, bound)
                self.assertLessEqual(max(bound.numerator.bit_length(), bound.denominator.bit_length()), 4096)
                self.assertTrue(contains(sum(target[:count//2]), finite["events"][0]["target_probability_interval"]))

    def test_report_hashes_change_with_named_input_and_do_not_attest_premises(self):
        payload = example()
        original = certify_partition_inference(payload)
        self.assertEqual(original, certify_partition_inference(copy.deepcopy(payload)))
        payload["target"]["observation"] = "epoch-2"
        revised = certify_partition_inference(payload)
        self.assertNotEqual(original["input_sha256"], revised["input_sha256"])
        self.assertEqual(original["implementation_sha256"], revised["implementation_sha256"])
        for field in ("upstream_enclosure_provenance_verified", "cell_kernel_semantics_verified",
                      "continuous_to_atomic_tv_certified", "default_runtime_route_changed",
                      "scientific_qualification", "release_authorized"):
            self.assertIs(original[field], False)

    def test_identifiers_dimensions_and_self_authorization_refuse(self):
        for modify in (
            lambda x: x.update(release_authorized=True),
            lambda x: x["cells"][1].update(label="left"),
            lambda x: x["target"].update(verified=True),
            lambda x: x["target"].update(partition=""),
            lambda x: x["events"][0].update(members=["missing"]),
            lambda x: x["events"][0].update(members=["right", "right"]),
            lambda x: x["events"][1].update(name="right"),
            lambda x: x["cells"][0].update(likelihood=[float("nan"), 2]),
        ):
            payload = example()
            modify(payload)
            with self.assertRaises(PartitionRefusal):
                certify_partition_inference(payload)


if __name__ == "__main__":
    unittest.main()
