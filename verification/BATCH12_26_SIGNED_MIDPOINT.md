# Batch 12.26 — G76 signed doubled-coordinate midpoint candidate

Pinned parent: `ba69ea2b71dcaba2af5466f55396d1828d90d912`. Reconciled predecessor: 1,015 exact named empty-axiom reports, 124 regression methods and 206 native build jobs. The [integrated statement assessment](BATCH12_26_G76_STATEMENT_PLAN.md) controls this standalone elementary mathematical scope.

## Named candidate inventory

- `FFBBP.SignedMidpoint.maxLeftBound`
- `FFBBP.SignedMidpoint.maxRightBound`
- `FFBBP.SignedMidpoint.maxComm`
- `FFBBP.SignedMidpoint.maxAddRight`
- `FFBBP.SignedMidpoint.absOfNonnegative`
- `FFBBP.SignedMidpoint.absOfNonpositive`
- `FFBBP.SignedMidpoint.absNonnegative`
- `FFBBP.SignedMidpoint.absNeg`
- `FFBBP.SignedMidpoint.absZeroIff`
- `FFBBP.SignedMidpoint.doubleLe`
- `FFBBP.SignedMidpoint.lossInterior`
- `FFBBP.SignedMidpoint.attainedWorst`
- `FFBBP.SignedMidpoint.midpointLeftDifference`
- `FFBBP.SignedMidpoint.midpointRightDifference`
- `FFBBP.SignedMidpoint.midpointEndpointLosses`
- `FFBBP.SignedMidpoint.subSplit`
- `FFBBP.SignedMidpoint.deltaLeft`
- `FFBBP.SignedMidpoint.deltaRight`
- `FFBBP.SignedMidpoint.maxAbsPair`
- `FFBBP.SignedMidpoint.worstIdentity`
- `FFBBP.SignedMidpoint.midpointWorst`
- `FFBBP.SignedMidpoint.worstLower`
- `FFBBP.SignedMidpoint.uniqueWorst`
- `FFBBP.SignedMidpoint.g76Minimax`
- `FFBBP.SignedMidpoint.g76UniqueCenter`

The module uses ordinary Int coordinates and the accepted StrictIntArithmetic and SignedScalarIntervals modules, without adding hypotheses about decidability or connectedness of an arbitrary subset predicate. For explicitly attained endpoints l,u bounding every subset member, the center integer m represents m/2 and loss2(m,x)=signedAbs(m-2*x). The proof targets the exact endpoint maximum for every center, midpoint endpoint equalities, an attained minimum doubled worst-case loss u-l, and uniqueness of the center attaining that minimum. The stronger identity worst2(m,l,u)=width(l,u)+signedAbs(m-midpoint2(l,u)) is proved from the symmetric integer absolute-distance maximum and explicit subtraction identities. The endpoint assumptions imply l<=u. The main statement includes an explicit member witness for the lower bound at every center, and does not assume the midpoint belongs to the subset. Singleton and disconnected cases are included. These are mathematical proof candidates, not an unrestricted real-line minimax result, a method for constructing or processing observations, a probability or confidence claim, or independent qualification. General real and rational denominators, nonattained extrema and broader analytical extensions remain separate.

## Regression and static checks

A fresh isolated execution of the appended Python method (Python 3.13.5) passed in approximately 0.018 seconds. It enumerates 511 nonempty subsets of the integers from -4 through 4, including 466 with gaps, nine singleton sets, 224 odd endpoint sums and 363 cases where the midpoint is not a member. It checks 511 pairs of midpoint endpoint equalities and 2,304 midpoint-member upper bounds. For each of 12,775 trial-center/subset pairs it independently computes the actual maximum over the subset, compares the endpoint maximum, checks the lower bound, exact excess-loss identity and unique-minimizer equivalence. There are 57,600 enumerated member-center losses and exactly 511 minimizers across the trial grid. The check-family counts overlap. Method length 1,200 bytes; SHA-256 `37ddb00f115aa1bad7846bf0eb66fda51e152d89ddac831d86aaab3c21db4956`; FNV-1a 64-bit `2492a7fc7771bac6`. The submitted method matches its byte length and FNV checksum. This bounded computation is not a native Lean run or universal proof.

The root/workflow named lists agree in order at 1040 names, preserving the 1,015-name prefix from the permanent predecessor report. Removal of the additions and restoration of the count label recover predecessor root, workflow and Python texts exactly. The Python inventory contains 125 methods. The inherited 68-name upstream diagnostic remains unchanged and is not part of the strict gate. No existing proof body, toolchain, dependency lock, historical evidence, publication policy or frozen RC1 was changed. No local Lean executable is available.

**Native candidate status: pending.** Hosted compilation, all 1040 exact empty-axiom reports, full-suite regression, archive verification, candidate/preview source identity, merge and main replay are required before acceptance. Preserve any failed attempts. Independent reproduction/review, release authorization and broader mathematical obligations remain separate.
