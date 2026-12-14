"""Integrity controls and exact finite witnesses for the DEV58 proof edition."""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_dev58_math as check


class EditionIntegrity(unittest.TestCase):
    def test_strict_baseline_and_distinct_candidate(self):
        strict, candidate, extras, reports, manifest = check.edition()
        self.assertEqual(len(strict), 51)
        self.assertEqual([n for n in strict if strict[n] != candidate[n]], [check.sampling.SOURCE])
        self.assertEqual(sum(manifest["extra_explicit_declarations"].values()), 64)
        self.assertEqual(sum(len(x.splitlines()) for x in reports.values()), 58)
        self.assertEqual(len(extras), 3)
        for flag in ("admitted", "strict_default_replaced", "python_implementation_proved",
                     "continuous_model_certified", "independent_acceptance", "release_authorized"):
            self.assertIs(manifest[flag], False)

    def test_changed_source_and_changed_or_missing_report_are_refused(self):
        raw = (check.ROOT / check.SOURCE_PATH).read_bytes()
        expected = (check.ROOT / check.EXPECTED_PATH).read_bytes()
        check.checked_transport(raw, expected)
        for changed in (raw.replace(b"a * (hi + lo)", b"a * (hi + hi)", 1), raw + b"\n"):
            with self.assertRaisesRegex(ValueError, "changed DEV58 transport source"):
                check.checked_transport(changed, expected)
        for changed in (b"", expected.replace(b"does not depend on any axioms", b"depends on axioms: [sorryAx]", 1),
                        expected + expected.splitlines(keepends=True)[0]):
            with self.assertRaisesRegex(ValueError, "expected DEV58 report"):
                check.checked_transport(raw, changed)

    def test_comment_mask_cannot_hide_report_coverage(self):
        source = b"namespace FFBBP.Dev58Transport\ntheorem sample : True := True.intro\nend FFBBP.Dev58Transport\n"
        with self.assertRaisesRegex(ValueError, "missing, duplicate or reordered"):
            check.named(source, "FFBBP.Dev58Transport")
        with self.assertRaisesRegex(ValueError, "unadmitted proof construction"):
            check.named(source.replace(b"True.intro", b"by sorry"), "FFBBP.Dev58Transport")

    def test_native_type_and_axiom_comparison_is_not_just_name_counting(self):
        # A complete synthetic inventory isolates the comparator's failure
        # behavior. It is not accepted as a native Lean execution record.
        rows = [dict(name=f"Synthetic.n{i}", user_name=f"Synthetic.n{i}",
                     module="FFBBP.Foundations.Structural", kind="theorem", private=False,
                     unsafe=False, type="PROP_TRUE", axioms=[], value_dependencies=["True.intro"])
                for i in range(2435)]
        self.assertEqual(check.compare_baseline(rows, deepcopy(rows)), [])
        for field, value in (("type", "PROP_FALSE"), ("axioms", ["sorryAx"]),
                             ("unsafe", True), ("kind", "axiom"),
                             ("module", "FFBBP.Other")):
            changed = deepcopy(rows)
            changed[37][field] = value
            with self.assertRaisesRegex(ValueError, "native type/owner/kind/axiom mismatch"):
                check.compare_baseline(rows, changed)
        with self.assertRaisesRegex(ValueError, "missing, extra or duplicate"):
            check.compare_baseline(rows, rows[:-1])

    def test_proof_dependency_changes_cannot_escape_sampling_scope(self):
        rows = [dict(name=f"Synthetic.n{i}", user_name=f"Synthetic.n{i}",
                     module="FFBBP.Foundations.Structural", kind="theorem", private=False,
                     unsafe=False, type="PROP_TRUE", axioms=[], value_dependencies=["True.intro"])
                for i in range(2435)]
        changed = deepcopy(rows)
        changed[0]["value_dependencies"] = []
        with self.assertRaisesRegex(ValueError, "unreviewed dependency change"):
            check.compare_baseline(rows, changed)


def tv(p, q):
    return sum(abs(a - b) for a, b in zip(p, q, strict=True)) / 2


def multiply(p, kernel):
    return tuple(sum(p[i] * kernel[i][j] for i in range(len(p))) for j in range(len(p)))


class FiniteWitnesses(unittest.TestCase):
    def test_normalized_rectangle_over_all_admitted_integer_points(self):
        checked = 0
        for la, ua, lb, ub in product(range(4), repeat=4):
            if la > ua or lb > ub or not la + ub or not ua + lb:
                continue
            lower, upper = F(la, la + ub), F(ua, ua + lb)
            values = []
            for a in range(la, ua + 1):
                for b in range(lb, ub + 1):
                    if a + b:
                        value = F(a, a + b)
                        values.append(value)
                        self.assertLessEqual(lower, value)
                        self.assertLessEqual(value, upper)
                        checked += 1
            self.assertEqual((min(values), max(values)), (lower, upper))
        self.assertGreater(checked, 250)

    def test_weighted_row_error_against_actual_three_state_outputs(self):
        # The third row is never visited. It differs maximally and must
        # contribute zero, so a maximum-row allowance is strictly looser.
        p = (F(1, 4), F(3, 4), F(0))
        k = ((F(1), F(0), F(0)), (F(1, 2), F(1, 2), F(0)), (F(1), F(0), F(0)))
        r = ((F(1), F(0), F(0)), (F(1, 4), F(3, 4), F(0)), (F(0), F(0), F(1)))
        errors = [tv(a, b) for a, b in zip(k, r, strict=True)]
        allowance = sum(w * e for w, e in zip(p, errors, strict=True))
        self.assertEqual((allowance, max(errors)), (F(3, 16), F(1)))
        self.assertEqual(tv(multiply(p, k), multiply(p, r)), allowance)

    def test_transition_and_history_against_direct_rational_laws(self):
        points = [F(i, 4) for i in range(5)]
        kernels = [((a, 1 - a), (b, 1 - b)) for a, b in product(points, repeat=2)]
        checked = 0
        for q0, k, r in product(points, kernels, kernels):
            p, q = (F(1, 3), F(2, 3)), (q0, 1 - q0)
            allowance = tv(p, q)
            for _ in range(3):
                allowance += sum(w * tv(a, b) for w, a, b in zip(q, k, r, strict=True))
                p, q = multiply(p, k), multiply(q, r)
                self.assertLessEqual(tv(p, q), allowance)
                self.assertLessEqual(abs(p[0] - q[0]), allowance)
                checked += 1
        self.assertEqual(checked, 9375)

    def test_pruning_cost_and_conditioning_amplification_are_distinct(self):
        p, q = (F(1, 1000), F(1, 1000), F(998, 1000)), (F(0), F(1, 1000), F(999, 1000))
        p_cond, q_cond = (F(1, 2), F(1, 2), F(0)), (F(0), F(1), F(0))
        # Conditioning both laws can amplify TV. The prune theorem only
        # replaces Q, with target P kept fixed and full discarded mass paid.
        self.assertGreater(tv(p_cond, q_cond), 100 * tv(p, q))
        discarded = q[2]
        self.assertEqual(tv(q, q_cond), discarded)
        self.assertLessEqual(tv(p, q_cond), tv(p, q) + discarded)


if __name__ == "__main__":
    unittest.main()
