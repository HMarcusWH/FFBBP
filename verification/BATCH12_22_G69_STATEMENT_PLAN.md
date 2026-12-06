# Batch 12.22 — G69 finite two-law absolute-distance statement plan

Date: 2026-12-06. Entry source: `025d7a647ebdb8a489bad7c0fcb00e75b5856ad0`. Accepted baseline: 857 named empty-axiom reports, 121 Python regression methods and 202 native build jobs. This is a standalone textbook finite-probability statement assessment and proof plan. It does not import private source material, introduce an inference procedure, or establish a new kernel-checked theorem.

## Statement and exact representation

Take two positive finite weighted-list laws L and K on a common type X with decidable equality, one arbitrary function f : X → Nat, and endpoints a,b : Nat. Write g(u,v) for the existing natural-coordinate absolute difference. Use FiniteSupport.commonSupport L K, not an externally supplied or possibly incomplete support. Define D as the product of the two positive total masses, p(x) as commonCount L K x, q(x) as commonCount K L x, m(x) = min(p(x),q(x)), and M as the sum of m on the common support. Both p and q sum to D.

Use the actual library expectations R = expectation L (fun x => g(f(x),a)) and S = expectation K (fun x => g(f(x),b)). Let V = totalVariation L K. The proposed conclusion is

    RatioLE ⟨g(a,b) * M, 2 * D, positive denominator⟩ R ∨
    RatioLE ⟨g(a,b) * M, 2 * D, positive denominator⟩ S.

The statement must additionally establish that M/D + V = 1 in RatioEq, so the displayed bound is the finite normalized form of the standard two-law absolute-loss inequality. M may be zero: it is not a Law, and normalizing it by M would be invalid in the disjoint case.

## Mathematical derivation (documentary)

Pointwise, p = min(p,q) + (p-q) with natural truncated subtraction. Summation gives M + E = D where E is the excess count used by the existing totalVariation definition. Thus M/D = 1 - V.

For every x, the existing absolute triangle inequality gives g(a,b) ≤ g(f(x),a) + g(f(x),b). Multiplying by the nonnegative common mass m(x), and using m(x) ≤ p(x) and m(x) ≤ q(x), gives the pointwise upper bound by the sum of the two separately weighted losses. Summation gives g(a,b)*M ≤ A+B, with A = weightedSum L.atoms (fun x => g(f(x),a)) * totalMass K.atoms and B = weightedSum K.atoms (fun x => g(f(x),b)) * totalMass L.atoms. Both A and B have denominator D. The existing half-sum inequality yields g(a,b)*M ≤ 2*A or ≤ 2*B. Cross-multiplication by the respective positive original mass converts these comparisons to the actual expectations. No floating point, global bound on f, signed subtraction or quotient equality is necessary for the mathematical argument. Exact kernel dependencies still require native verification.

## Inspected reusable declarations

- FiniteSupport.commonDenPositive, commonSupportDistinct, commonSupportCoversLeft/Right, commonSupportMasses, commonCountWeighted, sumOnLe, sumOnAdd, sumOnMulRight.
- FiniteVariation.totalVariation, excess, variationHalfL1, variationOnUnitBound.
- SharedAbsoluteDistance.absoluteTriangle and halfBoundFromSum.
- VariationProperties.variationZeroIff, variationCongr, variationRescale, splitHeadVariation, zeroPadVariation, swapHeadVariation.

The existing bounded-expectation agreement statement has a global bound premise and a scaled expectation. Do not silently use it for an arbitrary f on X. A representation-invariance proof for the unscaled expectations must establish its own correspondence, for example by finite-support atom mass accounting. Existing variation congruence does not alone establish the entire G69 statement.

## Exact arithmetic review

An isolated integer calculation enumerated all 26 nonzero weight vectors in {0,1,2}^3 for each law, all 27 scalar maps from three symbols to {0,1,2}, and all nine ordered endpoint pairs in {0,1,2}^2. The 676 ordered law pairs comprise 40 at zero variation, 564 at intermediate variation and 72 at unit variation. The overlap identity was checked once per pair; the integer lower bound was checked in all 164,268 cases, with zero failures and 5,276 equalities. These are bounded mathematical checks, not a committed regression method, a native Lean run or proof of the universal statement.

Six separately evaluated illustrative cases (exact fractions):

| Fixture | V | R | S | Lower bound |
| --- | ---: | ---: | ---: | ---: |
| Identical point laws | 0 | 2 | 2 | 2 |
| Equal law represented with split rows, scaling and zero padding | 0 | 2 | 2 | 2 |
| Partial overlap, equality example | 1/2 | 1 | 1 | 1 |
| Partial overlap, unequal denominators and repeated rows | 2/3 | 1 | 2/3 | 2/3 |
| Disjoint positive supports | 1 | 0 | 0 | 0 |
| Coincident endpoints | 1/2 | 1 | 1 | 0 |

## Native candidate acceptance boundary

1. Derive the overlap identity under actual positive finite Law semantics, including zero common mass.
2. Prove the two-law lower bound for arbitrary natural coordinates and one common scalar function, preserving the existing G68 statement. Do not assume the conclusion or substitute a bounded loss theorem.
3. Check identical, disjoint, partially overlapping and equivalently represented laws. Explicitly assess expectation and bound invariance under the same law, including positive rescaling, row splitting, reordering and zero-weight padding. Keep any unproved representation correspondence visible.
4. Freeze the actual named declaration inventory after proof review; do not guess the count. Add exact finite arithmetic regressions in a separate candidate.
5. Preserve every prior theorem statement, proof body, the 857-report prefix, dependency lock, frozen RC1 and strict empty-axiom workflow. Inspect native results and reconcile the merged main replay and permanent evidence before acceptance.

**Disposition:** documentary assessment complete; the mathematical argument and bounded integer checks support proceeding to a standalone finite proof candidate. G69 remains open as a named kernel-checked result. General real-valued expectations, common-dominating-measure versions, independent review/reproduction, licensing and release authorization remain outside this acceptance boundary. No executable files or accepted proof counts changed.
