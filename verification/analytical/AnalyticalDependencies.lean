import Mathlib.Basic.Real.Basic
import Mathlib.Algebra.Order.Ring.Unbundled.Basic
import Mathlib.MeasureTheory.Constructions.Projective
import Mathlib.MeasureTheory.Function.ConditionalExpectation.Basic
import Mathlib.Probability.Kernel.CondDistrib
import Mathlib.Analysis.SpecificLimits.Basic
import Mathlib.Probability.StrongLaw

/-!
A replay probe for the heavier source-reviewed declarations. Each listed module
must have been built at the pinned mathlib revision. This file sits outside
the FFBBP default import root.
-/
#check (sq_nonneg : ∀ r : ℝ, 0 ≤ r ^ 2)
#print axioms sq_nonneg
#check MeasureTheory.ext_of_generate_finite
#print axioms MeasureTheory.ext_of_generate_finite
#check MeasureTheory.generateFrom_measurableCylinders
#print axioms MeasureTheory.generateFrom_measurableCylinders
#check MeasureTheory.isPiSystem_measurableCylinders
#print axioms MeasureTheory.isPiSystem_measurableCylinders
#check MeasureTheory.IsProjectiveLimit.unique
#print axioms MeasureTheory.IsProjectiveLimit.unique
#check ProbabilityTheory.condDistrib_ae_eq_of_measure_eq_compProd_of_measurable
#print axioms ProbabilityTheory.condDistrib_ae_eq_of_measure_eq_compProd_of_measurable
#check MeasureTheory.ae_eq_condExp_of_forall_setIntegral_eq
#print axioms MeasureTheory.ae_eq_condExp_of_forall_setIntegral_eq
#check tendsto_pow_atTop_nhds_zero_of_lt_one
#print axioms tendsto_pow_atTop_nhds_zero_of_lt_one
#check ProbabilityTheory.strong_law_ae_real
#print axioms ProbabilityTheory.strong_law_ae_real
