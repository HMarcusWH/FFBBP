# Analytical proof preflight for Batches 13–15

The pinned Lean 4.35.0 compiler checked a general commutative-ring identity and three rational results leading to the two-endpoint squared-loss bound. In each of these four declarations the kernel reported `propext`, `Classical.choice` and `Quot.sound`. Two existing order lemmas loaded in the same environment, `le_total` and `le_antisymm`, both reported empty axiom sets. The project can evaluate the conventional proofs separately under its existing documentary classification. [Checked source](AnalyticalPreflight.lean) · [Compiler transcript](compiled-axioms.txt)

The toolchain identifies Lean commit `eb6cafb7290e8bd5f2937522d8d804f58f02bafc`. The project manifest requests Mathlib tag `v4.35.0` at `56a005855ea17e0b0958f73ec801ae140b0a1679`. The dependency checkout resolved to that commit. The locally available compiled modules included Mathlib's linear-order definitions and Lean's rational arithmetic.

## Batch 13 · real-valued squared risk

For endpoints a,b and an estimate x the algebraic proof gives

$$
2((x-a)^2+(x-b)^2)=(a-b)^2+(2x-a-b)^2.
$$

For real x, the last square is nonnegative. Multiply by the nonnegative atom weights of one finite probability law and sum using their total of one. The two expected endpoint losses have sum at least (a−b)²/2. Their maximum therefore reaches at least (a−b)²/4. Choosing the constant midpoint (a+b)/2 gives exactly (a−b)²/4 at both endpoints. These implications require a common law for the two risks. The rational declarations in the local compiler transcript give the pointwise inequality and the endpoint alternative. The companion real probe expresses the two weighted-sum statements with an explicit finite index set and normalization premise. [Standalone real, measure and limit probe](HostedAnalyticalPreflight.lean)

For the real specialization the pinned source declares a strict ordered ring, linear order and field on ℝ. Its general `sq_nonneg` theorem proves nonnegativity for squares in a linearly ordered semiring with the stated order-compatibility hypotheses. The product algebra and the measure/normalization premises for an expected value remain distinct obligations. [Real instances](https://github.com/leanprover-community/mathlib4/blob/56a005855ea17e0b0958f73ec801ae140b0a1679/Mathlib/Basic/Real/Basic.lean#L359) · [Square nonnegativity](https://github.com/leanprover-community/mathlib4/blob/56a005855ea17e0b0958f73ec801ae140b0a1679/Mathlib/Algebra/Order/Ring/Unbundled/Basic.lean#L608)

## Batch 14 · equality of probability measures and conditional objects

| Source declaration | Hypotheses and conclusion | FFBBP application |
| --- | --- | --- |
| `MeasureTheory.ext_of_generate_finite` | Two measures agree on a generating π-system and on the whole space. The first measure is finite. The conclusion is measure equality. | Equal cylinder probabilities suffice after establishing the generating class and total masses. [Source](https://github.com/leanprover-community/mathlib4/blob/56a005855ea17e0b0958f73ec801ae140b0a1679/Mathlib/MeasureTheory/Measure/Typeclasses/Finite.lean#L458) |
| `MeasureTheory.IsProjectiveLimit.unique` | Two product-space measures project to the same family of finite-dimensional finite measures for every finite coordinate set. The result equates the product-space measures. | Supply actual equal finite marginals. For a sequence indexed by naturals, a finite set of coordinates is contained in a sufficiently long prefix. The remaining correspondence is to show equality after projecting that prefix onto the finite set. [Definition and theorem](https://github.com/leanprover-community/mathlib4/blob/56a005855ea17e0b0958f73ec801ae140b0a1679/Mathlib/MeasureTheory/Constructions/Projective.lean#L115) |
| `ProbabilityTheory.condDistrib_ae_eq_of_measure_eq_compProd_of_measurable` | With finite input measure, measurable history and outcome, nonempty standard Borel outcome space, finite comparison kernel and the joint-law disintegration identity, conditional kernels agree almost everywhere under the history marginal. | M02.04 requires a common marginal and a common disintegration identity for each conditional law. The result allows versions to differ on null histories. [Source](https://github.com/leanprover-community/mathlib4/blob/56a005855ea17e0b0958f73ec801ae140b0a1679/Mathlib/Probability/Kernel/CondDistrib.lean#L148) |
| `MeasureTheory.ae_eq_condExp_of_forall_setIntegral_eq` | On a sub-σ-algebra with σ-finite trimmed measure, an integrable f and an a.e. strongly measurable comparison g in the complete real normed target satisfy a.e. equality to the conditional expectation if the localized integrability and set-integral conditions hold. | M06.01 additionally requires finite second moments and the tower and expansion identities for conditional variance. [Source](https://github.com/leanprover-community/mathlib4/blob/56a005855ea17e0b0958f73ec801ae140b0a1679/Mathlib/MeasureTheory/Function/ConditionalExpectation/Basic.lean#L253) |

The projective-limit proof in the pinned source applies both `MeasureTheory.isPiSystem_measurableCylinders` and `MeasureTheory.generateFrom_measurableCylinders`. This supplies concrete correspondence between a generating class and the product σ-algebra. [π-system](https://github.com/leanprover-community/mathlib4/blob/56a005855ea17e0b0958f73ec801ae140b0a1679/Mathlib/MeasureTheory/Constructions/Cylinders.lean#L331) · [Generation](https://github.com/leanprover-community/mathlib4/blob/56a005855ea17e0b0958f73ec801ae140b0a1679/Mathlib/MeasureTheory/Constructions/Cylinders.lean#L362)

## Batch 15 · geometric limits and the strong law

For the M05.04 probability expression 1−(1−ε)ⁿ, a fixed integer n gives limit zero as ε tends to zero by continuity. For fixed 0 < ε ≤ 1, the base 1−ε is nonnegative and strictly below one. `tendsto_pow_atTop_nhds_zero_of_lt_one` then gives limit one for the probability as n grows. Each limit fixes the other quantity. A uniform-in-n convergence assertion would require a different statement. [Power limit](https://github.com/leanprover-community/mathlib4/blob/56a005855ea17e0b0958f73ec801ae140b0a1679/Mathlib/Analysis/SpecificLimits/Basic.lean#L189)

`ProbabilityTheory.strong_law_ae_real` assumes integrability of the first real-valued random variable, pairwise independence and identical distributions. It yields almost-sure convergence of the empirical mean to the expectation. For M07.02 the proposed instantiation uses the fair-coin indicators and the resulting limit of the log-likelihood ratio. M11.02 compares pointwise sign recovery with a distinct supremum over near-boundary parameters. A strong-law instance alone settles only the frequency limit for each fixed law. [Strong law](https://github.com/leanprover-community/mathlib4/blob/56a005855ea17e0b0958f73ec801ae140b0a1679/Mathlib/Probability/StrongLaw.lean#L598)

## Local terminal status

The lightweight probe compiled with exit 0 under Lean 4.35.0. Direct imports of the heavy real, projective-measure, conditional-distribution, conditional-expectation, specific-limits and strong-law modules each exited 1 at import because the respective compiled module file was absent locally. Their names, hypotheses, and conclusions above were inspected in the pinned source. Their individual kernel axiom reports require a replay with those pinned dependencies built. [Dependency probe](AnalyticalDependencies.lean)

From an initialized checkout with the pinned dependency modules installed, the separate commands are `lake env lean verification/analytical/AnalyticalPreflight.lean`, `lake env lean verification/analytical/HostedAnalyticalPreflight.lean` and `lake env lean verification/analytical/AnalyticalDependencies.lean`. A successful standalone run supplies a conventional statement check for the retained source. The historical strict-root inventory continues to describe the project’s existing accepted mathematical declarations.
