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

## Observed acceptance and merge — 2026-11-30

**ACCEPTED AND MERGED** — B09–B11, all 27 new named declarations, on the initial attempt. [Run 46517584385](https://github.com/HMarcusWH/FFBBP/actions/runs/46517584385) on candidate head 9fc07b12a57705524085352107caa58ffc00f7ca passed native Lean job 142197257663 (183 build jobs; 466 distinct exact empty-axiom reports, zero nonempty reports) and Python job 142197256768 (71/71 methods). All 439 earlier ordered report lines exactly match the downloaded 11B.1 main replay. Every root audit name has a matching workflow check, and the ordered root-derived expected report is identical to the downloaded compiler report. No repair, new axiom allowance, accepted-module change, dependency change or frozen RC1 change.

Downloaded ZIPs checked directly in the working container using hashlib and zipfile: both provider SHA-256 digests match, all CRC checks pass, and each archive contains exactly the three expected members. Archive identities:

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| [11B.2a PR 15425087645](https://github.com/HMarcusWH/FFBBP/actions/runs/46517584385/artifacts/15425087645) | 11020 | 91ea739a8c48bbac9eabfd7c77423503cd4d35a721776d33b53526917b9fdaba |
| [11B.1 main 15419651890](https://github.com/HMarcusWH/FFBBP/actions/runs/46500327362/artifacts/15419651890) | 10501 | eb5855c4e976272c6bdf4672da50d0002b42ada53d558ce28de0f7058feae0bf |

| 11B.2a member | Bytes | SHA-256 | Git blob |
| --- | ---: | --- | --- |
| lake-manifest.json | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a | d0d5afd6f802f8159255011089485e0806a64fc1 |
| lean-smoke.log | 33985 | 0fbeef9457f01487480788bb20a856d8f7abdc50e841a12e1b72ed4c7173e744 | f809dc7ee74cab52a4b5c3fb7dca4fc4dd0da877 |
| lean-build.log | 56973 | 6789c348f9a4ca6d4e461dfdbde580660b486bd1102e8a78f16a20fa5bd937b7 | 0c7ba9f4bb75d699cbfee8348095a2665579a15d |

Manifests are byte-identical. The earlier 439-line report has blob de2ff3a1b9696822cf297e2522474593c194ed44. Full exact 466-line report is permanently retained at [BATCH11B2A_AXIOM_REPORT.txt](evidence/BATCH11B2A_AXIOM_REPORT.txt), reconstructed from the hosted audit and matched by Git blob to the local archive member. The checked PR checkout c183dd7cc2c763dacc5fc5dcccbacb6abc325afa, candidate head and [PR #13](https://github.com/HMarcusWH/FFBBP/pull/13) merge ae8629ce1ca8ffbc1fd9037dffe58f58d7f54477 all share tree 9bbed8a47cfefc381d76153919c1eb7db929bfb8; comparison found no file differences. Source blobs: FiniteChannels 33c04b2179e69a7afe584d5df81e26d4d9cabf6b, ChannelVariation 36909e002d2222496c2e921c46c3d83a892aaf49, root 22f5e1c7bb957881dbbc4b11eb40ab9c9f7ba341, workflow c08580269a400c36e88f315590f27a17aab92612, Python examples 9ecfac4735ba13dfedc69af7da3adbd179812a0d, RC1 89375638560b1caa4ad1345d567fcc38a8202d36.

The accepted canonical common-kernel TV inequality uses actual normalized finite rational row laws with unequal positive denominators, derived per-key factor witnesses and support-independent composition. Deterministic point-row agreement and input-law congruence are verified. B12 remains open: the prior CountChannelRow inequality has not yet been connected by an exact indexed/padded representation proof to these constructors. The 40-group historical denominator is unchanged (425 extension declarations + 40 original scoped declarations + 1 smoke theorem). main replay passed and reconciled. Existing maintenance warnings remain, including four if_pos/if_neg deprecations in FiniteChannels. This acceptance is not warning-free, independent mathematical peer review, general measure theory or operational qualification. Next [11B.2b](BATCH11B2B_PLAN.md).

## Post-merge native replay — 2026-11-30

[Run 46528531610](https://github.com/HMarcusWH/FFBBP/actions/runs/46528531610) on merge ae8629ce1ca8ffbc1fd9037dffe58f58d7f54477 passed 183 Lean build jobs, all 466 exact empty-axiom reports, and 71/71 Python tests (jobs 142235973454 and 142235973215). The [main artifact 15429449524](https://github.com/HMarcusWH/FFBBP/actions/runs/46528531610/artifacts/15429449524) and PR artifact 15425087645 were checked directly using Python hashlib and zipfile. Both ZIP CRC checks passed with the three expected members. Replay archive 11028 bytes, SHA-256 370f3589fe0a9fc63ba774d348edbd0b317dc2733768e5cd3a99b54d9398324a; PR archive 11020 bytes, SHA-256 91ea739a8c48bbac9eabfd7c77423503cd4d35a721776d33b53526917b9fdaba. Both match provider digests. Both exact report members are byte-identical (33985 bytes, SHA-256 0fbeef9457f01487480788bb20a856d8f7abdc50e841a12e1b72ed4c7173e744, Git blob f809dc7ee74cab52a4b5c3fb7dca4fc4dd0da877); both manifests are byte-identical (3123 bytes, SHA-256 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a, Git blob d0d5afd6f802f8159255011089485e0806a64fc1). Replay build log 56980 bytes, SHA-256 e39f1db9119c1e39acf968d619539487b1cad9b04f3e98c98b8785e3da491a4c, Git blob 6dde16019e3768b7114f0d72ba0955e961b8cbd9. 11B.2a closed within finite rational scope. Next B12 in 11B.2b. This is repeat hosted verification, not independent third-party checking.
