# Batch 11B.2a — normalized finite stochastic-channel composition and variation

Date: 2026-11-30. Candidate from accepted, reconciled 11B.1 R2 baseline 4b25a846a3f74f1a390dd8e7d95ebc63d17fe696. This submission implements B09–B11 only; B12 is deliberately a separate representation-bridge gate, not implicitly accepted. See [11B.2 plan](BATCH11B2_PLAN.md) and [11B.2b plan](BATCH11B2B_PLAN.md).

## Proof family map

| Obligation | Candidate declarations | Scope |
| --- | --- | --- |
| B09 | FiniteChannels.channelAtomsMass, channelAtomsEvent, commonMassOutputMass, commonMassEvent, weightedSumCross, commonMassAgreement | Actual concatenated row atoms and exact event/mass accounting, normalized bounded row-score expectation; agreement of different common-mass representations under actual row-law agreement. |
| B10 | FiniteChannels.channelScalePositive, rowCoeffPositive, rowCoeffMass, rowCoeffUnique, scaledRowMass, scaledRowAgreement, coveringRowMass, channelOnMass, channelOnEvent, channelOnAgreement, ownSupportCovers, channelOnCanonical, channelCoverNonempty | Positive product-of-other-factors witness, occurrence and positive cancellation, no division, actual row rescaling, coverage and normalized support independence. A missing-key coefficient cannot be used to assert row mass. Canonical support constructed from actual input. |
| B11 | ChannelVariation.scaledRowEventBound, channelOnVariation, channelVariationBound, channelInputAgreement, deterministicRowMass, deterministicRowEvent, deterministicCommonMass, deterministicChannelAgreement | Derived bounded row scores, contraction on common covering support, canonical law TV contraction, input LawAgree, deterministic point-row pushforward equivalence. |
| B12 | Not included | Legacy CountChannelRow indexing, ragged right-zero-padding, actual normalized input/output correspondence and old count-theorem transfer remain separate. |

The factor function is keyed and recursively computes the product of all other row masses at the first key occurrence; positive factors and the mass identity are derived, not supplied. It is total on absent keys but the identity is restricted to actual occurrences. The normalized mixture is constructed by concatenation and row rescaling on actual input lists; support-independence is a LawAgree proof using cross-scaled row event identities and weighted sums. Distinct common support is supplied by the accepted FiniteSupport construction for contraction. The empty-cover witness is explicitly impossible for a positive input law. Raw list equality is not asserted. All work is abstract finite rational probability on generic types and small toy examples only.

## Candidate inventory

- FFBBP.FiniteChannels.channelAtomsMass
- FFBBP.FiniteChannels.channelAtomsEvent
- FFBBP.FiniteChannels.commonMassOutputMass
- FFBBP.FiniteChannels.commonMassEvent
- FFBBP.FiniteChannels.weightedSumCross
- FFBBP.FiniteChannels.commonMassAgreement
- FFBBP.FiniteChannels.channelScalePositive
- FFBBP.FiniteChannels.rowCoeffPositive
- FFBBP.FiniteChannels.rowCoeffMass
- FFBBP.FiniteChannels.rowCoeffUnique
- FFBBP.FiniteChannels.scaledRowMass
- FFBBP.FiniteChannels.scaledRowAgreement
- FFBBP.FiniteChannels.coveringRowMass
- FFBBP.FiniteChannels.channelOnMass
- FFBBP.FiniteChannels.channelOnEvent
- FFBBP.FiniteChannels.channelOnAgreement
- FFBBP.FiniteChannels.ownSupportCovers
- FFBBP.FiniteChannels.channelOnCanonical
- FFBBP.FiniteChannels.channelCoverNonempty
- FFBBP.ChannelVariation.scaledRowEventBound
- FFBBP.ChannelVariation.channelOnVariation
- FFBBP.ChannelVariation.channelVariationBound
- FFBBP.ChannelVariation.channelInputAgreement
- FFBBP.ChannelVariation.deterministicRowMass
- FFBBP.ChannelVariation.deterministicRowEvent
- FFBBP.ChannelVariation.deterministicCommonMass
- FFBBP.ChannelVariation.deterministicChannelAgreement

## Regression contract

Five new exact Fraction methods cover actual common-row-mass event identities, unequal positive row denominators, duplicate/zero-weight labels, support changes (including absent keys), canonical contraction and deterministic point-row agreement. Compare against an independently aggregated Fraction oracle. These are mathematical toy regression witnesses, not universal proofs. B12 fixtures and formal correspondence remain for 11B.2b.

## Disposition

SUBMITTED — 27 new named candidate declarations, 466 required exact named empty-axiom reports, 71 exact Python methods. 439 prior reports, 66 prior methods, accepted foundation modules, lockfile, toolchain and frozen RC1 preserved. Native compilation and complete named audit, regression, evidence archive hash/CRC, exact source identity, merge and main replay required. No operational, scientific qualification or private runtime change. No stronger coupling inequality, real or measure-theoretic result, decision-rule normalization, or B12 bridge accepted by this candidate.
