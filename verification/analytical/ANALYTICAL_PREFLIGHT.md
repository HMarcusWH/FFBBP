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
| `MeasureTheory.IsProjectiveLimit.unique` | Two product-space measures project to the same family of finite-dimensional finite measures for every finite coordinate set. The result equates the product-space measures. | Supply actual equal finite marginals. For a sequence indexed by naturals, a finite set of coordinates is contained in a sufficiently long prefix. The companion proof pushes both prefix laws through the same restriction map and obtains equality on the complete sequence product σ-algebra. [Prefix projection proof](PrefixMarginals.lean) [Definition and theorem](https://github.com/leanprover-community/mathlib4/blob/56a005855ea17e0b0958f73ec801ae140b0a1679/Mathlib/MeasureTheory/Constructions/Projective.lean#L115) |
| `ProbabilityTheory.condDistrib_ae_eq_of_measure_eq_compProd_of_measurable` | With finite input measure, measurable history and outcome, nonempty standard Borel outcome space, finite comparison kernel and the joint-law disintegration identity, conditional kernels agree almost everywhere under the history marginal. | M02.04 requires a common marginal and a common disintegration identity for each conditional law. The result allows versions to differ on null histories. [Source](https://github.com/leanprover-community/mathlib4/blob/56a005855ea17e0b0958f73ec801ae140b0a1679/Mathlib/Probability/Kernel/CondDistrib.lean#L148) |
| `MeasureTheory.ae_eq_condExp_of_forall_setIntegral_eq` | On a sub-σ-algebra with σ-finite trimmed measure, an integrable f and an a.e. strongly measurable comparison g in the complete real normed target satisfy a.e. equality to the conditional expectation if the localized integrability and set-integral conditions hold. | M06.01 additionally requires finite second moments and the tower and expansion identities for conditional variance. [Source](https://github.com/leanprover-community/mathlib4/blob/56a005855ea17e0b0958f73ec801ae140b0a1679/Mathlib/MeasureTheory/Function/ConditionalExpectation/Basic.lean#L253) |

The projective-limit proof in the pinned source applies both `MeasureTheory.isPiSystem_measurableCylinders` and `MeasureTheory.generateFrom_measurableCylinders`. This supplies concrete correspondence between a generating class and the product σ-algebra. [π-system](https://github.com/leanprover-community/mathlib4/blob/56a005855ea17e0b0958f73ec801ae140b0a1679/Mathlib/MeasureTheory/Constructions/Cylinders.lean#L331) · [Generation](https://github.com/leanprover-community/mathlib4/blob/56a005855ea17e0b0958f73ec801ae140b0a1679/Mathlib/MeasureTheory/Constructions/Cylinders.lean#L362)

## Batch 15 · geometric limits and the strong law

For the M05.04 probability expression 1−(1−ε)ⁿ, a fixed integer n gives limit zero as ε tends to zero by continuity. For fixed 0 < ε ≤ 1, the base 1−ε is nonnegative and strictly below one. `tendsto_pow_atTop_nhds_zero_of_lt_one` then gives limit one for the probability as n grows. Each limit fixes the other quantity. A uniform-in-n convergence assertion would require a different statement. [Power limit](https://github.com/leanprover-community/mathlib4/blob/56a005855ea17e0b0958f73ec801ae140b0a1679/Mathlib/Analysis/SpecificLimits/Basic.lean#L189)

`ProbabilityTheory.strong_law_ae_real` assumes integrability of the first real-valued random variable, pairwise independence and identical distributions. It yields almost-sure convergence of the empirical mean to the expectation. For M07.02 the proposed instantiation uses the fair-coin indicators and the resulting limit of the log-likelihood ratio. M11.02 compares pointwise sign recovery with a distinct supremum over near-boundary parameters. For the two misspecified candidates with equal prior weights, the likelihood ratio at n flips with k heads is (3/4)ᵏ 2ⁿ⁻ᵏ. The companion proof expresses its normalized log as the empirical head frequency times log(3/4) plus the empirical tail frequency times log 2. Convergence of the first frequency to one half gives the positive limit (1/2) log(3/2). [Normalized log-odds probe](MisspecifiedLimit.lean) [Strong law](https://github.com/leanprover-community/mathlib4/blob/56a005855ea17e0b0958f73ec801ae140b0a1679/Mathlib/Probability/StrongLaw.lean#L598)

## Compatibility rehearsal

The seven standalone real-risk, projective-limit and horizon declarations, the two prefix-projection declarations, and the six fair-coin/log-likelihood declarations also compiled with Lean 4.34.0 and public Mathlib revision `5ed2965256430c3649e86755f9576b54eca72435`. All 15 reported exactly `propext`, `Classical.choice` and `Quot.sound`. The controlling project pin is Lean 4.35.0. The M07 run reported an unused trailing ring tactic after denominator simplification.

## Local terminal status

The lightweight probe compiled with exit 0 under Lean 4.35.0. Direct imports of the heavy real, projective-measure, conditional-distribution, conditional-expectation, specific-limits and strong-law modules each exited 1 at import because the respective compiled module file was absent locally. Their names, hypotheses, and conclusions above were inspected in the pinned source. Their individual kernel axiom reports require a replay with those pinned dependencies built. [Dependency probe](AnalyticalDependencies.lean)

From an initialized checkout with the pinned dependency modules installed, the separate commands are `lake env lean verification/analytical/AnalyticalPreflight.lean`, `lake env lean verification/analytical/HostedAnalyticalPreflight.lean` `lake env lean verification/analytical/PrefixMarginals.lean`, `lake env lean verification/analytical/MisspecifiedLimit.lean` and `lake env lean verification/analytical/AnalyticalDependencies.lean`. A successful standalone run supplies a conventional statement check for the retained source. The historical strict-root inventory continues to describe the project’s existing accepted mathematical declarations.


## Additional candidate statements

| Module | Mathematical question |
| --- | --- |
| [PrefixMarginals](PrefixMarginals.lean) | How do equal initial prefixes imply equality of all finite marginals and then of sequence laws? |
| [RealFiniteLaws](RealFiniteLaws.lean) | Which real probabilities attain the parity-identified interval, and how does a common real stochastic matrix change total variation? |
| [MeasureDiameter](MeasureDiameter.lean) | What do endpoint coverage and measurability imply for the actual extended diameter of a random set and its nonnegative integral? |
| [Conditionals](Conditionals.lean) | Do regular conditional kernels agree almost surely under equal joint laws? What range of overlap can two events realize? |
| [DiracLimits](DiracLimits.lean) | Does the real sequence of point masses converge weakly and in coupling-defined Wasserstein-1 while retaining total variation one and mutual non-domination? |
| [VarianceAndOdds](VarianceAndOdds.lean) | Under square integrability, how do two nested information sets decompose conditional variance? Under equal observation measures, when is the Radon–Nikodym Bayes factor one? |
| [CommonLimit](CommonLimit.lean) | How do real Bernoulli word laws converge in TV at fixed sample size, and why do the two- and three-label minimax risks equal 1/2 and 2/3? |
| [MisspecifiedLimit](MisspecifiedLimit.lean) | Under the stipulated fair indicator law, what almost-sure limit follows for the normalized log likelihood ratio? |

The review workflow loads the exact nine dependency revisions, compiles each module, and retains per-name axiom output for both the proof candidates and the upstream dependencies examined. The ordinary mathematical root and its strict gate remain the basis for strict acceptance.
