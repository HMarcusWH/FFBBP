"""Mutation, resource, exact-oracle and route-parity tests for WP06."""
from copy import deepcopy
from fractions import Fraction as F
import json
from pathlib import Path
import random
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import campaign as c
from ffbbp.dev60_performance import infer_cached, polynomial_moments
from ffbbp.dev59_certified_inference import CertificationRefusal
from ffbbp.advance_dynamic import demo_model, infer
from ffbbp.common import Refusal, BudgetExceeded
from scripts.advance_dynamic_benchmark import fixtures


class Moments(unittest.TestCase):
    def checked(self, payload):
        report = polynomial_moments(payload)
        c.verify_moments(payload, report)
        return report

    def test_complete_historical_census(self):
        data = c.polynomials()
        self.assertEqual(data["numerical"]["original"],
                         {"CERTIFIED_TOLERANCE_MET": 7, "CERTIFIED_BUDGET_EXHAUSTED": 5})
        self.assertEqual(data["numerical"]["successor"], {"CERTIFIED_TOLERANCE_MET": 12})
        self.assertEqual(data["matched_budget"]["successor"], {"CERTIFIED_TOLERANCE_MET": 24})

    def test_signed_observables_and_shifted_domains(self):
        rng = random.Random(600612)
        for i in range(32):
            payload = c.numeric.polynomial_fixture()
            a = rng.randint(-7, 3)
            payload["domain"] = [a, a+rng.randint(1, 7)]
            # Squares with an added positive floor. An interior Bernstein
            # control may be negative even though the polynomial is positive.
            for key in ("density", "likelihood"):
                x, y = rng.randint(-3, 5), rng.randint(-4, 4)
                payload[key] = [1+x*x, 2*x*y, y*y]
            payload["strategy"] = ("uniform", "uncertainty")[i % 2]
            payload["observables"].append(dict(name="signed", coefficients=[
                str(F(rng.randint(-6, 6), rng.randint(1, 8))) for _ in range(i % 17 + 1)]))
            self.assertTrue(self.checked(payload)["tolerance_met"])

    def test_maximum_degree_and_observable_count(self):
        p = c.numeric.polynomial_fixture()
        p.update(density=list(range(1, 18)), likelihood=list(range(17, 0, -1)),
                 observables=[dict(name=f"g{i}", coefficients=[-i]+list(range(1, 17)))
                              for i in range(16)])
        result = self.checked(p)
        self.assertEqual(len(result["results"]), 16)
        self.assertEqual(result["accounting"]["product_terms"], 9265)
        p["observables"].append(dict(name="extra", coefficients=[1]))
        with self.assertRaises(CertificationRefusal):
            polynomial_moments(p)

    def test_negative_signs_and_zero_evidence_have_no_posterior(self):
        for likelihood, expected in (([-1], "UNRESOLVED_NONNEGATIVITY"), ([0], "UNRESOLVED_EVIDENCE")):
            p = c.numeric.polynomial_fixture()
            p["likelihood"] = likelihood
            r = self.checked(p)
            self.assertEqual(r["status"], expected)
            self.assertEqual(r["results"], [])
            self.assertFalse(r["certificate_valid"])

    def test_missing_one_child_or_depth_refuses_without_overrun(self):
        for key, value in (("max_cells", 1), ("max_depth", 0), ("max_evaluations", 2)):
            p = c.numeric.polynomial_fixture("interior_zero")
            p["budget"][key] = value
            r = self.checked(p)
            self.assertEqual(r["status"], "UNRESOLVED_NONNEGATIVITY")
            self.assertEqual(r["accounting"]["physical_cell_evaluations"], 1)

    def test_precision_increases_and_failure_are_real(self):
        p = c.numeric.polynomial_fixture()
        p["budget"].update(tolerance="1/1024", initial_precision_bits=4, max_precision_bits=8)
        r = self.checked(p)
        self.assertEqual(r["status"], "CERTIFIED_BUDGET_EXHAUSTED")
        self.assertTrue(r["certificate_valid"])
        self.assertEqual(r["accounting"]["precision_bits"], 8)
        p["budget"]["max_precision_bits"] = 16
        self.assertTrue(self.checked(p)["tolerance_met"])

    def test_arithmetic_limits_and_schema(self):
        for field, value in (("density", [False]), ("likelihood", [0.2]), ("domain", [1, 0]),
                             ("density", [0]), ("likelihood", [2**512]), ("release", True)):
            p = c.numeric.polynomial_fixture()
            p[field] = value
            with self.assertRaises(CertificationRefusal):
                polynomial_moments(p)
        p = c.numeric.polynomial_fixture()
        p.update(domain=[0, 2**510], likelihood=[1] * 17)
        with self.assertRaises(CertificationRefusal):
            polynomial_moments(p)

    def test_report_mutations(self):
        p = c.numeric.polynomial_fixture("interior_zero")
        for change in (lambda r: r["cells"].pop(), lambda r: r.update(release_authorized=True),
                       lambda r: r["cells"][0].update(joint_mass="1/2"),
                       lambda r: r["accounting"].update(product_terms=0),
                       lambda r: r["results"][0].update(exact="2/3"), lambda r: r.update(evidence="2"),
                       lambda r: r.update(status="UNRESOLVED_EVIDENCE"),
                       lambda r: r["split_domains"].clear()):
            r = self.checked(p)
            change(r)
            with self.assertRaises(ValueError):
                c.verify_moments(p, r)


class TransitionReuse(unittest.TestCase):
    def test_parity_and_no_caller_mutation(self):
        m = demo_model(continuous=False)
        old = vars(m.group).copy()
        for case in fixtures().values():
            for route in ("graph", "bootstrap"):
                settings = c.b._dynamic_configuration(route, 48)
                before = infer(m, case, seed=920004, **settings)
                after, cache = infer_cached(m, case, seed=920004, **settings)
                self.assertEqual(c.b.canonical(before), c.b.canonical(after))
                self.assertGreater(cache["group_kernel"]["hits"], 0)
                self.assertEqual(vars(m.group), old)

    def test_one_invocation_cache_scope(self):
        args = demo_model(continuous=False), fixtures()["mixed"]
        config = c.b._dynamic_configuration("graph", 32)
        r1 = infer_cached(*args, seed=920005, **config)
        r2 = infer_cached(*args, seed=920005, **config)
        self.assertEqual(r1, r2)
        self.assertGreater(r2[1]["population_kernel"]["misses"], 0)

    def test_model_and_work_limits(self):
        case = fixtures()["intermittent"]
        settings = c.b._dynamic_configuration("graph", 32)
        with self.assertRaises(Refusal):
            infer_cached(demo_model(continuous=True), case, seed=1, **settings)
        for limit in (dict(max_evaluations=255), dict(max_draws=1)):
            for route in (infer, infer_cached):
                with self.assertRaises(BudgetExceeded):
                    route(demo_model(continuous=False), case, seed=920004, **settings, **limit)


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.receipt = json.loads(c.RECEIPT.read_bytes())

    def test_successor_reduction(self):
        self.assertEqual(c.check(self.receipt)["summary"]["pairs"], 180)

    def test_mutated_evidence(self):
        for change in (lambda r: r["trials"].pop(),
                       lambda r: r["trials"][0]["direct"]["request"].update(seed=920002),
                       lambda r: r["trials"][0]["cached"].update(result_sha256="0"*64),
                       lambda r: r["trials"][0]["cached"]["cache"]["group_kernel"].update(misses=0),
                       lambda r: r["frozen_protocol_reexecution"]["particles"].update(graph=0),
                       lambda r: r["scope"].update(guaranteed_latency=True),
                       lambda r: r["trials"][42]["cached"].update(solver_seconds=1.1)):
            r = deepcopy(self.receipt)
            change(r)
            with self.assertRaises(ValueError):
                c.check(r)


if __name__ == "__main__":
    unittest.main()
