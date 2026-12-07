# Batch 12.25 — signed scalar interval correspondence candidate

Pinned parent: `c1024a28ac52939b6d761ac7fea29e090cd5b1b6`. Accepted predecessor: 898 exact named empty-axiom reports, 123 Python methods and 204 native build jobs. The [statement assessment](BATCH12_25_G84_G86_STATEMENT_PLAN.md) controls this standalone integer mathematics candidate. The scope is exact population-summary algebra, not a statistical procedure, runtime change or independent qualification.

## Named candidate inventory

- `FFBBP.SignedScalarIntervals.capNeg`
- `FFBBP.SignedScalarIntervals.centerSubAdd`
- `FFBBP.SignedScalarIntervals.capInterval`
- `FFBBP.SignedScalarIntervals.sumWitness`
- `FFBBP.SignedScalarIntervals.oneCompatibleIff`
- `FFBBP.SignedScalarIntervals.crossOffset`
- `FFBBP.SignedScalarIntervals.twoCompatibleIff`
- `FFBBP.SignedScalarIntervals.biasCompatibleIff`
- `FFBBP.SignedScalarIntervals.maxEqRight`
- `FFBBP.SignedScalarIntervals.maxEqLeft`
- `FFBBP.SignedScalarIntervals.minEqLeft`
- `FFBBP.SignedScalarIntervals.minEqRight`
- `FFBBP.SignedScalarIntervals.maxLeIff`
- `FFBBP.SignedScalarIntervals.leMinIff`
- `FFBBP.SignedScalarIntervals.intervalIntersection`
- `FFBBP.SignedScalarIntervals.twoIntervalIff`
- `FFBBP.SignedScalarIntervals.biasIntervalIff`
- `FFBBP.SignedScalarIntervals.oneModelCorrespondence`
- `FFBBP.SignedScalarIntervals.twoModelCorrespondence`
- `FFBBP.SignedScalarIntervals.intervalNonempty`
- `FFBBP.SignedScalarIntervals.intervalSingleton`
- `FFBBP.SignedScalarIntervals.singletonCongr`
- `FFBBP.SignedScalarIntervals.intervalAmbiguous`
- `FFBBP.SignedScalarIntervals.intervalDifferenceBound`
- `FFBBP.SignedScalarIntervals.centerWidth`
- `FFBBP.SignedScalarIntervals.oneEndpoints`
- `FFBBP.SignedScalarIntervals.oneDiameter`
- `FFBBP.SignedScalarIntervals.doubleZeroIff`
- `FFBBP.SignedScalarIntervals.oneSingleton`
- `FFBBP.SignedScalarIntervals.absCapIff`
- `FFBBP.SignedScalarIntervals.minSubtract`
- `FFBBP.SignedScalarIntervals.subMax`
- `FFBBP.SignedScalarIntervals.minFourSwap`
- `FFBBP.SignedScalarIntervals.crossPlus`
- `FFBBP.SignedScalarIntervals.crossMinus`
- `FFBBP.SignedScalarIntervals.crossMin`
- `FFBBP.SignedScalarIntervals.twoWidthFormula`
- `FFBBP.SignedScalarIntervals.twoWidthDoubled`
- `FFBBP.SignedScalarIntervals.widthNonnegative`
- `FFBBP.SignedScalarIntervals.endpointsOrdered`
- `FFBBP.SignedScalarIntervals.twoNonempty`
- `FFBBP.SignedScalarIntervals.twoEmpty`
- `FFBBP.SignedScalarIntervals.twoEndpointAttainment`
- `FFBBP.SignedScalarIntervals.twoDiameter`
- `FFBBP.SignedScalarIntervals.minZeroIff`
- `FFBBP.SignedScalarIntervals.widthZeroIff`
- `FFBBP.SignedScalarIntervals.twoSingleton`
- `FFBBP.SignedScalarIntervals.twoAmbiguous`
- `FFBBP.SignedScalarIntervals.zeroCapIff`
- `FFBBP.SignedScalarIntervals.twoZeroAuxiliary`
- `FFBBP.SignedScalarIntervals.twoZeroPrimary`

The module uses signed integer arithmetic, explicit interval and cap predicates, ordered endpoint selectors and constructive existential witnesses. It targets both one- and two-equation compatibility equivalences, their generic IdentifiedSet correspondence, exact intersection endpoints, nonempty/empty/singleton/ambiguity classification, attained diameter for compatible intervals, and both zero-cap boundaries. The nonempty diameter formula is proved by endpoint subtraction; reversed endpoints may have negative formal width and are never assigned a diameter by that result. The signed absolute value is represented by max of opposite signs, with the cap correspondence proved explicitly. The exact two-equation population-summary map is not an observational distribution. G85's Gaussian, minimax, statistical calibration and confidence claims remain separate; G76 minimax remains separate. No general real/rational-line theorem or inference system is claimed.

## Regression and static checks

A fresh isolated execution of the appended Python method passed in 0.168 seconds (Python 3.13.5). The method independently enumerates signed integer offset witnesses and checks 361,522 check-family case instances (overlap between families allowed), including 10,506 parameter families, 325,686 membership comparisons, 21,862 explicit two-equation witnesses and 3,468 zero-cap boundary cases. Classification of the 10,404 two-equation families: 3,808 empty, 1,955 singleton, 4,641 positive-width. Method byte length 2,127; SHA-256 `242b2adcc0ed78545b241b2f54f99e6276cd3dc68db4e6f40709cba580defe25`; FNV-1a 64-bit `a0ba318e6f67da6c`. Submitted method matches byte length and FNV checksum. This is a bounded regression, not a universal proof or full-suite run.

The root/workflow named lists agree in order at 949 names; the original 898-name prefix remains intact. Removal of the additions and restoration of the count label recover predecessor root, workflow and Python texts exactly. The Python inventory contains 124 methods. Existing proof bodies, pinned dependencies, frozen RC1 and historical evidence are unchanged. The proof route uses direct signed integer lemmas and case splits, without assuming that core arithmetic lemma dependencies are axiom-free. The pinned Lean source signatures for relevant Int order and arithmetic lemmas were inspected. Native audit must establish the actual dependencies.

**Native candidate status: pending.** Lean and Lake are unavailable in the local container. Hosted PR verification, all named exact empty-axiom reports, full-suite regression, source identity and archive inspection, merge and main replay are required before acceptance. Any unapproved axiom or failed declaration remains an open repair obligation; no gate relaxation is authorized. Independent review/reproduction, broader analytical obligations, licensing and release authorization remain separate.

## Final acceptance — 2026-12-07

**Accepted, merged and main replay reconciled within the standalone signed-integer scope.** [PR #38](https://github.com/HMarcusWH/FFBBP/pull/38) passed [R2 run 47862813366](https://github.com/HMarcusWH/FFBBP/actions/runs/47862813366) at candidate `1d9e0b0e11f5e17d1caaabde1965466c1b683040`, tested merge preview `2f4bb0a299d8a9770ac14df7b3d668baefed47f0`; actual merge `9e0a05badc78923a06932e56590d350205aca865`. Candidate-to-preview and candidate-to-merge comparisons were empty. [Main replay 47888009660](https://github.com/HMarcusWH/FFBBP/actions/runs/47888009660) passed both jobs: 1,015 unique exact named empty-axiom reports, 124 regression methods and 206 native build jobs. Main Python job 146870263542 ran all 124 tests in 1.288 seconds; Lean job 146870264141 completed 206 jobs. Root and workflow names match the ordered report, with no missing names or unexpected axiom dependencies.

### Repair and retained history

The initial candidate had 903/949 strict reports (46 violations of propext). R1 introduced 66 constructive arithmetic helper statements, yielding 928/1,015 empty reports and 87 violations. R2 removed the three remaining direct uses of the contaminated Nat.succ_ne_zero lemma in the newly constructed helper proofs, using direct constructor discrimination and equality transport. The final gate passed 1,015/1,015. The original 51 interval statements, their five originally passing proof bodies, prior 898 accepted names and proof bodies, and 124-method regression suite were preserved. R1 and R2 repair descriptions remain historical: [R1 repair](BATCH12_25_R1_REPAIR.md), [R2 repair](BATCH12_25_R2_REPAIR.md). The separate 68-name upstream diagnostic is deliberately unchanged across R1, R2 and main: 19 empty reports and 49 containing propext. It is not part of the 1,015-name acceptance inventory or an alternative policy.

The 65 nonblocking lint warnings remain, including six deprecated if_pos/if_neg uses in the interval module. They were not suppressed. No independent reproduction, general library-wide axiom audit or mathematical review is asserted.

### Permanent evidence

Five original archives were freshly downloaded, locally rehashed and checked with ZIP CRC verification. All published SHA-256 values matched. Exact archive contents were independently compared.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Batch 12.24 main 16057882169 | 19155 | 6181d79e9c44c7c322bc842d13511d53846774a52a78dc3b927310ac83f3cf82 |
| Batch 12.25 initial failed 16069587766 | 20171 | 8cddf0122dc935a302daed6781e212541ccf8f4c90cf9e0e71668fade70c9953 |
| Batch 12.25 R1 failed 16076467052 | 21811 | 4412858d1a382bd75b0738bea91d2623c8abf3f63349209f5ed5839dc6e19b27 |
| Batch 12.25 R2 PR 16084153626 | 21751 | 0b15ffcdbc960bf2de3d14a421e7c49e38421243948f4322cc3b7e153584f578 |
| Batch 12.25 main 16092572766 | 21735 | dcd7b4ee9fd3ae41d58be22b3e51b7d8bd309589942dfd8367e8e1d4381ab4b8 |

The five manifests are identical (3,123 bytes; SHA-256 `4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a`; Git blob `d0d5afd6f802f8159255011089485e0806a64fc1`). The passing PR and main reports are identical (77,370 bytes; SHA-256 `fee4f0b4aa7307dbfc564c91d5844a5ce311a1fcc19730bf066e97596a197cd6`; Git blob `11ec5f732a5108e371aa39de1f2048841abf01be`). The predecessor's 68,920-byte report is the exact prefix of each later report. The initial failure report (72,640 bytes, blob `a488e31521e6877955ca7772c20814e31ee18851`), R1 failed report (77,283 bytes, blob `9597bd5a6a5088742a5a868400a89bc2ea07ccf2`) and primitive diagnostic (3,242 bytes, blob `c7b23a11d46b37389d503144da50a1644d18bba3`) match the retained source records. Main lean-build.log is 119,182 bytes with SHA-256 `dc3b2ee8e6de312f01b21adf57c1474ed8ba83a1573f42aeebf51c0ecf171d1f`. The report rebuilt from actual main job output has the identical Git blob hash as the archived bytes.

[Permanent passing report](evidence/BATCH12_25_AXIOM_REPORT.txt) · [Initial failure](evidence/BATCH12_25_INITIAL_FAILED_AXIOM_REPORT.txt) · [R1 failure](evidence/BATCH12_25_R1_FAILED_AXIOM_REPORT.txt) · [Primitive audit](evidence/BATCH12_25_R1_INT_PRIMITIVE_AUDIT.txt).

The 1,015 count is the named strict audit inventory, not a count of all compiler-generated declarations or all supporting definitions. The 117 new named results consist of 51 interval propositions and 66 arithmetic support declarations. G84 and G86 are accepted only for the specified integer algebra and explicitly stipulated population-summary maps. G85's broader statistical statements, arbitrary rational and real scalar theory, confidence projection, G76 minimax, and independent assurance remain separate. The original candidate-only status is superseded by this dated acceptance. No operational claims, changes to the policy or release decisions are made.
