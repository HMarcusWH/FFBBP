# Batch 11 — normalized finite probability inequalities and statistical decision theory

Date: 2026-11-30. Proposed mathematical construction campaign, based on the [remaining roadmap](REMAINING_BUILD.md), the [40-group inventory](ABSTRACT_STATEMENT_INVENTORY.md), the actual [public exposition](../mathematics/FOUNDATIONS.md) and the [accepted Batch 10D.2 evidence](ABSTRACT_BATCH10D2.md). Batch 10 has 306 named axiom-free declarations including one smoke theorem and 54 exact Python test methods. Its [final post-merge replay](https://github.com/HMarcusWH/FFBBP/actions/runs/46451137144) passed and is reconciled. No Batch 11 proof is accepted by this plan.

## 1. Targeted review of the remaining obligations

This is a targeted gap review for the next finite mathematical campaign, not an exhaustive independent review of all subclaims in all forty groups. The original editorial group denominator and the pinned Batch 9 coverage classifications remain unchanged.

| Public group | Existing exact evidence | Remaining finite obligation / proposed stage |
| --- | --- | --- |
| M05.01–04 | Fixed count examples, rational-grid metric/conditioning and horizon bounds; Batch 10C now constructs full independent weighted word laws | Derive the normalized finite TV interpretation and explicitly connect the original fixed examples / horizon count identities where valid (11A–B, 11D). Real weak/Wasserstein and horizon limits remain 13–15. |
| M01.02–03, M09.02, M10.01 | Common-likelihood odds, weighted squared-risk count bounds, rational-grid binary loss and midpoint sharpness | Explicit normalized finite probability, risk and midpoint interpretations under the existing hypotheses (11D). General real estimators remain 13–15. |
| M06.01–02 | Batch 10D.2 actual finite mean/tower/variance and mixture | Finite rational upgrade accepted; no new conditional variance proof needed for Batch 11. |
| M08.02 | Four-cell numerator inequalities | Instantiate via actual Boolean events and derived cell masses, normalized rational inequalities (11D). |
| M11.01–02 | Bernoulli separation and binary common-limit count bound | 11A derive TV-to-bounded-expectation from normalized laws; 11B finite product bound; 11C actual finite normalized rule semantics and finite perturbation inequalities. Analytical limit passage remains 15. |
| M12.01–02 | Common-law score normalization and perturbation assumptions, uniform-count sharpness | 11A–C discharge the relevant finite probability and score assumptions, then verify actual finite randomized normalization under stated finite premises. Infinite-family minimax limit remains 15. |
| M13.02–03 | Rational-grid constructive witnesses | Explicit normalized finite parity/face event interpretation, endpoint distinction (11D). No claim of a real interval theorem. |
| M14.01–03 | Finite L1 channel count inequality, fixed parity loss and compatible-set inclusion | 11A establish normalized finite TV and deterministic-map contraction; 11B link to existing count channel inequality if a full row normalization bridge is available; 11D fixed parity-law interpretation. General channels and measure theory remain later work. |
| M15.01 | Batch 10C arbitrary-positive-n rational Bernoulli sampling variance | Finite upgrade accepted. Real square-root and analytical statements remain outside the bridge. |
| M15.02 | Four-cell coverage and diameter-numerator bounds with explicit cell and diameter premises | 11D derive finite probability/expected-value interpretations from actual finite random sets and explicit coverage premises. General measurable or infinite diameters remain 14–15. |
| M02.01–04, M03.01 | Scoped prefix, cylinder operation, conditional count and quotient results | Structural generation and quotient premises remain Batch 12; general product sigma-algebra/regular conditional distributions remain Batch 14. |
| M03.02, M04.02, M08.01, M16.01–03 | Fixed weighted/count examples, some unnormalized covariance interpretations | Review residual normalized finite interpretation debt after the central Batch 11 lemmas. Do not silently classify signed covariance claims as discharged by nonnegative-coordinate moments. |

## 2. Staging and next PR boundary

- **11A (next PR): finite total variation and bounded integrals.** Construct a common-support normalized TV distance directly on arbitrary finite weighted laws, prove representation invariance, the event characterization and bounded-expectation inequalities.
- 11B: finite product and common-map/channel distance bounds, with explicit support and probability normalization. Relate to the existing count inequalities; do not assume count vectors already represent the required probability laws.
- 11C: finite randomized rule normalization and finite statistical decision inequalities on abstract finite spaces, including common-reference bounds and uniform-rule equality cases. No operational decision system or model-specific method.
- 11D: normalized finite risk, coverage, fixed-example and identified-set interpretation debt, with the original statement-specific premises preserved. Split further if review warrants. Any omitted obligation remains explicit, not marked complete by an unrelated lemma.

The immediate next PR is 11A alone. Its acceptance/replay establishes a reusable finite mathematical interface for the subsequent stages; no new executable deployment code, external datasets, or private-runtime integration.

## 3. 11A exact representation contract

Use existing Law X, Ratio, RatioEq, RatioLE, probability, atomProbability, LawAgree, totalMass, weightedSum and expectation, for arbitrary X with explicit DecidableEq X. Proposed new files FiniteSupport.lean and FiniteVariation.lean (or one file if smaller); import FiniteMoments.lean and accepted arithmetic. Retain all accepted modules unchanged.

Construct a duplicate-free list of labels from both actual raw atom lists by explicit recursive insertion or an equivalent constructive union. Define an occurrence predicate and prove coverage of every input atom, no duplicate labels, absence, and completeness. Zero-weight rows and repeated labels are legal; no arbitrary external support enumeration may silently omit probability mass. Prove sum-over-labels aggregation for every natural test function by induction from actual rows, including indicator events. If useful, first prove generic aggregation on an explicit complete distinct support and then specialize to the constructed support. Do not use a classical quotient, unproved function extensionality, or a presumed event-agreement-to-expectation converse.

For L,K with positive masses m,n, take the common denominator d=m*n. For each distinct label x, form p_x = atomCount(L,x)*n and q_x = atomCount(K,x)*m. Derive sum p_x=sum q_x=d using the actual finite law accounting. The common-support rows store actual x,p_x,q_x; all subsequent sums must be linked to these constructed rows.

## 4. 11A proof obligations

| ID | Proposed deliverable |
| --- | --- |
| A01 | Distinct complete finite support construction; exact occurrence, absence and no-double-counting lemmas. |
| A02 | Raw atom-count aggregation and arbitrary nonnegative natural weighted-integral accounting; derived common-denominator normalization of both actual laws. |
| A03 | Positive and negative difference sums balance; their sum is the L1 count. Prove all natural subtraction identities and order premises constructively. |
| A04 | Define finite TV as the normalized positive-difference sum; prove equivalence with one-half L1, symmetry, nonnegativity and upper bound one. |
| A05 | Prove two-sided bounds for every Boolean event and construct an attaining event using pointwise count comparison; prove both zero-TV iff LawAgree and independence of the chosen complete distinct support. |
| A06 | Derive the bounded-expectation inequalities for every f : X -> Nat with 0<=f<=c, c>0, interpreted as f/c. Bound both directions by TV and prove the event witness realizes equality in the indicator case. |
| A07 | Prove the triangle inequality and deterministic pushforward contraction through the event characterization, and equality of bounded expectations under LawAgree. Keep arbitrary unbounded/general expectation congruence open unless a finite bound on the actual support is separately constructed and proved. |
| A08 | Representation invariance under positive weight rescaling, duplicate atom splitting, reordering/zero-weight padding where proved via event agreement; finite toy fixtures: identical, disjoint, overlapping and unequal-denominator laws. |

Use constructive Nat arithmetic and explicit branch equality transport. The normalized quantities are positive-denominator representatives, not quotients or floating point. Define a finite TV function only after support accounting is proved, then use the event characterization to prove support independence and invariance. A mere L1 bound on assumed paired count arrays is not sufficient.

### Core integer proof map

For each common-scale row, use the two truncated nonnegative differences a_x=p_x-q_x and b_x=q_x-p_x. Prove p_x+b_x=q_x+a_x by a comparison split; summing and using equal total masses gives sum a_x=sum b_x=Delta. Thus sum gap(p_x,q_x)=2*Delta and 0<=Delta<=d. The proof uses exact cancellation on natural sums, not signed negative truncation. Define TV as Ratio(Delta,d); show equality to Ratio(sum gap,2*d).

For every Boolean event, sum the selected p_x and q_x, and derive both one-sided differences bounded by Delta. The comparison event attaining Delta must be defined on X, not just row indices, and its actual probability linked to atom counts. A proof of event attainment plus universal event bounds gives support-independence, zero-TV characterization and deterministic pushforward contraction without assuming the characterization.

For each bounded nonnegative natural score f(x)<=c, derive the two raw inequalities P_f <= Q_f + c*Delta and Q_f <= P_f + c*Delta, where P_f,Q_f are the actual normalized common-denominator weighted sums before division by c. Transfer these to RatioLE for expectation of f/c using existing ratio arithmetic. Avoid constructing a signed rational difference. A normalized bounded-score bridge is the exact missing finite step in M11.02 and M12.01–02; no claim about asymptotic or operational performance follows.

## 5. 11A regression and verification

Add exact Fraction tests comparing the finite support/count representation against an independent dictionary aggregation oracle, exhaustive finite Boolean events and small bounded natural score grids. Cover unequal denominators, repeated labels, zero weights, disjoint and identical supports, positive rescalings, equivalent split representations, triangle inequality, attaining event and deterministic-map contraction. Use bounded small toy domains only. These tests are regression witnesses, not the general mathematical proof.

The 10D.2 main replay is closed and recorded. Retain the 306 exact prior named reports, all 54 tests, existing proof statements and modules, toolchain, lockfile, frozen RC1 and original 40-group denominator. Freeze an explicit theorem/assumption map for A01–A08; each new public theorem and exposed material support declaration must be audited. No simp-generated dependency, classical choice, placeholders, native_decide, or foundational allowlist relaxation. If a candidate cannot be proved under the strict policy, record the missing premise and do not weaken the statement silently. Require native compilation, exact empty-axiom audit, all tests, local evidence archive hash/CRC/manifest and report verification, tested source identity, merge and main replay.

## 6. Subsequent gates

11B–D have the dependency and scope boundaries above, but their detailed theorem maps must be fixed against the actual accepted 11A interface before implementation. Batch 12 remains structural proof closure. Batches 13–15 remain real/measure-theoretic/analytic campaigns requiring an explicit foundational decision. Do not claim that completion of Batch 10 or finite TV identities closes analytical limits, scientific validation, or any application. Complete statement-level auditing beyond the targeted gap review, independent third-party checking, rights, licensing and release authorization remain separate. Existing deprecation and action-runtime warnings are maintenance work; avoid mixing them with the next mathematical PR.

## 11A acceptance and next stage — 2026-11-30

[11A R1](ABSTRACT_BATCH11A.md) accepted and merged: 80 added declarations, 386 exact axiom-free reports, 60 tests and 178 build jobs. The initial 373/386 audit was repaired by replacing two cancellation proof bodies, eliminating all thirteen nonempty reports. main replay passed and reconciled. The normalized finite TV and bounded-expectation bridge is accepted; no product-distance, stochastic-channel or minimax closure implied. [Detailed Batch 11B plan](BATCH11B_PLAN.md) stages 11B.1 (independent-product and word-law variation) before 11B.2 (common normalized stochastic-row laws), with independent acceptance gates. 11C–D remain proposed.

11A main replay passed: [run 46464478952](https://github.com/HMarcusWH/FFBBP/actions/runs/46464478952), 386 exact named reports and 60 tests, local archive comparison confirmed. Proceed to 11B.1.


## Batch 11B.1 R2 acceptance — 2026-11-30

[11B.1 R2](ABSTRACT_BATCH11B1.md) accepted and merged, 439 exact named empty-axiom reports, 66 Python tests, 181 build jobs. Previous 386 ordered reports identical; failed compilation logs retained. main replay passed and reconciled. B01–B08 closed within finite rational scope. Proceed to [11B.2 detailed plan](BATCH11B2_PLAN.md) after replay; B09–B12, 11C–D and analytical extensions remain open.


## Batch 11B.2a acceptance — 2026-11-30

[B09–B11 accepted and merged](ABSTRACT_BATCH11B2A.md) on first attempt: 466 exact named empty-axiom reports, 71 tests, 183 build jobs, previous 439 ordered reports and manifest unchanged. main replay passed and reconciled. Actual normalized finite rational common-kernel TV contraction with unequal row denominators, support independence and deterministic-row agreement are verified. Proceed to [11B.2b detailed B12 plan](BATCH11B2B_PLAN.md) after replay. Legacy count-channel indexed/padded correspondence, 11C–D and later analytical and independent review remain open.


## Batch 11B.2b R1 acceptance

[B12 accepted and merged](ABSTRACT_BATCH11B2B.md): 521 exact named empty-axiom reports, 77 tests, 185 build jobs. The earlier 466 ordered reports and manifest are unchanged; initial failed compiler log and successful report retained. C01–C07 verified in equal-positive-input-total finite rational scope; optional unequal-input-denominator legacy generalization not asserted. B01–B12 accepted within planned finite scope, with final main replay passed and reconciled. Next [11C detailed staged plan](BATCH11C_PLAN.md) after replay. 11D, Batch 12 and analytical extensions remain open.


## Batch 11C.1 R1 acceptance — 2026-12-01

[D01–D04 accepted and merged](ABSTRACT_BATCH11C1.md): 559 exact named empty-axiom reports, 83 tests, 187 build jobs. Earlier 521 ordered reports and manifest unchanged; original failed log and successful report retained. Actual finite label-law normalization, complement identities and binary sum-of-errors lower bound verified in finite rational scope. main replay passed and reconciled. Next [11C.2 detailed plan](BATCH11C2_PLAN.md) after replay. D05–D08, 11D, Batch 12 and analytical extensions remain open.


## Batch 11C.2a acceptance — 2026-12-01

[D05–D06 accepted and merged](ABSTRACT_BATCH11C2A.md) on the first attempt: 586 exact named empty-axiom reports, 88 tests, 188 build jobs, previous 559 ordered reports and manifest unchanged. Verified finite common-reference mathematical lower bounds, represented-label averaging and actual uniform-law equality witness, within finite rational scope. main replay passed and reconciled. Next [11C.2b detailed plan](BATCH11C2B_PLAN.md) after replay. D07–D08, 11D, Batch 12 and analytical extensions remain open.


## Batch 11C.2b1 acceptance — 2026-12-01

[D07 / E01–E05 accepted and merged](ABSTRACT_BATCH11C2B1.md) on the first attempt: 626 exact named empty-axiom reports, 94 tests, 190 build jobs, previous 586 ordered reports and manifest unchanged. Verified actual finite normalized score-count correspondence and original arbitrary-k, binary and three-label finite count-theorem transport. main replay passed and reconciled. Next [11C.2b2 detailed plan](BATCH11C2B2_PLAN.md) after replay. D08 / E06–E09, 11D, Batch 12 and analytical extensions remain open.


## Batch 11C.2b2 acceptance — 2026-12-01

[D08 / E06–E09 accepted and merged](ABSTRACT_BATCH11C2B2.md) on the first attempt: 667 exact named empty-axiom reports, 100 tests, 191 build jobs, previous 626 ordered reports and manifest unchanged. Verified the textbook finite rational-grid Bernoulli mathematical limitations, actual independent word laws, historical theorem instantiations and zero-observation/equality boundaries. All planned D01–D08 groups passed native verification. Main replay passed and reconciled; all planned finite Batch 11C obligations are closed. Next [11D statement audit](BATCH11D_PLAN.md); general risk/coverage interpretation gaps, Batch 12 and analytical extensions remain open.

## 11C closure and 11D.1 audit

Final [11C.2b2 replay](ABSTRACT_BATCH11C2B2.md) passed and reconciled. All planned finite 11C obligations are closed. [11D.1 fixed-example audit](BATCH11D_FIXED_EXAMPLE_AUDIT.md) records twelve reviewed groups and remaining interpretation gaps, without duplicating accepted normalized proofs. Next scoped fixed-example mathematical assurance; other 11D statement review and later work remain separate.


## Batch 11D.1 acceptance — 2026-12-01

[M05.01 and M08.01 accepted and merged](ABSTRACT_BATCH11D1.md) on the first native compilation attempt: 685 exact named empty-axiom reports, 102 tests, 192 build jobs, previous 667 ordered reports and manifest unchanged. Verified actual normalized fixed laws, equal-mean TV-one example, overlapping fair-die event example and original data correspondence. Two new groups pass native verification; main replay passed and reconciled. Eight other reviewed direct interpretation gaps remain. Next [11D.2 fixed parity examples plan](BATCH11D2_PLAN.md). No general inference, signed covariance or analytical result asserted.


## Batch 11D.2 acceptance — 2026-12-01

[M03.02 and M14.02 accepted and merged](ABSTRACT_BATCH11D2.md) on the first native compilation attempt: 707 exact named empty-axiom reports, 104 tests, 193 build jobs, previous 685 ordered reports and manifest unchanged. Verified actual normalized fixed parity counterexamples and original data correspondence. Two new groups pass native verification; main replay passed and reconciled. Six other reviewed direct interpretation gaps remain. Next [11D.3 finite mathematical review](BATCH11D3_PLAN.md). No general inference, signed covariance or analytical result asserted.


## Batch 11D.3 acceptance — 2026-12-01

[Finite metric interpretation and single fixed conditioning witness accepted and merged](ABSTRACT_BATCH11D3.md) on the first native compilation attempt: 728 exact named empty-axiom reports, 106 tests, 194 build jobs, previous 707 ordered reports and manifest unchanged. Verified M05.02 within the finite rational scope and the M05.03 denominator-four witness only; no full parameterized normalized interpretation asserted. Seven of twelve reviewed groups have accepted normalized finite cores or interpretations (all seven replayed); one further group has partial normalized witness evidence and four retain direct interpretation gaps. Real-metric, signed covariance, other statement reviews and independent mathematical review remain separate. [Main replay](https://github.com/HMarcusWH/FFBBP/actions/runs/46699151844) passed and is reconciled.


## Next fixed-example review — 2026-12-01

The 11D.3 main replay passed and is reconciled. [11D.4 fixed bivariate examples plan](BATCH11D4_PLAN.md) stages the four remaining direct fixed-example interpretation gaps, M04.02 and M16.01–03, into a narrow fixed-law/nonnegative-moment review followed by a separate signed fixed-example arithmetic review. Seven of twelve groups have accepted and replayed normalized finite cores or interpretations; M05.03 is partial, and four remain open. No new executable source or general covariance/inference theorem introduced by this planning commit. All other statement reviews and analytic gaps remain open.
