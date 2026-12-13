"""Independent exact finite oracles for the DEV54 budget composition rules."""
from __future__ import annotations

import copy
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "source"))
from ffbbp.dev54_finite_bounds import (
    FiniteBoundRefusal, INPUT_SCHEMA, UnresolvedEvidence, compose_finite_budget,
    likelihood_bound, normalize, normalized_event_interval, posterior_box,
    pruning_bound, rational, total_variation, transition_bound,
)


def oracle_normalize(weights):
    total = sum(weights)
    return tuple(F(x) / total for x in weights)


def oracle_tv(first, second):
    return sum(abs(x - y) for x, y in zip(first, second)) / 2


def oracle_transition(law, kernel):
    return tuple(sum(law[i] * kernel[i][j] for i in range(len(law))) for j in range(len(law)))


def fixture():
    return {
        "schema": INPUT_SCHEMA,
        "labels": ["a", "b", "c"],
        "initial": {"target_lower": [1, 2, 1], "target_upper": [1, 2, 1],
                    "approximate_weights": [1, 1, 1]},
        "steps": [
            {"kind": "transition",
             "target_kernel": [["19/20", "1/25", "1/100"],
                               ["9/10", "9/100", "1/100"],
                               ["17/20", "7/50", "1/100"]],
             "approximate_kernel": [["949/1000", "41/1000", "1/100"],
                                    ["899/1000", "91/1000", "1/100"],
                                    ["849/1000", "141/1000", "1/100"]]},
            {"kind": "likelihood", "target_lower": [2, 3, 4],
             "target_upper": [2, 3, 4], "approximate": ["2001/1000", "2999/1000", 4]},
            {"kind": "prune", "keep": [True, True, False]},
        ],
        "events": [{"name": "first", "members": ["a"]},
                   {"name": "removed", "members": ["c"]},
                   {"name": "all", "members": ["a", "b", "c"]},
                   {"name": "empty", "members": []}],
    }


class RationalInputTests(unittest.TestCase):
    def test_float_is_exact_binary_value(self):
        self.assertEqual(rational(0.1), F.from_float(0.1))
        self.assertNotEqual(rational(0.1), rational("0.1"))

    def test_types_and_bad_numbers_refuse(self):
        for value in (True, False, None, [], {}, float("inf"), float("nan"),
                      "NaN", "1/0", "garbage", "1e999999999", 1 << 5000):
            with self.subTest(value=repr(value)[:50]), self.assertRaises(FiniteBoundRefusal):
                rational(value)

    def test_zero_and_negative_weights_refuse(self):
        with self.assertRaises(UnresolvedEvidence):
            normalize([0, 0])
        for weights in ([], [1, -1], [True, 1], [1] * 129):
            with self.subTest(weights=weights[:3]), self.assertRaises(FiniteBoundRefusal):
                normalize(weights)

    def test_extreme_positive_weights_do_not_overflow(self):
        self.assertEqual(normalize(["1e1000", "3e1000"]), (F(1, 4), F(3, 4)))
        self.assertEqual(normalize(["1e-1000", "3e-1000"]), (F(1, 4), F(3, 4)))

    def test_laws_are_not_silently_renormalized(self):
        with self.assertRaises(FiniteBoundRefusal):
            total_variation([1, 1], [F(1, 2), F(1, 2)])
        with self.assertRaises(FiniteBoundRefusal):
            total_variation([1, 0], [1])


class PosteriorRectangleTests(unittest.TestCase):
    def test_zero_lower_total_and_reversed_boxes_refuse(self):
        with self.assertRaises(UnresolvedEvidence):
            posterior_box([0, 0], [1, 1])
        for low, high in (([1, 2], [1, 1]), ([1], [1, 2]), ([-1, 2], [1, 3])):
            with self.subTest(low=low), self.assertRaises(FiniteBoundRefusal):
                posterior_box(low, high)

    def test_all_event_extrema_and_tv_are_attained(self):
        # 6^3 weight rectangles, five references, and every endpoint law.
        choices = [(0, 0), (0, 1), (0, 2), (1, 1), (1, 3), (2, 3)]
        references = [(F(1), F(0), F(0)), (F(0), F(1), F(0)),
                      (F(0), F(0), F(1)), (F(1, 3),) * 3,
                      (F(1, 4), F(1, 2), F(1, 4))]
        checked = 0
        for intervals in product(choices, repeat=3):
            lower = tuple(x[0] for x in intervals)
            upper = tuple(x[1] for x in intervals)
            if sum(lower) == 0:
                continue
            endpoint_laws = [oracle_normalize(weights) for weights in product(*intervals)]
            for event in product((False, True), repeat=3):
                values = [sum(x for x, use in zip(law, event) if use) for law in endpoint_laws]
                self.assertEqual(normalized_event_interval(lower, upper, event), (min(values), max(values)))
            for reference in references:
                result = posterior_box(lower, upper, reference)
                worst = max(oracle_tv(law, reference) for law in endpoint_laws)
                self.assertEqual(result["tv_upper"], worst)
                self.assertEqual(oracle_tv(oracle_normalize(result["witness_weights"]), reference), worst)
                checked += 1
        self.assertEqual(checked, 945)

    def test_interior_weights_also_enclosed(self):
        lower, upper = [0, 1, 0], [2, 3, 4]
        reference = (F(1, 4), F(1, 2), F(1, 4))
        result = posterior_box(lower, upper, reference)
        for weights in product(*[tuple(F(l) + F(k, 4) * (u-l) for k in range(5))
                                 for l, u in zip(lower, upper)]):
            law = oracle_normalize(weights)
            self.assertLessEqual(oracle_tv(law, reference), result["tv_upper"])
            for value, low, high in zip(law, result["lower"], result["upper"]):
                self.assertLessEqual(low, value)
                self.assertLessEqual(value, high)

    def test_large_box_is_explicitly_nontight(self):
        result = posterior_box([1] * 13, [2] * 13, (F(1, 13),) * 13)
        self.assertEqual(result["tv_method"], "COMPONENT_BOX_UPPER_BOUND")
        self.assertNotIn("witness_weights", result)
        for weights in ([1] * 13, [2] * 13, [1] * 6 + [2] * 7):
            self.assertLessEqual(oracle_tv(oracle_normalize(weights), (F(1, 13),) * 13), result["tv_upper"])

    def test_large_point_box_is_exact(self):
        result = posterior_box([1] * 13, [1] * 13, [1] + [0] * 12)
        self.assertEqual(result["tv_method"], "EXACT_POINT_LAW")
        self.assertEqual(result["tv_upper"], F(12, 13))

    def test_component_zero_and_empty_events(self):
        result = posterior_box([0, 1], [0, 2], [0, 1])
        self.assertEqual(result["lower"], (0, 1))
        self.assertEqual(result["upper"], (0, 1))
        self.assertEqual(result["tv_upper"], 0)
        self.assertEqual(normalized_event_interval([0, 1], [0, 2], [False, False]), (0, 0))
        self.assertEqual(normalized_event_interval([0, 1], [0, 2], [True, True]), (1, 1))


class CompositionTests(unittest.TestCase):
    def test_all_two_state_kernel_pairs_and_laws(self):
        rows = [(F(i, 3), 1-F(i, 3)) for i in range(4)]
        kernels = list(product(rows, repeat=2))
        laws = [(F(i, 4), 1-F(i, 4)) for i in range(5)]
        checked = 0
        for p, q in product(laws, repeat=2):
            for target, approximate in product(kernels, repeat=2):
                result = transition_bound(oracle_tv(p, q), q, target, approximate)
                self.assertEqual(result["approximate_law"], oracle_transition(q, approximate))
                actual = oracle_tv(oracle_transition(p, target), oracle_transition(q, approximate))
                self.assertLessEqual(actual, result["tv_upper"])
                self.assertLessEqual(result["weighted_kernel_error"], result["uniform_kernel_error"])
                checked += 1
        self.assertEqual(checked, 6400)

    def test_common_kernel_can_erase_prior_error(self):
        kernel = [[F(1, 3), F(2, 3)]] * 2
        result = transition_bound(1, [1, 0], kernel, kernel)
        self.assertEqual(result["tv_upper"], 0)

    def test_inaccessible_kernel_error_has_zero_weight(self):
        result = transition_bound(0, [1, 0], [[1, 0], [1, 0]], [[1, 0], [0, 1]])
        self.assertEqual(result["uniform_kernel_error"], 1)
        self.assertEqual(result["weighted_kernel_error"], 0)
        self.assertEqual(result["tv_upper"], 0)

    def test_kernel_contracts_refuse_invalid_inputs(self):
        for delta, q, k, l in ((True, [1, 0], [[1, 0], [0, 1]], [[1, 0], [0, 1]]),
                                (0, [1, 0], [[1, 0]], [[1, 0], [0, 1]]),
                                (0, [1, 0], [[1, 1], [0, 1]], [[1, 0], [0, 1]])):
            with self.subTest(delta=delta, k=k), self.assertRaises(FiniteBoundRefusal):
                transition_bound(delta, q, k, l)

    def test_likelihood_perturbations_against_all_endpoint_laws(self):
        laws = [(F(i, 4), 1-F(i, 4)) for i in range(5)]
        boxes = [([0, 1], [1, 3]), ([1, 0], [3, 1]), ([1, 2], [2, 3]),
                 ([1, 1], [1, 1]), ([0, 1], [0, 1])]
        proposed = [(0, 1), (1, 0), (1, 1), (1, 3), (3, 1)]
        checked, refused = 0, 0
        for p, q in product(laws, repeat=2):
            for (low, high), g in product(boxes, proposed):
                try:
                    result = likelihood_bound(oracle_tv(p, q), q, low, high, g)
                except UnresolvedEvidence:
                    refused += 1
                    continue
                for likelihood in product(*[(F(l), F(l+h, 2), F(h)) for l, h in zip(low, high)]):
                    weights = tuple(x*y for x, y in zip(p, likelihood))
                    evidence = sum(weights)
                    self.assertLessEqual(result["target_evidence_lower"], evidence)
                    self.assertLessEqual(evidence, result["target_evidence_upper"])
                    posterior = oracle_normalize(weights)
                    approximate = oracle_normalize([x*y for x, y in zip(q, g)])
                    self.assertEqual(result["approximate_law"], approximate)
                    self.assertLessEqual(oracle_tv(posterior, approximate), result["tv_upper"])
                    checked += 1
        self.assertGreater(checked, 3000)
        self.assertGreater(refused, 100)

    def test_conditioning_amplifies_error(self):
        p = (F(999, 1000), F(1, 1000))
        q = (F(998, 1000), F(2, 1000))
        likelihood = (F(1, 1000), F(1))
        delta = oracle_tv(p, q)
        result = likelihood_bound(delta, q, likelihood, likelihood, likelihood)
        actual = oracle_tv(oracle_normalize([x*y for x, y in zip(p, likelihood)]), result["approximate_law"])
        self.assertGreater(actual, 100 * delta)
        self.assertGreater(result["tv_upper"], delta)
        self.assertLessEqual(actual, result["tv_upper"])

    def test_tiny_but_positive_evidence_is_exact(self):
        result = likelihood_bound("1/10", ["1/2", "1/2"], ["1e-1000"]*2,
                                  ["1e-1000"]*2, ["1e-1000"]*2)
        self.assertEqual(result["tv_upper"], F(1, 10))
        self.assertEqual(result["target_evidence_lower"], F("1e-1000"))

    def test_possible_zero_evidence_refuses(self):
        with self.assertRaises(UnresolvedEvidence):
            likelihood_bound(1, [F(1, 2)]*2, [0, 1], [0, 1], [0, 1])
        with self.assertRaises(UnresolvedEvidence):
            likelihood_bound(0, [1, 0], [1, 1], [1, 1], [0, 1])
        with self.assertRaises(FiniteBoundRefusal):
            likelihood_bound(0, [1, 0], [1, 1], [0, 1], [1, 1])

    def test_pruning_cost_is_exact_with_zero_prior_error(self):
        q = (F(1, 8), F(3, 8), F(1, 2))
        for mask in product((False, True), repeat=3):
            if not any(mask):
                with self.assertRaises(UnresolvedEvidence):
                    pruning_bound(0, q, mask)
                continue
            result = pruning_bound(0, q, mask)
            self.assertEqual(result["discarded_mass"], oracle_tv(q, result["approximate_law"]))
            self.assertEqual(result["tv_upper"], result["discarded_mass"])
            self.assertEqual(pruning_bound(1, q, mask)["tv_upper"], 1)

    def test_masks_and_tv_inputs_are_checked(self):
        for value in (-1, 2, True, "nan"):
            with self.subTest(value=value), self.assertRaises(FiniteBoundRefusal):
                pruning_bound(value, [1, 0], [True, False])
        for mask in ([1, 0], [True], "ab"):
            with self.subTest(mask=mask), self.assertRaises(FiniteBoundRefusal):
                pruning_bound(0, [1, 0], mask)


class BudgetReplayTests(unittest.TestCase):
    def test_whole_sequence_against_an_independent_target(self):
        data = fixture()
        before = copy.deepcopy(data)
        report = compose_finite_budget(data)
        self.assertEqual(data, before)
        p = oracle_normalize([1, 2, 1])
        kernel = [[F(x) for x in row] for row in data["steps"][0]["target_kernel"]]
        p = oracle_transition(p, kernel)
        p = oracle_normalize([x*y for x, y in zip(p, (2, 3, 4))])
        q = tuple(map(F, report["final_approximate_law"]))
        self.assertLessEqual(oracle_tv(p, q), F(report["final_tv_upper"]))
        for event in report["events"]:
            actual = sum(x for x, label in zip(p, data["labels"]) if label in event["members"])
            lower, upper = map(F, event["target_probability_interval"])
            self.assertLessEqual(lower, actual)
            self.assertLessEqual(actual, upper)
        self.assertEqual(report["scope"], "SUPPLIED_EXACT_FINITE_LAWS")
        self.assertFalse(report["scientific_qualification"])
        self.assertFalse(report["upstream_enclosure_provenance_verified"])
        self.assertEqual(report["programme_release"], "DENY_FULL_RELEASE")

    def test_intervals_remain_conditional(self):
        data = fixture()
        data["initial"]["target_lower"] = ["9/10", "19/10", "9/10"]
        data["initial"]["target_upper"] = ["11/10", "21/10", "11/10"]
        report = compose_finite_budget(data)
        self.assertEqual(report["scope"], "SUPPLIED_FINITE_INTERVAL_FAMILIES")
        self.assertFalse(report["upstream_enclosure_provenance_verified"])
        self.assertFalse(report["continuous_to_atomic_tv_certified"])

    def test_input_identity_and_no_caller_acceptance(self):
        data = fixture()
        report = compose_finite_budget(data)
        changed = copy.deepcopy(data)
        changed["initial"]["target_lower"][0] = 1.0
        changed["initial"]["target_upper"][0] = 1.0
        new = compose_finite_budget(changed)
        self.assertNotEqual(report["input_sha256"], new["input_sha256"])
        self.assertEqual(report["final_tv_upper"], new["final_tv_upper"])
        data["certified"] = True
        with self.assertRaises(FiniteBoundRefusal):
            compose_finite_budget(data)

    def test_labels_shapes_and_events_refuse(self):
        mutations = [lambda d: d.update(labels=["a", "a", "c"]),
                     lambda d: d["initial"].update(approximate_weights=[1, 1]),
                     lambda d: d["steps"].append({"kind": "identity"}),
                     lambda d: d["events"].append({"name": "first", "members": ["a"]}),
                     lambda d: d["events"].append({"name": "bad", "members": ["z"]}),
                     lambda d: d["events"].append({"name": "bad", "members": ["a", "a"]})]
        for mutation in mutations:
            data = fixture()
            mutation(data)
            with self.subTest(data=data), self.assertRaises(FiniteBoundRefusal):
                compose_finite_budget(data)

    def test_large_intermediate_denominators_refuse_before_decimal_conversion(self):
        likelihood = ["1/" + str(2**4000 + offset) for offset in (1, 3, 7, 9)]
        data = {"schema": INPUT_SCHEMA, "labels": list("abcd"),
                "initial": {"target_lower": [1]*4, "target_upper": [1]*4,
                            "approximate_weights": [1]*4},
                "steps": [{"kind": "likelihood", "target_lower": likelihood,
                           "target_upper": likelihood, "approximate": likelihood}],
                "events": []}
        before = sys.get_int_max_str_digits()
        with self.assertRaisesRegex(FiniteBoundRefusal, "arithmetic result limit"):
            compose_finite_budget(data)
        self.assertEqual(sys.get_int_max_str_digits(), before)


if __name__ == "__main__":
    unittest.main()
