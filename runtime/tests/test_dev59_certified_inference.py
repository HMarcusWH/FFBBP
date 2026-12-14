"""Exact references, mutation rejection and resource boundaries for DEV59."""
from copy import deepcopy
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "runtime/source"))
sys.path.insert(0, str(ROOT / "verification/diagnostics"))

from ffbbp.dev59_certified_inference import (
    ADAPTIVE_SCHEMA, HISTORY_SCHEMA, CertificationRefusal,
    adaptive_polynomial_inference, finite_history_inference,
)
from dev59_numerical import (
    NumericalCheckError, bernstein_reference, exact_history_witnesses,
    exact_polynomial_reference, history_fixture, polynomial_fixture,
    polynomial_value, verify_adaptive, verify_history, reset_chain_fixture,
    exact_reset_chain_reference, frac, campaign, verify_campaign, canonical,
)


def small_polynomial(name="affine"):
    payload = polynomial_fixture(name)
    payload["budget"].update(max_cells=8, max_evaluations=15, bisection_steps=24)
    return payload


def one_epoch():
    payload = history_fixture()
    payload["epochs"] = [{"name": "single", "transition": None,
                          "observation": {"kind": "missing"}, "prune": None,
                          "events": [{"name": "one", "members": ["one"]},
                                     {"name": "empty", "members": []},
                                     {"name": "all", "members": ["empty", "one"]}]}]
    return payload


class AdaptiveCertificates(unittest.TestCase):
    def test_constant_observable_and_likelihood_finish_without_refinement(self):
        payload = small_polynomial()
        payload["likelihood"] = ["3/7"]
        payload["observables"] = [{"name": "constant", "coefficients": ["-11/13"]}]
        report = adaptive_polynomial_inference(payload)
        self.assertEqual(report["status"], "CERTIFIED_TOLERANCE_MET")
        self.assertEqual(report["results"][0]["posterior"], ["-11/13", "-11/13"])
        self.assertEqual(report["results"][0]["evidence"], ["3/7", "3/7"])
        self.assertEqual(report["accounting"]["physical_cell_evaluations"], 1)
        verify_adaptive(payload, report)

    def test_exact_polynomial_references_for_signed_correlated_and_zero_cases(self):
        for name in ("affine", "signed", "correlated", "interior_zero", "concentrated", "small_evidence"):
            for strategy in ("uniform", "uncertainty"):
                with self.subTest(case=name, strategy=strategy):
                    payload = small_polynomial(name)
                    payload["strategy"] = strategy
                    report = adaptive_polynomial_inference(payload)
                    checked = verify_adaptive(payload, report)
                    self.assertTrue(checked["certified"])
                    expected = exact_polynomial_reference(payload)["posterior"]["observable"]
                    lo, hi = map(F, report["results"][0]["posterior"])
                    self.assertLessEqual(lo, expected)
                    self.assertLessEqual(expected, hi)
                    self.assertFalse(report["within_cell_independence_assumed"])

    def test_affine_exact_reference_is_seven_twelfths(self):
        self.assertEqual(exact_polynomial_reference(small_polynomial())["posterior"]["observable"], F(7, 12))

    def test_normalized_nonuniform_prior_and_multiple_observables(self):
        payload = small_polynomial("signed")
        payload["domain"] = ["-1/4", "3/4"]
        payload["density"] = [2, 1]
        payload["observables"] += [{"name": "square", "coefficients": [0, 0, 1]},
                                    {"name": "negative_constant", "coefficients": [-2]}]
        report = adaptive_polynomial_inference(payload)
        verify_adaptive(payload, report)
        self.assertEqual(report["prior_normalizer"], "9/4")
        self.assertEqual(report["results"][2]["posterior"], ["-2", "-2"])
        self.assertEqual(report["accounting"]["polynomial_range_evaluations"],
                         report["accounting"]["physical_cell_evaluations"]*5)

    def test_density_nonnegativity_can_be_resolved_by_refinement(self):
        payload = small_polynomial()
        payload["density"] = ["1/4", -1, 1]
        report = adaptive_polynomial_inference(payload)
        verify_adaptive(payload, report)
        self.assertEqual(report["trace"][0]["status"], "UNRESOLVED_NONNEGATIVITY")
        self.assertTrue(report["certificate_valid"])
        self.assertGreater(report["accounting"]["refinements"], 0)

    def test_true_negative_likelihood_stays_unresolved(self):
        payload = small_polynomial()
        payload["likelihood"] = [-1, 1]
        report = adaptive_polynomial_inference(payload)
        verify_adaptive(payload, report)
        self.assertEqual(report["status"], "UNRESOLVED_NONNEGATIVITY")
        self.assertFalse(report["certificate_valid"])
        self.assertEqual(report["results"], [])

    def test_zero_likelihood_does_not_create_a_posterior_certificate(self):
        payload = small_polynomial()
        payload["likelihood"] = [0]
        report = adaptive_polynomial_inference(payload)
        verify_adaptive(payload, report)
        self.assertEqual(report["status"], "UNRESOLVED_EVIDENCE")
        self.assertFalse(report["tolerance_met"])

    def test_common_scale_handles_extremely_small_positive_evidence(self):
        payload = small_polynomial("small_evidence")
        report = adaptive_polynomial_inference(payload)
        verify_adaptive(payload, report)
        self.assertTrue(report["certificate_valid"])
        self.assertEqual(report["rounding"]["common_likelihood_scale"], payload["likelihood"][0])
        self.assertGreater(F(report["results"][0]["evidence"][0]), 0)

    def test_precision_increases_to_restore_a_positive_floor(self):
        payload = small_polynomial()
        payload["likelihood"] = ["1/16777216", 1]
        payload["budget"].update(max_cells=1, max_evaluations=1, initial_precision_bits=4, max_precision_bits=64)
        report = adaptive_polynomial_inference(payload)
        verify_adaptive(payload, report)
        self.assertTrue(report["certificate_valid"])
        self.assertGreater(report["accounting"]["precision_increases"], 0)
        self.assertGreaterEqual(report["rounding"]["precision_bits"], 32)
        self.assertFalse(report["tolerance_met"])

    def test_insufficient_precision_records_unresolved_rounding(self):
        payload = small_polynomial()
        payload["likelihood"] = ["1/16777216", 1]
        payload["budget"].update(max_cells=1, max_evaluations=1, initial_precision_bits=4, max_precision_bits=16)
        report = adaptive_polynomial_inference(payload)
        verify_adaptive(payload, report)
        self.assertEqual(report["status"], "UNRESOLVED_ROUNDING")
        self.assertIsNone(report["rounding"])

    def test_resource_caps_have_separate_status_from_tolerance(self):
        for restriction in ({"max_cells": 1}, {"max_evaluations": 2}, {"max_depth": 0}):
            with self.subTest(restriction=restriction):
                payload = small_polynomial()
                payload["budget"].update(restriction)
                report = adaptive_polynomial_inference(payload)
                verify_adaptive(payload, report)
                self.assertEqual(report["status"], "CERTIFIED_BUDGET_EXHAUSTED")
                self.assertFalse(report["tolerance_met"])
                self.assertTrue(report["certificate_valid"])

    def test_cache_is_local_deterministic_and_accounts_for_every_request(self):
        payload = small_polynomial()
        first = adaptive_polynomial_inference(payload)
        self.assertEqual(first, adaptive_polynomial_inference(deepcopy(payload)))
        counts = first["accounting"]
        self.assertGreater(counts["cache_hits"], 0)
        self.assertEqual(counts["physical_cell_evaluations"]+counts["cache_hits"], counts["logical_cell_requests"])
        payload["likelihood"] = [4, 1]
        changed = adaptive_polynomial_inference(payload)
        self.assertNotEqual(first["input_sha256"], changed["input_sha256"])
        self.assertNotEqual(first["results"], changed["results"])
        self.assertEqual(first["implementation_sha256"], changed["implementation_sha256"])
        verify_adaptive(payload, changed)

    def test_higher_resource_budget_refines_the_same_valid_target(self):
        payload = small_polynomial("concentrated")
        low = adaptive_polynomial_inference(payload)
        payload["budget"].update(max_cells=16, max_evaluations=31)
        high = adaptive_polynomial_inference(payload)
        verify_adaptive(payload, high)
        low_width = F(low["results"][0]["posterior"][1])-F(low["results"][0]["posterior"][0])
        high_width = F(high["results"][0]["posterior"][1])-F(high["results"][0]["posterior"][0])
        self.assertLessEqual(high_width, low_width)

    def test_bernstein_reference_encloses_dense_exact_samples(self):
        checked = 0
        for coefficients in ([1], [1, -3, 2], [-2, 0, 5, -1], [0, 0, 0, 0, 1]):
            for a, b in ((F(-2), F(-1)), (F(-1, 2), F(3, 4)), (F(0), F(1))):
                lo, hi = bernstein_reference(coefficients, a, b)
                for i in range(65):
                    value = polynomial_value(coefficients, a+(b-a)*F(i, 64))
                    self.assertLessEqual(lo, value)
                    self.assertLessEqual(value, hi)
                    checked += 1
        self.assertEqual(checked, 780)

    def test_report_mutations_are_rejected(self):
        payload = small_polynomial()
        report = adaptive_polynomial_inference(payload)
        modifications = [
            lambda x: x["results"][0].update(posterior=["7/12", "7/12"]),
            lambda x: x["results"][0].update(evidence=[1, 2]),
            lambda x: x["cells"][0].update(mass="1/2"),
            lambda x: x["cells"][0].update(likelihood=[0, 0]),
            lambda x: x["rounding"]["rounded_scaled_likelihoods"][0].__setitem__(0, "1"),
            lambda x: x["accounting"].update(physical_cell_evaluations=0),
            lambda x: x.update(tolerance_met=True),
            lambda x: x.update(scientific_qualification=True),
            lambda x: x.update(input_sha256="0"*64),
            lambda x: x["target"].update(model="different"),
        ]
        for modify in modifications:
            altered = deepcopy(report)
            modify(altered)
            with self.subTest(modify=modify), self.assertRaises((NumericalCheckError, KeyError)):
                verify_adaptive(payload, altered)

    def test_input_scope_limits_and_authority_fields_refuse(self):
        mutations = [
            lambda x: x.update(release_authorized=True),
            lambda x: x.update(strategy="random"),
            lambda x: x.update(domain=[1, 0]),
            lambda x: x.update(domain=[0, float("nan")]),
            lambda x: x.update(density=[0]),
            lambda x: x.update(likelihood=[True]),
            lambda x: x.update(likelihood=[0.1]),
            lambda x: x.update(likelihood=["1e1000000"]),
            lambda x: x.update(likelihood=[str(1 << 513)]),
            lambda x: x.update(likelihood=[1]*18),
            lambda x: x["observables"].append(deepcopy(x["observables"][0])),
            lambda x: x["budget"].update(max_cells=129),
            lambda x: x["budget"].update(max_evaluations=0),
            lambda x: x["budget"].update(max_depth=True),
            lambda x: x["budget"].update(max_depth=33),
            lambda x: x["budget"].update(tolerance=0),
            lambda x: x["budget"].update(bisection_steps=65),
            lambda x: x["budget"].update(initial_precision_bits=65, max_precision_bits=64),
        ]
        for mutate in mutations:
            payload = small_polynomial()
            mutate(payload)
            with self.subTest(mutate=mutate), self.assertRaises(CertificationRefusal):
                adaptive_polynomial_inference(payload)

    def test_python_integer_string_guard_is_unchanged(self):
        before = sys.get_int_max_str_digits()
        adaptive_polynomial_inference(small_polynomial())
        self.assertEqual(sys.get_int_max_str_digits(), before)

    def test_checker_rejects_exponent_notation_before_fraction_parsing(self):
        for value in ("1e1000", "1E-1000", "1"*2601, True, 0.1):
            with self.subTest(value=str(value)[:30]), self.assertRaises(NumericalCheckError):
                frac(value)


class FiniteHistoryCertificates(unittest.TestCase):
    def test_continuous_reset_chain_has_exact_cell_kernel_semantics(self):
        payload, model = reset_chain_fixture()
        report = finite_history_inference(payload)
        verify_history(payload, report)
        reference = exact_reset_chain_reference(model, payload, report)
        self.assertEqual(reference["transition_entries_from_exact_density_integrals"], 18)
        self.assertEqual(reference["pointwise_likelihood_envelopes"], 6)
        self.assertEqual(reference["intermediate_continuous_cell_marginals"], 7)
        self.assertTrue(reference["exhaustive_compact_partitions_checked"])
        self.assertFalse(reference["continuous_to_atomic_tv_claim"])
        self.assertLess(F(reference["epochs"][-1]["certified_cell_tv_upper"]), F(1, 10))

    def test_continuous_reset_reference_rejects_wrong_kernel_or_likelihood(self):
        payload, model = reset_chain_fixture()
        report = finite_history_inference(payload)
        changed = deepcopy(payload)
        changed["epochs"][0]["transition"]["target_kernel"][0] = ["1/3"]*3
        with self.assertRaises(NumericalCheckError):
            exact_reset_chain_reference(model, changed, report)
        changed = deepcopy(payload)
        changed["epochs"][0]["observation"]["target_lower"][0] = "0"
        with self.assertRaises(NumericalCheckError):
            exact_reset_chain_reference(model, changed, report)

    def test_continuous_reset_reference_rejects_truncated_or_nonstochastic_model(self):
        payload, model = reset_chain_fixture()
        report = finite_history_inference(payload)
        changed = deepcopy(model)
        changed["epochs"][0]["partition"][-1] = "7/8"
        with self.assertRaises(NumericalCheckError):
            exact_reset_chain_reference(changed, payload, report)
        changed = deepcopy(model)
        changed["epochs"][0]["reset_densities"][0] = [2]
        with self.assertRaises(NumericalCheckError):
            exact_reset_chain_reference(changed, payload, report)

    def test_rectangular_birth_death_missing_and_small_evidence_history(self):
        payload = history_fixture()
        report = finite_history_inference(payload)
        checked = verify_history(payload, report)
        self.assertEqual(checked["epochs_checked"], 3)
        self.assertEqual([len(x["states"]) for x in report["epochs"]], [3, 2, 2])
        self.assertEqual(report["accounting"], {"epochs": 3, "transitions": 3, "transition_entries": 16,
                                               "likelihood_updates": 2, "missing_observations": 1, "pruning_operations": 1})
        self.assertGreater(F(report["epochs"][2]["operations"][1]["target_evidence_lower"]), 0)
        self.assertLess(F(report["epochs"][2]["operations"][1]["target_evidence_lower"]), F(1, 2**70))

    def test_exact_target_vertices_are_contained_after_every_operation(self):
        payload = history_fixture()
        report = finite_history_inference(payload)
        counts = exact_history_witnesses(payload, report)
        self.assertEqual(counts, {"target_histories": 128, "intermediate_marginals": 896, "event_projections": 768})

    def test_exact_matching_updates_keep_zero_error(self):
        payload = one_epoch()
        payload["initial"] = {"target_lower": [1, 2], "target_upper": [1, 2], "approximate_weights": [1, 2]}
        payload["epochs"][0]["observation"] = {"kind": "likelihood", "target_lower": [2, 3], "target_upper": [2, 3], "approximate": [2, 3]}
        report = finite_history_inference(payload)
        verify_history(payload, report)
        self.assertEqual(report["final_tv_upper"], "0")
        self.assertEqual(report["final_approximate_law"], ["1/4", "3/4"])

    def test_identical_kernel_rows_remove_prior_error(self):
        payload = one_epoch()
        payload["epochs"][0]["transition"] = {"states": payload["states"],
                                                "target_kernel": [["1/4", "3/4"]]*2,
                                                "approximate_kernel": [["1/4", "3/4"]]*2}
        report = finite_history_inference(payload)
        verify_history(payload, report)
        self.assertGreater(F(report["initial"]["tv_upper"]), 0)
        self.assertEqual(report["final_tv_upper"], "0")
        self.assertEqual(report["epochs"][0]["operations"][0]["target_contraction"], "0")

    def test_pruning_changes_approximation_and_preserves_target_event(self):
        payload = one_epoch()
        payload["epochs"][0]["prune"] = [True, False]
        report = finite_history_inference(payload)
        verify_history(payload, report)
        pruning = report["epochs"][0]["operations"][1]
        self.assertTrue(pruning["target_unchanged"])
        self.assertEqual(pruning["approximate_law"], ["1", "0"])
        self.assertEqual(pruning["discarded_mass"], "2/3")
        self.assertGreaterEqual(F(report["epochs"][0]["events"][0]["target_probability_interval"][1]), F(3, 4))

    def test_dyadic_rounding_is_upward_with_explicit_increase(self):
        payload = one_epoch()
        payload["precision_bits"] = 16
        report = finite_history_inference(payload)
        verify_history(payload, report)
        exact, rounded, increase = map(F, (report["initial"]["exact_tv_upper"], report["initial"]["tv_upper"], report["initial"]["tv_rounding_increase"]))
        self.assertEqual(rounded-exact, increase)
        self.assertGreaterEqual(increase, 0)
        self.assertLess(increase, F(1, 2**16))
        self.assertEqual((rounded*2**16).denominator, 1)

    def test_empty_and_full_events_remain_exact_at_large_error(self):
        payload = one_epoch()
        payload["epochs"][0]["prune"] = [True, False]
        report = finite_history_inference(payload)
        self.assertEqual(report["epochs"][0]["events"][1]["target_probability_interval"], ["0", "0"])
        self.assertEqual(report["epochs"][0]["events"][2]["target_probability_interval"], ["1", "1"])

    def test_independent_checker_rejects_duplicate_members_as_full_event(self):
        payload = one_epoch()
        payload["initial"] = {"target_lower": [1, 2], "target_upper": [1, 2], "approximate_weights": [1, 2]}
        report = finite_history_inference(payload)
        self.assertEqual(report["epochs"][0]["events"][0]["target_probability_interval"], ["2/3", "2/3"])
        payload["epochs"][0]["events"][0]["members"] = ["one", "one"]
        report["input_sha256"] = sha256(canonical(payload)).hexdigest()
        report["epochs"][0]["events"][0].update(members=["one", "one"], target_probability_interval=["1", "1"])
        with self.assertRaises(CertificationRefusal):
            finite_history_inference(payload)
        with self.assertRaisesRegex(NumericalCheckError, "distinct current state labels"):
            verify_history(payload, report)

    def test_128_epoch_low_evidence_history_and_missing_interleaving(self):
        payload = one_epoch()
        payload["initial"] = {"target_lower": [1, 2], "target_upper": [1, 2], "approximate_weights": [1, 2]}
        template = payload["epochs"][0]
        payload["epochs"] = []
        for i in range(128):
            epoch = deepcopy(template)
            epoch["name"] = f"epoch-{i}"
            if i % 2:
                epoch["observation"] = {"kind": "likelihood", "target_lower": ["1/1267650600228229401496703205376"]*2,
                                        "target_upper": ["1/1267650600228229401496703205376"]*2,
                                        "approximate": ["1/1267650600228229401496703205376"]*2}
            payload["epochs"].append(epoch)
        report = finite_history_inference(payload)
        verify_history(payload, report)
        self.assertEqual(report["accounting"]["epochs"], 128)
        self.assertEqual(report["final_tv_upper"], "0")
        self.assertEqual(report["final_approximate_law"], ["1/3", "2/3"])

    def test_likelihood_normalization_can_amplify_error(self):
        payload = one_epoch()
        payload["initial"] = {"target_lower": [9999, 1], "target_upper": [9999, 2], "approximate_weights": [9999, 1]}
        payload["epochs"][0]["observation"] = {"kind": "likelihood", "target_lower": [1, 1000], "target_upper": [1, 1000], "approximate": [1, 1000]}
        report = finite_history_inference(payload)
        verify_history(payload, report)
        self.assertGreater(F(report["final_tv_upper"]), 100*F(report["initial"]["tv_upper"]))

    def test_zero_approximate_evidence_and_unresolved_target_floor_refuse(self):
        for observation in (
            {"kind": "likelihood", "target_lower": [1, 1], "target_upper": [1, 1], "approximate": [0, 0]},
            {"kind": "likelihood", "target_lower": [0, 0], "target_upper": [1, 1], "approximate": [1, 1]},
        ):
            payload = one_epoch()
            payload["epochs"][0]["observation"] = observation
            with self.assertRaises(CertificationRefusal):
                finite_history_inference(payload)

    def test_exact_rational_growth_refuses_without_changing_guard(self):
        payload = one_epoch()
        payload["initial"] = {"target_lower": [1, 1], "target_upper": [1, 1], "approximate_weights": [1, 1]}
        value = (1 << 500) + 1
        observation = {"kind": "likelihood", "target_lower": [str(value), str(value+2)],
                       "target_upper": [str(value), str(value+2)], "approximate": [str(value), str(value+2)]}
        payload["epochs"] = [{"name": f"large-{i}", "transition": None, "observation": observation, "prune": None, "events": []} for i in range(16)]
        before = sys.get_int_max_str_digits()
        with self.assertRaises(CertificationRefusal):
            finite_history_inference(payload)
        self.assertEqual(sys.get_int_max_str_digits(), before)

    def test_empty_history_returns_initial_certificate(self):
        payload = one_epoch()
        payload["epochs"] = []
        report = finite_history_inference(payload)
        verify_history(payload, report)
        self.assertEqual(report["final_tv_upper"], report["initial"]["tv_upper"])

    def test_history_metadata_and_numeric_mutations_fail_independent_check(self):
        payload = history_fixture()
        report = finite_history_inference(payload)
        for modify in (
            lambda x: x.update(final_tv_upper="0"),
            lambda x: x["epochs"][0]["operations"][0].update(target_contraction="0"),
            lambda x: x["epochs"][0]["operations"][1].update(target_evidence_lower="1000"),
            lambda x: x["epochs"][0]["operations"][2].update(target_unchanged=False),
            lambda x: x["epochs"][1]["events"][0].update(target_probability_interval=["0", "0"]),
            lambda x: x["accounting"].update(transition_entries=0),
            lambda x: x.update(joint_path_law_certified=True),
            lambda x: x.update(release_authorized=True),
        ):
            altered = deepcopy(report)
            modify(altered)
            with self.subTest(modify=modify), self.assertRaises(NumericalCheckError):
                verify_history(payload, altered)

    def test_invalid_finite_dimensions_types_and_extra_claims_refuse(self):
        mutations = [
            lambda x: x.update(release_authorized=True),
            lambda x: x["states"][1].update(label="empty"),
            lambda x: x["states"][1].update(cardinality=-1),
            lambda x: x["initial"].update(target_lower=[0, 0]),
            lambda x: x["initial"].update(target_upper=[0, 0]),
            lambda x: x["initial"].update(approximate_weights=[1, True]),
            lambda x: x["epochs"][0]["transition"]["target_kernel"][0].__setitem__(0, "1/2"),
            lambda x: x["epochs"][0]["transition"].update(target_kernel=[[1, 0]]),
            lambda x: x["epochs"][0].update(prune=[False, False, False]),
            lambda x: x["epochs"][0].update(prune=[1, 1, 0]),
            lambda x: x["epochs"][1]["observation"].update(authorized=True),
            lambda x: x["epochs"][1]["events"][0].update(members=["two"]),
            lambda x: x["epochs"][1]["events"][0].update(members=["one", "one"]),
            lambda x: x["epochs"][1].update(name=x["epochs"][0]["name"]),
            lambda x: x.update(precision_bits=True),
            lambda x: x.update(precision_bits=257),
            lambda x: x.update(epochs=[x["epochs"][0]]*129),
        ]
        for mutate in mutations:
            payload = history_fixture()
            mutate(payload)
            with self.subTest(mutate=mutate), self.assertRaises(CertificationRefusal):
                finite_history_inference(payload)


class CompleteCampaignChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.receipt = campaign()

    def test_complete_source_bound_campaign_passes(self):
        self.assertTrue(verify_campaign(self.receipt))
        self.assertEqual(self.receipt["summary"]["adaptive_runs"], 12)
        self.assertEqual(self.receipt["summary"]["tolerance_met_runs"], 7)

    def test_summary_census_and_qualification_mutations_are_rejected(self):
        for mutate in (
            lambda x: x["summary"].update(adaptive_runs=1200),
            lambda x: x["polynomial_cases"].pop(),
            lambda x: x["polynomial_cases"].__setitem__(1, deepcopy(x["polynomial_cases"][0])),
            lambda x: x.update(finite_histories=[]),
            lambda x: x.update(continuous_cell_histories=[]),
            lambda x: x["qualification"].update(independent_external_review=True),
            lambda x: x["polynomial_cases"][0]["input"]["budget"].update(tolerance="1"),
        ):
            altered = deepcopy(self.receipt)
            mutate(altered)
            with self.subTest(mutate=mutate), self.assertRaises(NumericalCheckError):
                verify_campaign(altered)

    def test_standalone_verification_does_not_import_producer(self):
        with tempfile.TemporaryDirectory(prefix="ffbbp-dev59-check-") as temporary:
            path = Path(temporary)/"receipt.json"
            path.write_text(json.dumps(self.receipt))
            checker = ROOT/"verification/diagnostics/dev59_numerical.py"
            script = """import importlib.abc, runpy, sys
class RejectProducerImport(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname == 'ffbbp' or fullname.startswith('ffbbp.'):
            raise AssertionError('standalone checker attempted a producer import')
sys.meta_path.insert(0, RejectProducerImport())
checker, receipt = sys.argv[1:]
sys.argv = [checker, '--verify-only', '--output', receipt]
runpy.run_path(checker, run_name='__main__')
"""
            completed = subprocess.run([sys.executable, "-I", "-B", "-c", script, str(checker), str(path)],
                                       capture_output=True, text=True, timeout=30)
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertEqual(json.loads(completed.stdout)["mode"], "VERIFY_ONLY")


if __name__ == "__main__":
    unittest.main()
