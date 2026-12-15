"""Regression cases for probability laws versus their dictionary encodings."""
from fractions import Fraction as F
import unittest

from ffbbp.common import Refusal
from ffbbp.finite_quotient import check_quotient


class Reduction(unittest.TestCase):
    states = (0, 1)
    kernel = {s: {0: "1/2", 1: "1/2"} for s in (0, 1)}
    observations = {s: {"x": 1} for s in (0, 1)}

    def test_colliding_keys_cannot_return_a_half_mass_row(self):
        for mapping in ({0: 0, 1: "0"}, {0: (1,), 1: "(1,)"}):
            with self.assertRaisesRegex(Refusal, "collide"):
                check_quotient(self.states, self.kernel, self.observations, mapping)

    def test_valid_table_and_intervention_are_stochastic(self):
        identity = {0: {0: 1, 1: 0}, 1: {0: 0, 1: 1}}
        result = check_quotient(self.states, self.kernel, self.observations,
                                {0: 0, 1: 1}, interventions={"stay": identity})
        self.assertTrue(result["joint_observation_transition_preservation"])
        for test in (result["baseline"], result["interventions"]["stay"]):
            table = test["reduced_transition_if_valid"]
            self.assertEqual(set(table), {"0", "1"})
            for row in table.values():
                self.assertEqual(set(row), set(table))
                self.assertEqual(sum(map(F, row.values())), 1)
        self.assertEqual(result["baseline"]["reduced_transition_if_valid"]["0"]["1"], "1/2")
        self.assertEqual(result["interventions"]["stay"]["reduced_transition_if_valid"]["0"]["1"], "0")

    def test_omitting_zero_is_measure_preserving(self):
        for left, right in (({"x": 1}, {"x": 1, "y": 0}), ({"x": 1, "a": 0}, {"x": 1, "b": "0/3"})):
            result = check_quotient(self.states, self.kernel, {0: left, 1: right}, {0: "z", 1: "z"})
            self.assertEqual(result["baseline"]["reduced_transition_if_valid"], {"z": {"z": "1"}})

    def test_tiny_positive_atoms_remain_distinct(self):
        eps = F(1, 10**400)
        obs = {0: {"x": 1}, 1: {"x": 1-eps, "y": eps}}
        result = check_quotient(self.states, self.kernel, obs, {0: "a", 1: "a"})
        self.assertFalse(result["baseline"]["passes"])
        self.assertEqual(result["baseline"]["witnesses"][0]["type"], "observation")

    def test_invalid_fractions_refuse_before_comparison(self):
        with self.assertRaises(Refusal):
            check_quotient(self.states, self.kernel, {0: {"x": "1/0"}, 1: {"x": 1}}, {0: 1, 1: 1})
