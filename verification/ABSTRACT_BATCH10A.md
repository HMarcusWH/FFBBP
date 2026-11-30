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
