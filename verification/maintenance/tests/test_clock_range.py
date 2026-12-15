"""Tail regressions for the discrete and continuous synthetic clock laws."""
from math import fsum
import os
import sys
import unittest

if "FFBBP_DEV61_SOURCE" in os.environ:
    sys.path.insert(0, os.environ["FFBBP_DEV61_SOURCE"])

from ffbbp import d24ba_native_joint as base
from ffbbp import d24bb_registered_clock as discrete
from ffbbp import d24bc_continuous_clock as continuous
from ffbbp import d24bc_source_authority as source


class ClockRangeTests(unittest.TestCase):
    def setUp(self):
        self.native = {f: base.native_case(f, "ACTIVE") for f in base.FAMILIES}

    def discrete_report(self, mark, kind):
        obs = discrete.make_clock_source("UNAVAILABLE", reading=mark, count=8)
        return discrete.calculate(self.native, obs, kind=kind)[0]

    def continuous_report(self, mark, kind):
        raw = source.create_unsigned_source(b_status="UNAVAILABLE", mark_a=mark, count_a=8)
        obs = source.sign_source(raw, source.test_signer_only())
        return continuous.calculate(self.native, obs, kind=kind,
                                    trust_registry=source.test_trust_registry())[0]

    def test_out_of_range_evidence(self):
        # The conditional normalizer is positive, while multiplying by
        # the base evidence loses the entire joint density at mark 8.
        for law, report in ((discrete, self.discrete_report), (continuous, self.continuous_report)):
            for kind in (discrete.MODEL_KIND if law is discrete else continuous.KINDS):
                with self.subTest(kind=kind):
                    with self.assertRaisesRegex(law.Refusal, "NUMERIC_INCONCLUSIVE: clock evidence"):
                        report(8, kind)

    def test_bayes_factor_declines_unrepresentable_evidence(self):
        obs = discrete.make_clock_source("UNAVAILABLE", reading=8, count=8)
        with self.assertRaisesRegex(discrete.Refusal, "NUMERIC_INCONCLUSIVE: clock evidence"):
            discrete.compare_models(self.native, obs)

    def test_nearby_representable_evidence(self):
        # B is unavailable, so marginalizing its extra clock is neutral.
        for kinds, report in ((discrete.MODEL_KIND, self.discrete_report),
                              (continuous.KINDS, self.continuous_report)):
            a, b = [report(7.6, kind) for kind in kinds]
            for row in (a, b):
                self.assertGreaterEqual(row["evidence_density"], sys.float_info.min)
                self.assertAlmostEqual(fsum(row["clock_posterior"].values()), 1, delta=5e-12)
            self.assertAlmostEqual(a["evidence_density"] / b["evidence_density"], 1, delta=5e-12)
            self.assertAlmostEqual(a["posterior_marginals"]["F1_HIGH"],
                                   b["posterior_marginals"]["F1_HIGH"], delta=5e-12)


if __name__ == "__main__":
    unittest.main()
