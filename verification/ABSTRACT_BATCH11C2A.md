# Batch 11C.2a — finite common-reference mathematical limitations and uniform-law witness

Baseline: accepted and replayed 11C.1 R1, main 64fd25e29827cebe56fe46d800a91489411aee6a. Scope: abstract finite rational probability and textbook counterexamples only. This is a source candidate submission, not acceptance. [11C.2 plan](BATCH11C2_PLAN.md).

## Representation and theorem boundary

D05 uses the accepted actual finite label laws with nonempty distinct support. A recursive finite averaging lemma constructs a represented label whose count is at most the actual mean; the normalized reference count sum is derived using the accepted complete-support theorem. The bound is expressed both as one <= error + 1/k + radius and as (k-1)/k <= error + radius, with the finite rational radius an explicit premise. The zero-radius specialization follows by exact ratio equality, not a limit. No analytical or infinite-family minimax claim is made.

D06 constructs the actual unit-weight finite law, derives its mass and complete occurrence coverage, per-label count one, outside count zero, and actual success/error probabilities. A constant-family composition identity follows from the accepted common-mass construction, and the uniform equality witness is obtained by law agreement. The singleton and zero-radius boundaries are explicit. This is a mathematical equality witness, not an applied inference or operational decision procedure.

## Obligation map

| Obligation | Candidate endpoints | Boundary |
| --- | --- | --- |
| D05 | sumOnConstant, minimumCountOnCons, finiteCountAtMostMean, uniformComplement, referenceSuccessAtMostMean, ruleReferenceSuccessAtMostMean, commonReferenceAdditiveBound, commonReferenceErrorBound, addZeroRightEq, commonReferenceZeroRadius | Actual normalized finite count averaging; witness tied to represented label; explicit nonnegative rational radius and zero-radius specialization. |
| D06 | unitAtomsMass, unitAtomsOccurrence, unitAtomsCover, unitAtomsOutsideZero, unitAtomsPresentCount, uniformLawMass, uniformLawCover, uniformLawSuccess, uniformLawError, uniformLawNormalization, constantCommonMassAgreement, constantChannelAgreement, uniformRuleAgreement, uniformRuleSuccess, uniformRuleError, uniformRuleZeroRadiusEquality, singletonUniformError | Actual normalized unit-weight law and exact equality example, including positive support, singleton, outside labels and arbitrary finite input laws. |
| D07 | Deferred to 11C.2b | Exact historical score-count common-denominator correspondence remains required. |
| D08 | Deferred to 11C.2b | Finite rational-grid illustrations remain required; no finite-to-analytical passage. |

## Exact named audit inventory

- FFBBP.CommonReferenceBounds.sumOnConstant
- FFBBP.CommonReferenceBounds.minimumCountOnCons
- FFBBP.CommonReferenceBounds.finiteCountAtMostMean
- FFBBP.CommonReferenceBounds.uniformComplement
- FFBBP.CommonReferenceBounds.referenceSuccessAtMostMean
- FFBBP.CommonReferenceBounds.ruleReferenceSuccessAtMostMean
- FFBBP.CommonReferenceBounds.commonReferenceAdditiveBound
- FFBBP.CommonReferenceBounds.commonReferenceErrorBound
- FFBBP.CommonReferenceBounds.addZeroRightEq
- FFBBP.CommonReferenceBounds.commonReferenceZeroRadius
- FFBBP.CommonReferenceBounds.unitAtomsMass
- FFBBP.CommonReferenceBounds.unitAtomsOccurrence
- FFBBP.CommonReferenceBounds.unitAtomsCover
- FFBBP.CommonReferenceBounds.unitAtomsOutsideZero
- FFBBP.CommonReferenceBounds.unitAtomsPresentCount
- FFBBP.CommonReferenceBounds.uniformLawMass
- FFBBP.CommonReferenceBounds.uniformLawCover
- FFBBP.CommonReferenceBounds.uniformLawSuccess
- FFBBP.CommonReferenceBounds.uniformLawError
- FFBBP.CommonReferenceBounds.uniformLawNormalization
- FFBBP.CommonReferenceBounds.constantCommonMassAgreement
- FFBBP.CommonReferenceBounds.constantChannelAgreement
- FFBBP.CommonReferenceBounds.uniformRuleAgreement
- FFBBP.CommonReferenceBounds.uniformRuleSuccess
- FFBBP.CommonReferenceBounds.uniformRuleError
- FFBBP.CommonReferenceBounds.uniformRuleZeroRadiusEquality
- FFBBP.CommonReferenceBounds.singletonUniformError

## Regression contract and disposition

Five additional exact Fraction methods cover actual reference count averaging, finite common-reference inequality on small abstract output-law families, unit-weight law normalization and complement, constant-law composition, invalid and singleton boundaries. These are finite numerical witnesses, not universal proofs. No application data or operational evaluation.

SUBMITTED — 27 new named candidate declarations in CommonReferenceBounds.lean, 586 required exact empty-axiom reports, 88 Python regression methods. All 559 prior audit entries and 83 prior methods preserved; accepted modules, toolchain, pinned manifest and frozen RC1 unchanged. Native build, all exact named empty-axiom reports, regression, actual archive SHA-256 and CRC, exact report and manifest identity, tested tree versus merge equality, retained failed evidence, main replay and scope reconciliation required. D07–D08 must pass a separate gate before planned 11C closure. Original forty-group historical denominator unchanged. Independent mathematical review, analytical extensions and release decisions remain separate.
