# Batch 11B.2b — legacy count-channel normalized correspondence candidates

Baseline: accepted and replayed 11B.2a, main b2422239f397b6f9604fe909445ed9d29a988ab8. Scope: abstract finite rational probability on natural labels and small toy examples. This is a source candidate submission, not acceptance. [B12 plan](BATCH11B2B_PLAN.md).

## Representation choices

The indexed atom list retains zero-weight rows and uses consecutive natural labels starting at an arbitrary index. Both pair projections use the same positions, never matching by weight. Indexed lookup returns zero outside the represented interval. The paired normalized law requires actual equal positive mass M on each side; half-L1 normalization is derived via common-count scaling and the accepted TV support and rational-equality interfaces.

The legacy kernel is constructed by recursive indexed row-weight lookup. Its total-function default outside the represented rows is a positive point row of mass d, and a separate occurrence theorem proves that every represented input label selects an actual row. The same row kernel is used for both laws. A constructive column maximum, with its least-upper-bound characterization, is used to prove the exact ragged output length. The arbitrary-event identity handles right padding explicitly. Output masses M*d are derived before forming normalized output laws; actual legacy outputs agree with the accepted common-mass and canonical channel constructors. The final candidate directly invokes the original m14_finiteTVContraction count inequality and transfers it through proved normalized half-L1 identities, rather than relying solely on the generic channel contraction.

## Obligation map

| Obligation | Candidate endpoints | Boundary |
| --- | --- | --- |
| C01 | IndexedCountLaws.indexedAtomsMass, indexKeysLength, indexKeysLower, indexKeysUpper, indexKeysContains, indexKeysDistinct, indexedAtomsOccurs, indexedAtomsCover, indexedOutsideZero, indexedAtomCount, indexedAtomHead, indexedAtomTail, pairWeightsLength, pairAtomsMass, pairAtomsCover | Actual indexed rows, complete distinct support and exact indexed counts. |
| C02 | CountChannelBridge.inputPairsLength, inputPairL1, rowLawMass, rowAtExists, rowWeightsAtMass, rowWeightsAtOccurrence, indexedKernelMass, indexedKernelOccurrence, indexedInputRowExists | Actual equal-positive-mass input construction and represented row correspondence. |
| C03 | IndexedCountLaws.indexedWeightedShift; CountChannelBridge.pairWeightAdd, pairWeightMul, selectedPlus, scaleRowAtoms, scaleRowEvent, addRowsEvent, channelOutputWeightedEvent, channelOutputEvent, channelOutputAtomCount | Arbitrary event identities for both projections, actual recursive mixture and ragged right-padding. |
| C04 | CountChannelBridge.columnMaxLeft, columnMaxRight, columnMaxLeast, scaleRowLength, addRowsLength, maxRowLengthBound, maxRowLengthLeast, channelOutputLength, channelOutputCover, channelOutputMass, legacyOutputMass, legacyOutputAgreement, legacyCanonicalAgreement | Exact maximum column length, complete indexed cover, positive output normalization and actual law agreement. |
| C05 | IndexedCountLaws.indexedPairL1, pairLawMass, commonCountIndexedScale, indexedPairVariation; CountChannelBridge.legacyInputVariation, legacyOutputVariation | Exact equal-total normalized half-L1 for actual input and output paired laws. |
| C06 | CountChannelBridge.legacyCountContraction, legacyCanonicalContraction | Direct transfer of old count inequality to the actual normalized laws. |
| C07 | Six new exact Fraction regression methods | Numerical witnesses only; include invalid input/row totals and a separate optional cross-scale numerical fixture. |

The equal-total assumption is explicit and is not inferred from row normalization. The optional unequal-input-denominator generalization is not asserted as a Lean theorem in this PR. No general real-valued or measure-theoretic result, operational implementation, or scientific qualification is claimed.

## Exact named audit inventory

- FFBBP.IndexedCountLaws.indexedAtomsMass
- FFBBP.IndexedCountLaws.indexKeysLength
- FFBBP.IndexedCountLaws.indexKeysLower
- FFBBP.IndexedCountLaws.indexKeysUpper
- FFBBP.IndexedCountLaws.indexKeysContains
- FFBBP.IndexedCountLaws.indexKeysDistinct
- FFBBP.IndexedCountLaws.indexedAtomsOccurs
- FFBBP.IndexedCountLaws.indexedAtomsCover
- FFBBP.IndexedCountLaws.indexedOutsideZero
- FFBBP.IndexedCountLaws.indexedAtomCount
- FFBBP.IndexedCountLaws.indexedAtomHead
- FFBBP.IndexedCountLaws.indexedAtomTail
- FFBBP.IndexedCountLaws.indexedWeightedShift
- FFBBP.IndexedCountLaws.pairWeightsLength
- FFBBP.IndexedCountLaws.pairAtomsMass
- FFBBP.IndexedCountLaws.pairAtomsCover
- FFBBP.IndexedCountLaws.indexedPairL1
- FFBBP.IndexedCountLaws.pairLawMass
- FFBBP.IndexedCountLaws.commonCountIndexedScale
- FFBBP.IndexedCountLaws.indexedPairVariation
- FFBBP.CountChannelBridge.inputPairsLength
- FFBBP.CountChannelBridge.inputPairL1
- FFBBP.CountChannelBridge.rowLawMass
- FFBBP.CountChannelBridge.rowAtExists
- FFBBP.CountChannelBridge.rowWeightsAtMass
- FFBBP.CountChannelBridge.rowWeightsAtOccurrence
- FFBBP.CountChannelBridge.indexedKernelMass
- FFBBP.CountChannelBridge.indexedKernelOccurrence
- FFBBP.CountChannelBridge.indexedInputRowExists
- FFBBP.CountChannelBridge.pairWeightAdd
- FFBBP.CountChannelBridge.pairWeightMul
- FFBBP.CountChannelBridge.selectedPlus
- FFBBP.CountChannelBridge.scaleRowAtoms
- FFBBP.CountChannelBridge.scaleRowEvent
- FFBBP.CountChannelBridge.addRowsEvent
- FFBBP.CountChannelBridge.columnMaxLeft
- FFBBP.CountChannelBridge.columnMaxRight
- FFBBP.CountChannelBridge.columnMaxLeast
- FFBBP.CountChannelBridge.scaleRowLength
- FFBBP.CountChannelBridge.addRowsLength
- FFBBP.CountChannelBridge.maxRowLengthBound
- FFBBP.CountChannelBridge.maxRowLengthLeast
- FFBBP.CountChannelBridge.channelOutputLength
- FFBBP.CountChannelBridge.channelOutputCover
- FFBBP.CountChannelBridge.channelOutputWeightedEvent
- FFBBP.CountChannelBridge.channelOutputEvent
- FFBBP.CountChannelBridge.channelOutputAtomCount
- FFBBP.CountChannelBridge.channelOutputMass
- FFBBP.CountChannelBridge.legacyOutputMass
- FFBBP.CountChannelBridge.legacyOutputAgreement
- FFBBP.CountChannelBridge.legacyCanonicalAgreement
- FFBBP.CountChannelBridge.legacyInputVariation
- FFBBP.CountChannelBridge.legacyOutputVariation
- FFBBP.CountChannelBridge.legacyCountContraction
- FFBBP.CountChannelBridge.legacyCanonicalContraction

## Disposition

SUBMITTED — 55 new named candidate declarations (20 indexed representation, 35 legacy bridge), 521 required exact empty-axiom reports, 77 Python regression methods. All 466 prior audit entries and 71 methods are preserved, accepted foundation modules, lockfile, toolchain and frozen RC1 unchanged. Require successful native build, all exact named empty-axiom reports, regression, archive SHA-256 and CRC, exact report and manifest identity, tested tree versus merge equality, retained failed evidence, main replay and scope reconciliation before B12 and the planned Batch 11B finite bridge are accepted. Independent mathematical review, 11C–D, Batch 12 and analytical extensions remain separate.
