# Batch 12.29 — G75 public evidence-independence correspondence review

Date: 2026-12-08. Pinned reconciled parent `298ebff4a33f8c981ac4a72d24fbd10a7135c1bd`, tree `60aa3c1e48a9c907f670016c5ed64fc467792f81`. Entry: Batch 12.28 public G70–G71 correspondence assessment, following the accepted Batch 12.27 native main replay (run 48060533302). This is a documentary review of standalone mathematical probability and set statements only.

## 1. Source scope and evidence

The [G63–G149 crosswalk](../archive-index/G63_G149_CROSSWALK.csv) describes G75 as a finite proof candidate for the conditional likelihood factor of a duplicated observation and the identified-set effect of duplicating then projecting. It explicitly requires a compatible positive conditioning event and separates conditional mutual information. The original historical G75 text was not inspected in this assessment; no complete historical formulation, private material or applied claim is reconstructed. The available public statement anchors are M02.04 and M14.03 in [FOUNDATIONS.md](../mathematics/FOUNDATIONS.md) and [ABSTRACT_STATEMENT_INVENTORY.md](ABSTRACT_STATEMENT_INVENTORY.md). The following distinctions are documentary interpretations of those anchors, not recovered historical wording.

| Inspected source | Pinned Git blob |
| --- | --- |
| archive-index/G63_G149_CROSSWALK.csv | a784491c75b1b865f80c02212c56108f0bf7ccff |
| mathematics/FOUNDATIONS.md | e2926f1542b8809c64b177bd590aed36a5e2f9d5 |
| FFBBP/Foundations/PrefixLaws.lean | eec550472181163872079f442816c8eb00048ebf |
| FFBBP/Foundations/Structural.lean | eea2612c1545242c695249d6da2b517e42672f99 |
| FFBBP/Foundations/FiniteLaw.lean | 9f4f50d48362d373117a52d0f0904508e28a9995 |
| FFBBP/Foundations/FiniteConditioning.lean | 04f0e260791015b43cb9aa1bdb2ab11a361c0843 |
| FFBBP/Foundations/ConditionalHistory.lean | 778ca9eca570d20d2395c17b4222d22f92919e1d |
| verification/ABSTRACT_BATCH10B.md | 0f98964daa8d975ddf005a02e16ad4fa3ff5a176 |
| FFBBP.lean | 1957a0daf5907462686cc0930b5fa07226596126 |
| .github/workflows/mathematics.yml | e225631177bce7dc29706069ff2e918c307411d7 |
| examples/abstract_counterexamples.py | cff729d4d47d0546638c2c2a3391788f5a18e655 |
| verification/evidence/BATCH12_27_R3_AXIOM_REPORT.txt | 99cf16fb5421dbd67970988e8804d811b96617b4 |

Rechecked all 1,075 unique exact named empty-axiom reports against the full ordered root/workflow inventory. The regression source still has 126 methods. The last accepted native replay has 208 build jobs. No fresh native replay, numerical experiment, or independent third-party review is asserted.

## 2. Existing probability correspondence

All entries in this table are present and empty in the [accepted report](evidence/BATCH12_27_R3_AXIOM_REPORT.txt); the namespace prefix is FFBBP.

| Line | Declaration | Exact scoped contribution |
| ---: | --- | --- |
| 35 | PrefixLaws.m02_conditionalLawAgreement | Equal joint counts on the stated common scale imply equal history counts and equal conditional pairs at positive histories |
| 111 | FiniteLaw.restrictMass | Restricted row mass equals conditioning event count |
| 112 | FiniteLaw.restrictEventCount | Restricted event count corresponds to the intersection event |
| 113 | FiniteLaw.conditionExists | Restricted normalized law exists iff conditioning count is positive |
| 114 | FiniteLaw.nullConditionRejected | No such restricted normalized law at zero count |
| 115 | FiniteLaw.conditionProbability | Exact normalized conditional ratio |
| 116 | FiniteLaw.conditionMultiplication | Conditional multiplication identity for positive event count |
| 117 | FiniteLaw.conditionCertain | Conditioning on B makes B certain |
| 118 | FiniteLaw.conditioningPositiveCongr | Positive conditioning event preserved by normalized law agreement |
| 119 | FiniteLaw.conditionCongr | Conditional laws agree under normalized law agreement and positive counts |

The existing conditionCertain theorem is already a kernel-checked general finite repeated-event certainty result: under 0 < eventCount L.atoms B, the probability of B under condition L B is RatioEq to oneRatio. Its source explicitly uses idempotence of Boolean intersection and the positive denominator. This supports the elementary repeated-event reading of G75 without any new proof. A literal duplicate of the same outcome is not a second independent draw; the two cases must remain distinct. A common null event cannot be treated as an ordinary positive conditioning event, and this result assigns no conditional value there. The result is not a claim about correlated but distinct observations, unknown provenance, or independent acquisitions.

M02.04 is complementary, not identical: its proof concerns equal joint counts on a supplied common future enumeration, and the general regular-conditional-law result remains prose. The existing normalized conditioning theorems permit LawAgree without raw row equality. Do not equate these two representation levels.

Relevant existing regression methods include test_m02_conditional_law_agreement and test_b10b_conditional_multiplication_and_null_rejection. They are part of the accepted 126-method suite. They are not new G75-specific tests.

Disposition: repeated-event certainty is already established in the scoped finite positive-event setting. A dedicated literal-duplication correspondence is not separately named in the reviewed inventory; do not inflate the accepted count by rebranding existing theorems. Any stronger interpretation of the original G75 statement remains unverified.

## 3. Identified-set and projection correspondence

| Line | Declaration | Exact scoped contribution |
| ---: | --- | --- |
| 26 | StructuralFoundations.m14_coarseningInclusion | Compatible models are preserved under a common law transformation, and identified-set membership implies membership after transformation |
| 73 | FiniteLaw.mapMass | Deterministic mapping preserves total weight |
| 74 | FiniteLaw.mapEventCount | Mapped event count equals preimage event count |
| 75 | FiniteLaw.pushforwardProbability | Exact normalized pushforward probability |
| 76 | FiniteLaw.pushforwardCongr | Normalized law agreement preserved under a common deterministic map |
| 77 | FiniteLaw.pushforwardIdentity | Identity map preserves normalized law |
| 78 | FiniteLaw.pushforwardComposition | Successive maps agree with their composition as normalized laws |

M14.03 is a one-way inclusion for any common transformation. It does not assert equality for every transformation. A literal copying operation and projection back to the original value are a special reversible representation change on the attained image, not new independent information. The ordinary mathematical distinction is between general information-losing transformations and those with a left inverse on the represented image. The reviewed public source already contains generic pushforward identity and composition results; a separate named G75 correspondence and an identified-set equality statement for that special case have not been established by the reviewed named endpoints. In particular, StructuralFoundations.IdentifiedSet uses equality in an abstract law type, while finite weighted law equivalence is LawAgree, not equality of atom lists. Any proposed correspondence needs its exact relation and representation premises specified; it must not silently replace normalized equivalence by syntactic equality.

Disposition: generic transformation inclusion and finite pushforward support are accepted. Dedicated G75 equality correspondence remains a scoped mathematical review item. No new proof or method of recovering a mechanism is proposed here.

## 4. Information-theoretic boundary

Conditional mutual information is a separate analytical claim. The crosswalk does not provide the complete historical statement. Its interpretation would require a declared joint law, conditional-probability conventions, a logarithm base, entropy/divergence domains and treatment of null events. The accepted integer-ratio conditional certainty and pushforward statements do not by themselves establish a named conditional mutual information identity. No analytical closure or new information-theoretic proof is asserted.

## 5. Disposition and next work

The public G75 statement assessment is complete. It distinguishes an existing named finite certainty theorem, supporting conditional and pushforward results, a remaining specific mathematical correspondence, and the separate information-theoretic question. The original G75 historical text remains an unreviewed provenance item. This is not acceptance of the full historical G75 claim or a new executable batch.

The strict baseline remains 1,075 named declarations, 126 regression methods and 208 native build jobs. Preserve the existing G70/G71 residual review items, previous mathematical statements, failure and acceptance evidence, frozen RC1, dependency lock, strict foundational policy, and public scope. No application-specific inference, acquisition, optimization or deployment procedure is included. Independent review/reproduction, licensing and release authorization remain outstanding.

Next proposed entry: separate documentary assessment of M15.02, distinguishing the existing finite conditional count bound from its normalized probability interpretation and general measurable-set claims. A later scoped proof decision should use the consolidated mathematical gap inventory rather than duplicate accepted endpoints. No new theorem inventory is frozen by this review.

**Disposition: public G75 correspondence assessment complete; no new native theorem acceptance.**
