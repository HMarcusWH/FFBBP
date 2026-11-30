# Batch 11B.2b — legacy CountChannelRow normalized representation bridge

Date: 2026-11-30. Required follow-on to 11B.2a (B09–B11). B12 remains open until all correspondence obligations below pass. Abstract finite rational probability and small toy witnesses only. No existing theorem or premise changes.

| ID | Obligation |
| --- | --- |
| C01 | Construct indexed natural-label atoms from a list of weights (starting index arbitrary), distinct complete index support, exact raw mass, per-index atom accounting and absence beyond represented support. |
| C02 | Derive actual indexed input laws from CountChannelRow p and q weights under explicitly equal positive totals M; row law construction from actual weights under channelNormalized d rows and d>0, using a defined positive default outside the finite index support with no claim about absent inputs. |
| C03 | For the actual row-index kernel, prove the arbitrary Boolean output-event identity against the indexed projections of channelOutput. Derive event linearity for addRows in both coordinate projections, with right-zero-padding when lengths differ; prove scaleRow correspondence to scaleAtoms and recursive input-index shifting. |
| C04 | Derive output masses M*d from the actual constructed laws and identify the complete indexed output support by the maximum represented column length; prove the raw legacy projected output laws agree with the commonMassLaw outputs. |
| C05 | Prove half-L1 normalization on indexed pair counts at equal positive mass, including input and output: TV equals pairRowL1/(2*M) or pairRowL1/(2*M*d), respectively. Discharge support independence with the accepted finite variation lemmas. |
| C06 | Transport the existing m14_finiteTVContraction count inequality into the actual normalized RatioLE claim via cross-multiplication. Retain the old theorem and all original premises. If unequal positive input denominators are used, derive common-denominator input counts first, not an assumed equality. |
| C07 | Exact Fraction toy witnesses for ragged right padding, absent and zero columns, duplicate weights, equal common totals and cross-scaled inputs; separately verify raw count projections and normalized channel laws. |

Suggested separate modules IndexedCountLaws.lean and CountChannelBridge.lean if the representation proof needs isolation. No theorem count prescribed. Freeze exact declaration/assumption map against accepted B09–B11 source. Require all previously accepted named reports and tests, native compiler, empty-axiom audit, archive evidence, source identity, merge and main replay. Do not equate already accepted abstract channel contraction with this unproved representation correspondence. If a smaller substage is needed retain explicit B12 status.

## Detailed implementation map against accepted B09–B11 — 2026-11-30

Baseline: [11B.2a accepted](ABSTRACT_BATCH11B2A.md), merged at ae8629ce1ca8ffbc1fd9037dffe58f58d7f54477. Main replay passed and is reconciled; the next executable source may proceed. Preserve all 466 named empty-axiom reports and 71 tests, all existing theorem statements and modules, lockfile, toolchain and RC1. The source of truth for the old representation is FiniteProbability.lean (blob 64abcc74f2d279b0d0017595b8042046a0a22cf9); the new finite mixture construction is FiniteChannels.lean (33c04b2179e69a7afe584d5df81e26d4d9cabf6b). The generic canonical contraction in ChannelVariation.lean (36909e002d2222496c2e921c46c3d83a892aaf49) is already accepted. B12 is a correspondence theorem, not another proof of that generic result.

### 1. IndexedCountLaws.lean — C01 and C05 support

Define indexedAtoms (start : Nat) (ws : List Nat), indexKeys start ws, and indexed weight lookup with zero beyond the represented range. Use structural recursion on the list and constructive natural comparisons. Define pair projections by List.map Prod.fst and Prod.snd with a single shared index convention. Prove actual occurrence/coverage, distinctness of the indexed keys, per-index atomCount, and totalMass = countSum. Prove all counts at labels outside the index interval are zero. Include zero-weight rows in coverage, so their absence as positive mass never implies their omission from the raw representation.

For paired rows zs, both projections use the same explicit complete distinct support from the actual row list. Establish that l1Count on the unscaled per-label atom counts equals pairRowL1 zs. For equal positive totals M, commonDen = M*M and commonCount multiplies each actual count by M. Reuse BernoulliVariation.gapScaleRight, FiniteSupport.sumOnMulRight, FiniteVariation.variationOnHalfL1 and VariationProperties.variationOnIndependent to derive the exact normalized TV equality RatioEq(TV, pairRowL1 zs/(2*M)). Do not assume the half-L1 interpretation or use a denominator 2*M*M without its numerator scale. For unequal positive input totals, an optional bridge must construct cross-scaled common-total counts and prove LawAgree; do not make that optional generalization a hidden premise of the equal-total theorem.

### 2. CountChannelBridge.lean — C02–C04

Construct actual input pair rows (r.p,r.q) from CountChannelRow and derive pairRowL1 = inputL1 by recursion. Build the two normalized indexed input laws only under explicit common positive total M. Row lookup uses the actual finite indexed row list: define rowLaw from the weights and positive common row total d, construct a total kernel recursively by index, and use a positive point-row default for indices outside the represented rows. Prove that every actual input occurrence selects its actual row, and hence kernelMass = d on actual input support. The default must not enter any represented input calculation.

Prove raw event identities for arbitrary Boolean E: indexed projection of scaleRow corresponds to scaleAtoms of the actual row law by the input weight, for both p and q. Prove eventCount of either indexed projection of addRows equals the sum of the two event counts at the same starting column. Handle nil/cons asymmetry explicitly: no left-padding and no dropping a longer suffix. Prove addRows length = max of the two lengths, scaleRow length = row weight length, and channelOutput length = maximum represented row length. Use structural recursion with the input row offset incremented and output column start held fixed. This establishes arbitrary-event equality between channelAtoms of the row-index kernel on each actual input and the corresponding indexed projection of channelOutput. A separate atom-count corollary can be obtained by indicator events. A separate mass corollary follows from the whole event or direct mass accounting. Derive both output totals M*d and positivity; form actual output laws, then LawAgree with commonMassLaw using ratioByComponents. Use commonMassAgreement with scaledRowAgreement or the accepted channelOnCanonical interface to connect common-mass composition with canonical channelLaw. No raw-list identity is required, only normalized law agreement.

### 3. C06 normalized transfer of the old theorem

Use the accepted old theorem m14_finiteTVContraction d rows hd hn, with its unchanged common positive row total and ragged right-padding premises. From actual paired input and output laws, use the C05 bridge twice:
- input TV = inputL1(rows)/(2*M);
- output TV = pairRowL1(channelOutput rows)/(2*(M*d)).

Use explicit positive-denominator cross multiplication, constructive multiplication monotonicity and equality transport to prove RatioLE(output TV,input TV) from pairRowL1(channelOutput rows) <= d*inputL1(rows). Then use VariationProperties.variationCongr to transfer to the actual normalized canonical channel outputs. This final theorem must depend on the old count inequality and the proved representation equalities, rather than merely restating channelVariationBound. Retain the general new channel theorem separately as a cross-check. Do not silently drop C04 support length or C05 normalization obligations even if the generic theorem gives the desired bound.

### 4. Proposed declaration groups and exact fixtures

| Group | Proposed source endpoints (names provisional until frozen against code) | Exit |
| --- | --- | --- |
| I1 | indexedAtomsMass, indexKeysDistinct, indexedAtomsCover, indexedAtomCount, indexedOutsideZero | C01 proved on actual indexed atoms |
| I2 | indexedPairL1, commonCountIndexedScale, indexedPairVariation | C05 normalized equal-total half-L1 |
| R1 | inputPairL1, rowLawMass, indexedKernelOccurrence, indexedKernelMass | C02 actual input and row correspondence |
| R2 | scaleRowEventLeft/Right, addRowsEventLeft/Right, addRowsLength, channelOutputLength | C03–C04 ragged arithmetic and full index support |
| R3 | channelOutputEventLeft/Right, channelOutputMassLeft/Right, legacyOutputAgreementLeft/Right | C03–C04 actual output identities and law agreement |
| R4 | legacyInputVariation, legacyOutputVariation, legacyCountContraction, legacyCanonicalContraction | C05–C06 exact old-to-new transfer |

C07: independent exact Fraction regression fixtures should compare (a) list-indexed paired counts, (b) direct rational mixture dictionary, and (c) legacy scaleRow/addRows output with explicit ragged right-padding. Cover unequal lengths in both orders, three or more rows, zero-weight columns and input atoms, different positions carrying equal weights, point rows, constant rows, positive totals with zero mass on some input labels, and valid equal-total common-row normalization. Invalid zero input totals or zero row denominators must not produce a Law; unequal totals require a separate proved common-scale bridge or explicitly fail the equal-total contract. Include independent checks of the exact half-L1 numerator/denominator and the length/max invariant.

Keep all definitions and all public proof endpoints auditable, record exact named declaration count after source drafting, and require zero nonempty named axiom lists. Reuse the audited FiniteArithmetic helpers and explicit equality chains; do not relax the gate for cancellation, recursion or dependent lookup. The next PR should target all C01–C07 if feasible; if the indexed representation needs an independently gated substage, retain the original B12 obligation ledger and report any deferred pieces exactly. Only after B12 acceptance and replay can the planned Batch 11B finite bridge be marked closed. 11C and 11D remain separate, as do the analytical and review tracks.

## Candidate implementation submission

C01–C07 source candidates are submitted together in [11B.2b](ABSTRACT_BATCH11B2B.md). IndexedCountLaws.lean contains 20 named candidates and CountChannelBridge.lean contains 35. The legacy input contract explicitly requires equal positive totals M; row totals d are derived from the existing normalized-row premise. Unequal input-denominator normalization remains an optional separate Lean extension; the numerical cross-scale fixture does not establish that theorem. The exact old count theorem is used in the new candidate contraction proof. All 466 prior reports and 71 prior tests are preserved. Native compilation, strict audit and regression, archive verification, merge and main replay are required before B12 closure.


## Batch 11B.2b R1 acceptance

[B12 accepted and merged](ABSTRACT_BATCH11B2B.md): 521 exact named empty-axiom reports, 77 tests, 185 build jobs. The earlier 466 ordered reports and manifest are unchanged; initial failed compiler log and successful report retained. C01–C07 verified in equal-positive-input-total finite rational scope; optional unequal-input-denominator legacy generalization not asserted. B01–B12 accepted within planned finite scope, with final main replay passed and reconciled. Next [11C detailed staged plan](BATCH11C_PLAN.md) after replay. 11D, Batch 12 and analytical extensions remain open.
