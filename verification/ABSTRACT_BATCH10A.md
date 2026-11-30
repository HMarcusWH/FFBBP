# Batch 10A — normalized finite laws

Date: 2026-11-30 (Europe/Stockholm). Draft implementation from the [accepted Batch 9 replay baseline](https://github.com/HMarcusWH/FFBBP/commit/dfc95634c181e451efd8857a550bfb193d603750), following [Batch 10 plan](BATCH10_PLAN.md). The 40 editorial groups, 41 prior accepted named reports, 29 prior Python tests and frozen RC1 edition are unchanged. This is the first stage of the extension campaign, not another editorial-group coverage count.

## Representation and precise claims

The new `FFBBP/Foundations/FiniteLaw.lean` module defines a generic weighted-atom law with derived natural total mass and an intrinsic positivity proof, Boolean event evaluation and atom probability, nonnegative rational representatives with positive denominators, explicit cross-multiplied equality and order, normalized probability operations, positive weight rescaling, split-atom equivalence, and deterministic pushforward. No quotient equality, function extensionality, classical choice, floating point or integer division is required by the representation. No assumption of unique labels, nonzero individual weights or complete external enumeration is made: the weighted list itself is the finite mass representation. Observational law agreement is pointwise rational equality of all Boolean event probabilities; no claim that it coincides with record equality, nor an unproved singleton-to-event converse.

| Family | Candidate declarations (FFBBP.FiniteLaw) | Precise scope |
| --- | --- | --- |
| B10A.01 | normalizationExists, massZeroIff, noZeroLaw, eventCountBounds, eventCountWhole, eventCountEmpty, probabilityNormalization | Positive total mass is necessary and sufficient for constructing a normalized law. Empty and all-zero lists cannot construct one. Boolean event counts are bounded by total mass; normalized whole and empty events are one and zero, all probabilities lie between zero and one. |
| B10A.02 | eventCountComplement, eventCountDisjointUnion, probabilityComplement, probabilityDisjointUnion | Complement partition and disjoint-union identities hold for arbitrary weighted lists, and yield normalized addition identities under cross-multiplied rational equivalence. |
| B10A.03 | ratioEqRefl, ratioEqSymm, ratioEqTrans, ratioLeRefl, ratioLeTrans, ratioLeTotal, ratioLeAntisymm, ratioLeCongr, ratioMulCongr, ratioAddCongr, ratioScaleEq, ratioAddCommon, lawAgreeRefl, lawAgreeSymm, lawAgreeTrans, scaleMass, scaleEventCount, rescaleAgreement, splitAtomCounts, splitAtomAgreement | Positive-denominator rational representatives have an explicit equivalence and total preorder (antisymmetry modulo equivalence); addition and multiplication respect it. Positive scaling preserves the law. Duplicate-label atom splitting preserves mass, every event count and normalized law agreement. Raw record or function equality is not asserted. |
| B10A.04 | mapMass, mapEventCount, pushforwardProbability, pushforwardCongr, pushforwardIdentity, pushforwardComposition | Common deterministic transformations preserve mass and satisfy the pullback event rule. Law equivalence, identity and composition hold observationally, without identifying raw lists. Duplicate mapped labels are evaluated by total weight. |

All 37 public theorem candidates are included in the named strict audit. Their complete transitive axiom dependency reports cover the material private helper chains; this is not a new library-wide audit. Previously verified arithmetic helper bodies are reused privately so accepted modules need no simultaneous refactor.

## Tests

Five added deterministic exact Fraction methods: normalization and zero-mass rejection; complement/disjoint additivity and overlap identity; cross-multiplied equivalence, order, addition/multiplication and scale compatibility; split/rescale invariance with zero weights; and many-to-one pushforward and composition. Tests are independent finite-grid witnesses, not a proof of the general propositions. All 29 prior test methods and their source are unchanged.

## Disposition

SUBMITTED — require native compilation, 78/78 exact named empty axiom-dependency reports, 34/34 Python methods, evidence retention, source and lockfile matching, local archive verification where accessible, merge and main replay. No new proof acceptance until these gates pass. The existing 40/40 scoped editorial-group inventory remains unchanged; separate family status tracks this upgrade.

Excluded from 10A: product law construction, positive-event conditional normalization, weighted moments and moment inequality (10B); arbitrary-n Bernoulli variance (10C); conditional mean and total variance from joint weights (10D); general signed rational and real coordinates, measure-theoretic probability, analytic limits, full statement-gap closure, independent review, rights and release decisions. No operational or private-runtime work is included.

## Observed acceptance and merge — 2026-11-30

**ACCEPTED — all 37 new public declarations, four scoped families.** [Run 46344245210](https://github.com/HMarcusWH/FFBBP/actions/runs/46344245210) passed both jobs on head 0939b33cde27426c55b3aab5a8ef1edf96a221ce. Lean job 141602742841: Lean 4.35.0, 165 successful build jobs, 78 distinct named axiom-free reports. Python job 141602742524: 34/34 under Python 3.14.4. The original 41 names and 29 tests remain accepted. No repair or policy exception was needed.

[Artifact 15343582058](https://github.com/HMarcusWH/FFBBP/actions/runs/46344245210/artifacts/15343582058) downloaded and locally inspected: 3403 bytes, SHA-256 `df22c2bdac0fcbb5dfaaefcd59bd288337243c941e1c75efaf3bacff6173d243` matches provider. ZIP CRC check passed, all three members present. Manifest contains nine pinned packages.

| Member | Bytes | SHA-256 |
| --- | ---: | --- |
| lean-smoke.log | 5586 | f695dfd113ee5956a57a7880754f521a6f332e22a9ba11a38f8048281390d48d |
| lake-manifest.json | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a |
| lean-build.log | 8418 | dba33d27d5eb29091eedff7d9cb10eb23e18d4ef826039f1f86dd4b6339043a0 |

The archived compiler report Git blob 802d4d1a48356e75d511ca1404c69bb18d91eb49 exactly matches the generated list from the root audit and is retained at [BATCH10A_AXIOM_REPORT.txt](evidence/BATCH10A_AXIOM_REPORT.txt). Manifest Git blob d0d5afd6f802f8159255011089485e0806a64fc1 matches the pinned lockfile. Tested PR checkout 721c2cd4c63bccbf34e8104bbfa8322217b0c9c7, candidate head and [merge edfce779591897c372a9c9f70d258c11a1f30ee0](https://github.com/HMarcusWH/FFBBP/commit/edfce779591897c372a9c9f70d258c11a1f30ee0) have identical tree `b4da5016aad2b6128231763876c093f811bc1d2c`. FiniteLaw.lean blob 9f4f50d48362d373117a52d0f0904508e28a9995; root a50fb0c27db58e8205f62d9004f52c9e006ed6d1; workflow f574f8b9af2cfa7d967c91cfa004872ddbd75804; Python 259a8e75bd8e156e754743c3858ddbf09b24df6a. Frozen edition and all prior modules unchanged. Post-merge replay is a separate gate.

B10A.01–04 have verified scoped evidence. The 40-group denominator is unchanged. Remaining 10B–D work and analytical, independent review, rights and licensing obligations are not accepted by this record.

## Post-merge native replay — 2026-11-30

[Main push run 46406656806](https://github.com/HMarcusWH/FFBBP/actions/runs/46406656806) on merge edfce779591897c372a9c9f70d258c11a1f30ee0 completed both jobs. Lean job 141806660047: 165 successful build jobs, 78 exact named axiom-free reports, no nonempty axiom report. Python job 141806659650: 34/34 methods passed. [Artifact 15372266092](https://github.com/HMarcusWH/FFBBP/actions/runs/46406656806/artifacts/15372266092) was downloaded and locally inspected: 3399 bytes, SHA-256 `b1ca6dddc53f0e1d33d536db2ae79a8ca24ccd55dda7257eb6a2455756f28de8` matches provider; ZIP CRC verification passed. Manifest and compiler report were compared byte-for-byte against the PR archive and both match exactly, including their pinned Git blobs. Build log differs, and records 165 successful jobs.

| Member | Bytes | SHA-256 |
| --- | ---: | --- |
| lake-manifest.json | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a |
| lean-smoke.log | 5586 | f695dfd113ee5956a57a7880754f521a6f332e22a9ba11a38f8048281390d48d |
| lean-build.log | 8415 | 343b2ef2e2d8303ffb4ec7c8b02a1a8b670617114c13ddb3636b8f23498417d5 |

Batch 10A is closed at its exact scoped acceptance level. This repeat hosted verification is not independent third-party reproduction. No prior mathematical source, executable input, lockfile, original group coverage or frozen RC1 changed.
