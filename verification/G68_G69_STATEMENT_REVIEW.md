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
