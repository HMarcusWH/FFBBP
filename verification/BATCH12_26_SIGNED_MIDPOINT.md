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

## Final acceptance — 2026-12-08

**Accepted, merged and main replay reconciled within the standalone signed-integer, attained-extrema scope.** [PR #39](https://github.com/HMarcusWH/FFBBP/pull/39) passed [PR run 47922719138](https://github.com/HMarcusWH/FFBBP/actions/runs/47922719138) at candidate `d2b6869b6ccd10723618193b18100931b069289c` with tested merge preview `669579c4cdb27df79f0efe58547c1d6c3f19ecf9`; actual merge `b3eb68b5ead6f528600d958846200dab2c204462`. Both candidate-to-preview and candidate-to-main comparisons were empty. [Main replay 47944274324](https://github.com/HMarcusWH/FFBBP/actions/runs/47944274324) passed both jobs: 1,040 unique exact named empty-axiom reports, 125 regression methods and 207 native build jobs. Main Python job 147065504534 ran 125 tests in 1.598 seconds (OK); Lean job 147065504115 completed 207 jobs. The ordered root/workflow inventories and main log report agree; no missing or unexpected names. PR and main reports match exactly. The existing 65 nonblocking lint warnings remain; there were no new module warnings in the PR and no additional warning entries in main. The unchanged separate 68-name upstream diagnostic contains 19 empty and 49 propext-dependent reports. No policy relaxation or alternate acceptance track was introduced.

### Permanent evidence

Three original archives were freshly downloaded, locally rehashed and checked with ZIP CRC verification. All published SHA-256 values matched. Exact archive contents were compared.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Batch 12.25 main 16092572766 | 21735 | dcd7b4ee9fd3ae41d58be22b3e51b7d8bd309589942dfd8367e8e1d4381ab4b8 |
| Batch 12.26 PR 16107705488 | 22182 | 36e6932002e948ee41a3e64106161c6bf50f1d7354634ad1bd68fc8c3b1f3e67 |
| Batch 12.26 main 16115559069 | 22227 | e81eb165a86b2ebd27f6a80e8526e4a921c62447f1521a0459c3c2b2b938d4aa |

The three manifests are identical (3,123 bytes; SHA-256 `4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a`; Git blob `d0d5afd6f802f8159255011089485e0806a64fc1`). The passing PR and main reports are identical (79,034 bytes; SHA-256 `9fd59495d4a16d23a11ae1a9a31616cf4ac4c0b8a323426675f5417095ea0296`; Git blob `72df6514f7b124da297131b151c41ee1119e879a`). The predecessor's 77,370-byte report is the exact byte prefix of both reports. All three primitive diagnostics match the retained 3,242-byte record, Git blob `c7b23a11d46b37389d503144da50a1644d18bba3`. Main lean-build.log is 121,554 bytes with SHA-256 `b809239bc63458d12644609db175ebbbeaccf4069194400b81e78b8c0b24279e`; PR lean-build.log is 121,528 bytes with SHA-256 `e2b0a3242fbf95d9fddb4d6defb26048c087fcb5a262b4339ed3e8d65507b21e`. The report rebuilt from actual main job output has the identical Git blob hash as the archived bytes.

[Permanent passing report](evidence/BATCH12_26_AXIOM_REPORT.txt). The 1,040 count is the named strict audit inventory, not a count of all compiler-generated declarations or supporting definitions. No proof repairs were required. All previous failed evidence remains unchanged.

### Scope disposition

The 25 new named results establish a doubled-coordinate signed-integer mathematical counterpart of G76. For every arbitrary subset predicate with explicitly attained lower and upper endpoints l and u, the actual maximum of doubled absolute loss is attained at one of the endpoints for every center m, with exact identity (u-l)+signedAbs(m-(l+u)). The unique midpoint in doubled units is l+u, with minimum doubled loss u-l; the physical loss is half that value. Neither connectedness nor midpoint membership is required. This is not a real-line result with potentially nonattained extrema, a statistical guarantee, or an implementation of an inference procedure. The original candidate-only status is superseded. No independent review or cold reproduction, policy change, licensing or release authorization is claimed.
