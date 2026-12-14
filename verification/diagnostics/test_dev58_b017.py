"""Meaningful corruption controls for the B017-to-runtime adapter."""
from __future__ import annotations

import copy
from fractions import Fraction as F
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dev58_b017 as bridge


class B017Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = sorted(bridge.original.CASE_SHAS)[0]
        cls.payload, cls.geometry, cls.inputs = bridge.build_input(cls.case, 0, 2)
        cls.result = bridge.certify_partition_inference(cls.payload)
        cls.old = bridge.reference()[(cls.case, 0, 4)]

    def test_actual_api_intervals_match_original_calculator_checker_and_receipt(self):
        checked = bridge.verify_api_result(self.payload, self.inputs, self.result, self.old)
        for key, value in checked.items():
            if key != "approximate_event_probability":
                self.assertIs(value, True)

    def test_exact_native_point_weights_and_event_geometry(self):
        members = set(self.payload["events"][0]["members"])
        for cell, point, geometry, weight in zip(self.payload["cells"], self.geometry["point_evaluations"],
                                                 self.geometry["geometry"], self.payload["approximate_weights"], strict=True):
            exact = F(float.fromhex(point["route_a_likelihood_hex"]))
            self.assertEqual(exact, F(point["route_a_likelihood_exact"]))
            self.assertEqual(F(weight), F(point["representative_prior_mass"]) * exact)
            self.assertLessEqual(F(cell["likelihood"][0]), exact)
            self.assertLessEqual(exact, F(cell["likelihood"][1]))
            self.assertEqual(cell["label"] in members, geometry["event"])
            self.assertEqual(geometry["event"], F(geometry["box"][1][0]) >= F(1, 2))

    def test_false_posterior_endpoint_rejected_by_original_pivot_checker(self):
        changed = copy.deepcopy(self.result)
        changed["initial_partition_events"][0]["posterior"] = ["1", "1"]
        with self.assertRaises(ValueError):
            bridge.verify_api_result(self.payload, self.inputs, changed, self.old)

    def test_event_substitution_and_upstream_promotion_refused(self):
        for mutate in (
            lambda x: x["initial_partition_events"][0].update(members=[]),
            lambda x: x.update(upstream_enclosure_provenance_verified=True),
            lambda x: x["finite_cell_budget"].update(steps=[{"kind": "unexecuted"}]),
        ):
            changed = copy.deepcopy(self.result)
            mutate(changed)
            with self.assertRaises(ValueError):
                bridge.verify_api_result(self.payload, self.inputs, changed, self.old)

    def test_inward_rounded_bridge_refused(self):
        changed = copy.deepcopy(self.result)
        values = changed["finite_rectangle_bridge"]["target_lower"]
        values[0] = str(F(values[0]) + F(1, 1 << 16))
        with self.assertRaisesRegex(ValueError, "rounding mismatch"):
            bridge.verify_api_result(self.payload, self.inputs, changed, self.old)

    def test_approximate_normalization_corruption_refused(self):
        changed = copy.deepcopy(self.result)
        changed["finite_cell_budget"]["final_approximate_law"][0] = "0"
        with self.assertRaisesRegex(ValueError, "normalization mismatch"):
            bridge.verify_api_result(self.payload, self.inputs, changed, self.old)

    def test_unmeasured_256_cell_level_and_unknown_scope_refused(self):
        for case, field, subdivisions in ((self.case, 0, 16), (self.case, True, 2),
                                           (self.case, 2, 2), ("unadmitted", 0, 2)):
            with self.subTest(case=case, field=field, subdivisions=subdivisions), self.assertRaises(ValueError):
                bridge.build_input(case, field, subdivisions)


if __name__ == "__main__":
    unittest.main()
