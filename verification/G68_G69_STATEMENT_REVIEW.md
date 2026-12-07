# G68–G69 — standalone mathematical statement review

Date: 2026-12-06. Pinned parent: `e51b4662802e014f9f2abf0b297442189659e6ae`. Baseline: 845 named empty-axiom reports, 120 Python regression methods and 201 native build jobs, with Batch 12.20 main replay reconciled.

## Scope and source disposition

The G64–G80 consolidated mathematical reference dated 2026-11-24 contains two standard absolute-loss lower bounds. The source identifies the results as standard principles and makes no originality claim. This review concerns those abstract probability statements only, not the underlying archived documents or any system implementation. The [public crosswalk](../archive-index/G63_G149_CROSSWALK.csv) supplies round identifiers. No private storage identifiers, original source material, operational claims or executable material are imported by this review. Publication and foundational policies remain unchanged.

## Statement comparison

| Round | Mathematical meaning | Existing evidence | Disposition |
| --- | --- | --- | --- |
| G68 | For a common probability law and a common scalar-valued function, the larger of the two expected absolute distances to two fixed scalar endpoints is at least half the endpoint distance. Equality of individual marginals alone is not the common-law assumption. | M01.03 and M10.01 establish squared-distance statements; Batch 12.20 proves their common doubled-grid correspondence. These are not absolute-distance statements. | Finite absolute-distance correspondence not yet accepted as a named result in the reviewed inventory. |
| G69 | For two probability laws, the analogous absolute-distance bound includes the factor one minus total variation. The source describes the general common-dominating-measure version and its overlap argument. | Batch 11A proves finite normalized TV and bounded-expectation statements; later batches provide other finite decision bounds. Those statements have different conclusions and do not alone certify the proposed absolute-loss result. | Finite correspondence remains a candidate; general measures, real-valued expectations and broader statistical interpretations remain outside the checked scope. |

The intended finite correspondence uses the existing positive-mass weighted-list laws, an explicitly shared scalar function on a common abstract domain, natural-coordinate endpoints, and exact rational comparisons. A standard textbook example may be stated directly using finite laws without constructing an observation model. The intended G68 statement is a lower bound for arbitrary permitted functions, not a proof of an inference method or its accuracy. For G69 the lower bound is zero at unit variation; this is not a guarantee of accuracy.

## Existing reusable evidence

The following declarations are present with empty-axiom reports in the retained [845-name report](evidence/BATCH12_20_AXIOM_REPORT.txt). Their current theorem statements were inspected.

- `FFBBP.FiniteSupport.commonCountWeighted` and `commonSupportMasses`: finite weighted-sum correspondence and common-denominator mass accounting.
- `FFBBP.FiniteVariation.variationHalfL1`: actual normalized finite half-L1 variation.
- `FFBBP.VariationProperties.variationUnitBound` and `variationZeroIff`: unit bound and exact law-agreement characterization.
- `FFBBP.FiniteLaw.expectationPushforward`: finite expectation transport.
- `FFBBP.DoubledGridSquaredDistance.doubledGridSharpness`: accepted squared-distance correspondence, not an absolute-distance result.

The inspected finite probability source contains a private natural-coordinate gap triangle lemma. It is not a separately audited public declaration. The review does not promote a private helper or any uninspected dependency into a verified endpoint.

## Proposed acceptance boundary

Review each future textbook proposition for its exact coordinate domain, positive-mass assumption and full-law hypothesis. Keep the two absolute-distance statements distinct from the existing squared-distance statements. A new named result requires a direct proof, the unchanged strict axiom gate, exact regression checks and final main replay. Edge-case review must distinguish equal laws, distinct representations of equal laws, disjoint supports, repeated atoms, zero-weight rows and coincident endpoints. The general real-valued and measure-theoretic statements remain separate, as do independent mathematical review and release decisions.

**Disposition:** documentary statement review complete within the above scope. No new theorem, test, native execution, applied method, publication of the original archive or release approval. The existing 845-name accepted report and executable source are unchanged.

## Batch 12.21 evidence overlay and G69 review

Date: 2026-12-06. Reviewed source commit `a2dc1848c3d3147b640ddfd635c166cf0dfd8023`. See [Batch 12.21 final acceptance](BATCH12_21_SHARED_ABSOLUTE_DISTANCE.md) and the [857-name permanent report](evidence/BATCH12_21_AXIOM_REPORT.txt).

G68's finite shared-law statement is now supported by the audited declaration `FFBBP.SharedAbsoluteDistance.sharedAbsoluteDistanceLowerBound`. The theorem has one positive finite law, one arbitrary natural-valued function on its abstract domain, and two natural-number endpoints. Its conclusion is a disjunction of exact rational comparisons. It does not derive the common-law assumption, establish the general two-law statement, or change the M-series squared-distance propositions.

For G69, the reviewed statements `FiniteSupport.commonCountWeighted`, `FiniteSupport.commonSupportMasses`, `FiniteVariation.variationHalfL1`, `VariationProperties.variationUnitBound` and `VariationProperties.variationZeroIff` remain in the accepted inventory. They concern weighted-sum accounting, mass, half-L1 variation and equality of laws. None of those inspected statements is the claimed two-law absolute-distance bound. The G68 theorem likewise uses a single law, not two potentially distinct laws. This comparison does not amount to a full-library theorem search.

The two-law conclusion remains proposed, not accepted. Any standalone mathematical assessment must keep finite normalization, coordinate domain, positive-mass assumptions, law agreement, and the difference between lower bounds and attained equalities explicit. General real-valued and measure-theoretic extensions remain separate.

**Disposition:** G68 finite correspondence accepted; G69 statement/evidence review updated; no new proof, executable source, regression method, native run, applied construction or operational qualification added. Strict foundation and publication policies are unchanged.

## Batch 12.22 acceptance and Batch 12.23 consolidated review

Date: 2026-12-07. The earlier candidate dispositions above are historical. The [G69 acceptance record](BATCH12_22_TWO_LAW_ABSOLUTE_DISTANCE.md) establishes the finite two-law correspondence, normalized overlap complement, unscaled expectation agreement, threshold invariance and equal-law threshold correspondence. Both native runs passed all 871 exact named reports, 122 regression methods and 203 build jobs; the permanent evidence is reconciled. The [consolidated review](BATCH12_23_G68_G69_CONSOLIDATED_REVIEW.md) records the correspondence of the two accepted finite statements and their limits. The review does not add a separately named specialization theorem, unrestricted real-valued or measure-theoretic statements, or independent qualification. Next proposed mathematical statement review: G95.
