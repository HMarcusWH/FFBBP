# Batch 12.28 — G70–G71 public mathematical correspondence review

Date: 2026-12-08. Pinned reconciled parent `86e9cc475889b60cf769c5a4ed6f30c0523184a2`, tree `79f0e800a7ab40fe61fd9de4e23355b758d909e4`. Entry: Batch 12.27 final acceptance, PR #40 and main replay 48060533302. This is a documentary statement review, not an executable proof batch. It covers only the public mathematical statements and evidence actually inspected.

## 1. Scope and source provenance

The controlling public [G63–G149 crosswalk](../archive-index/G63_G149_CROSSWALK.csv) classifies G70 and G71 as correspondence reviews. G70 is the common-positive-likelihood prior-odds statement with a separate information-theoretic extension. G71 is the relation between identification, constancy on observation-law fibers and factorization. The original historical G70/G71 documents were not located by the preceding targeted Drive searches; this review does not certify their complete contents or import private material. The [public exposition](../mathematics/FOUNDATIONS.md) M01, the [statement inventory](ABSTRACT_STATEMENT_INVENTORY.md), the [Batch 12.1 structural audit](BATCH12_1_STRUCTURAL_AUDIT.md), and the [Batch 12.15 acceptance](BATCH12_15_TWO_WEIGHT_NORMALIZATION.md) are the available statement anchors. Standard mathematical clarifications below are labeled as review interpretations, not recovered historical wording.

| Inspected source | Pinned Git blob |
| --- | --- |
| archive-index/G63_G149_CROSSWALK.csv | a784491c75b1b865f80c02212c56108f0bf7ccff |
| mathematics/FOUNDATIONS.md | e2926f1542b8809c64b177bd590aed36a5e2f9d5 |
| FFBBP/Foundations/Structural.lean | eea2612c1545242c695249d6da2b517e42672f99 |
| FFBBP/Foundations/FiniteProbability.lean | 64abcc74f2d279b0d0017595b8042046a0a22cf9 |
| FFBBP/Foundations/FiniteTwoWeightNormalization.lean | 2eb5c01a396673a3a4ef0d77402fd65aad736a2a |
| FFBBP/Foundations/FiniteLaw.lean | 9f4f50d48362d373117a52d0f0904508e28a9995 |
| FFBBP.lean | 1957a0daf5907462686cc0930b5fa07226596126 |
| .github/workflows/mathematics.yml | e225631177bce7dc29706069ff2e918c307411d7 |
| examples/abstract_counterexamples.py | cff729d4d47d0546638c2c2a3391788f5a18e655 |
| verification/evidence/BATCH12_27_R3_AXIOM_REPORT.txt | 99cf16fb5421dbd67970988e8804d811b96617b4 |

The full ordered root and workflow inventory was rechecked against all 1,075 distinct empty-axiom report lines; all match. The regression source still contains 126 methods. The last accepted native replay has 208 jobs. No fresh native replay, fresh regression execution or independent third-party review is asserted by this documentary assessment.

## 2. G70 — common-positive-likelihood correspondence

### Existing accepted evidence

The [permanent report](evidence/BATCH12_27_R3_AXIOM_REPORT.txt) includes the following exact named entries:

| Report line | Declaration (FFBBP namespace) | Scope |
| ---: | --- | --- |
| 27 | FiniteProbability.m01_priorOddsCounts | Positive prior counts p,q and common positive count l; positivity, factorization and odds cross-product equality |
| 812 | FiniteTwoWeightNormalization.twoWeightEventCounts | Actual Boolean event counts |
| 813 | FiniteTwoWeightNormalization.commonWeightRows | Scaled rows |
| 814 | FiniteTwoWeightNormalization.commonWeightMass | Scaled total mass |
| 815 | FiniteTwoWeightNormalization.commonWeightAgreement | Common positive rescaling preserves normalized event law |
| 816 | FiniteTwoWeightNormalization.commonWeightOddsCounts | Correspondence of actual event-count cross-products |
| 817 | FiniteTwoWeightNormalization.normalizedOddsEquality | Positive denominator-event counts and normalized cross-product equality |

The count proof is conditional on the supplied common positive integer likelihood count; it does not derive likelihood equality. The normalization proof concerns an actual two-atom Boolean weighted law and its positive integer rescaling. The public M01.02 prose is more general: equal observation laws and positive prior weights give Bayes factor one almost surely under the common law. The historical regression methods test_m01_prior_odds and test_b12_15_two_weight_normalization support the finite arithmetic correspondence, not the general likelihood claim.

### Statement distinctions

FiniteLaw.LawAgree is equality of normalized probabilities in the sense of RatioEq for every Boolean event, not equality of row lists or of unreduced numerators and denominators. A shared probability can be represented by different positive total masses and different raw counts. The existing generic LawAgree, probability and atomProbability definitions allow a pointwise finite observation-event interpretation, but this review does not register a new named likelihood theorem. At a compatible event with common positive probability the common-factor cancellation interpretation is appropriate; at a common zero-probability event it is not a defined conditional update. A singleton interpretation needs a decidable equality predicate or an explicitly supplied singleton Boolean event. Do not equate exact normalized law agreement with merely matching individual marginals.

Disposition: scoped common-positive-integer-factor correspondence already accepted; an explicitly named finite observation-law-to-common-factor correspondence is not established by the reviewed named endpoints. General likelihood density existence, equality of versions almost everywhere, and any continuous observation-law assertion remain separate. The audit does not require modifying the existing proof bodies or expanding their claims.

### Information-theoretic boundary

The public crosswalk specifies a separate mutual-information identity extension, but not its full historical formulation. A conventional finite-alphabet statement for future independent mathematical review would use a normalized joint probability mass function, consistent marginals, and a fixed logarithm base greater than one. Its entropy and divergence expressions require explicit zero-mass conventions: terms of zero joint mass contribute zero, and conditional distributions at zero marginal mass need not be evaluated. For general KL divergence, positive mass with zero reference mass requires an extended-value convention or an explicit support premise. The standard entropy-difference and expected-divergence formulations of mutual information are not named results of the existing integer-ratio proof. Logarithms, entropy, divergence, and the intended domain must be separately specified and proved before any claim of formal correspondence. No particular historical identity is reconstructed here, and no new analytical theorem, inference procedure, or operational use is admitted.

## 3. G71 — observation-law fiber constancy

The accepted declaration FFBBP.StructuralFoundations.m01_observationLawFactorization appears at report line 22. Its definition of Identifiable uses equality in the declared law type L, and its primitive quotient uses the relation O a = O b. Its two components are:

| Component | Evidence and scope |
| --- | --- |
| Identifiable O q | Definition: q is constant on every fiber of O |
| Forward factorization | Constructs a factor using Quot.lift q with the supplied fiber-constancy proof |
| Pointwise uniqueness | Quot.ind on the represented classes proves g z = f z for every quotient element z |
| Converse | Given the explicitly supplied quotient-soundness premise and a factorization, derives fiber constancy using congruence and transitivity |

Pointwise uniqueness is not equality of functions by extensionality. The soundness premise in the converse is not discharged merely because the declaration reports an empty axiom set. It is an explicit mathematical hypothesis, retained under the controlling strict policy. Also distinguish equality of the abstract observed-law values from the separate FiniteLaw.LawAgree relation on row representations; no identification between those representations is implied by the generic structural theorem.

The ordinary mathematical factorization equivalence in the public prose is standard. A constructive relational description on the attained image can be considered separately from equality in the primitive quotient: it records a unique value for each represented observation law under the appropriate fiber-constancy condition, without requiring equality of functions or a choice of representatives. This is a possible mathematical statement formulation, not a proof accepted in this review, and not a claim that the original quotient premise has been removed. No general factor recovery algorithm, mechanism identification claim, or application is proposed.

Disposition: existing forward and pointwise uniqueness statements accepted; converse retains explicit quotient-soundness premise. Preserve the earlier M01.01 classification and the original source. Any distinct constructive image/relational formulation must receive its own statement and proof review before executable implementation. A conventional quotient equality result involving standard foundational axioms may be documented separately, but may not be accepted under the strict category-A gate.

## 4. Review closure and remaining work

Both scheduled public correspondence reviews are complete. No new named declaration, new regression method, native run, foundational policy change, or theorem promotion is claimed. The accepted inventory remains 1,075 named reports, 126 regression methods and 208 build jobs. Neither the wider historical G70/G71 claims nor the general analytical results are declared closed.

Proposed next entry: a separate statement-level assessment of G75 (duplicate-observation probability and compatibility correspondence), followed by M15.02; retain the finite G70 correspondence and G71 structural formulation as scoped outstanding mathematical candidates until their exact statements and boundaries are separately approved. G70 information theory and the general likelihood theorem remain separate analytical work. The original historical G70/G71 records remain an outstanding provenance item. This order prioritizes correspondence review over duplicating already accepted endpoints, and does not freeze a new theorem count or authorize application-specific implementation.

Preserve prior 1,075 names and proofs, the strict [foundational policy](BATCH12_3_FOUNDATIONAL_DECISION.md), historical review sets, all accepted and failed evidence, frozen RC1, dependency lock, and [publication scope](../governance/PUBLICATION_SCOPE.md). Independent reproduction, independent mathematical review, licensing and release authorization remain outstanding.

**Disposition: public G70–G71 correspondence assessment complete; no new native theorem acceptance.**
