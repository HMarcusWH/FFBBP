# Batch 12.36 — completed hosted native environment audit

Date: 2026-12-08. Accepted mathematical source [`47d7075eb5704debb8f5a458abae20e431763ee4`](https://github.com/HMarcusWH/FFBBP/commit/47d7075eb5704debb8f5a458abae20e431763ee4), tree `5c0028f97585351d8604110c0b97fda9c2197f6d`. Documentation parent `b30a8d19305ba54fba318eef3c717516f79b10b3`. Separate review candidate [`dc87542765570d12b06f14fc14021c05eab4ce1c`](https://github.com/HMarcusWH/FFBBP/commit/dc87542765570d12b06f14fc14021c05eab4ce1c), branch review/batch12-36-environment-audit. The [candidate record](https://github.com/HMarcusWH/FFBBP/blob/dc87542765570d12b06f14fc14021c05eab4ce1c/verification/BATCH12_36_ENVIRONMENT_AUDIT_CANDIDATE.md), [native diagnostic](https://github.com/HMarcusWH/FFBBP/blob/dc87542765570d12b06f14fc14021c05eab4ce1c/verification/diagnostics/BATCH12_36_ENVIRONMENT_AUDIT.lean), [reconciler](https://github.com/HMarcusWH/FFBBP/blob/dc87542765570d12b06f14fc14021c05eab4ce1c/verification/diagnostics/BATCH12_36_CHECK_ENVIRONMENT.py), and [workflow](https://github.com/HMarcusWH/FFBBP/blob/dc87542765570d12b06f14fc14021c05eab4ce1c/.github/workflows/environment-audit-review.yml) are pinned on that branch. The diagnostic workflow is not merged into main and does not replace the strict gate.

## 1. Observed native execution

[Hosted push run 48090255653](https://github.com/HMarcusWH/FFBBP/actions/runs/48090255653), job 147561640203, completed successfully, including source identity, installation, cached dependency build, dependency revision checks, existing strict gate, enumeration, reconciliation and artifact retention. Actual toolchain: Lean 4.35.0, x86_64-unknown-linux-gnu, compiler commit eb6cafb7290e8bd5f2937522d8d804f58f02bafc; Lake 5.0.0-src+eb6cafb. The library completed 208 build jobs with 65 inherited mathematical warning entries. All nine dependency checkout revisions equal the pinned manifest values. The named strict report is exactly byte-identical to the accepted Batch 12.27 report. No new Python regression execution was requested by this separate review job; the accepted 126-method hosted baseline and full local 12.33 reproduction remain prior evidence.

The diagnostic enumerates constants visible in the imported kernel environment by project module ownership, using the pinned Lean collectAxioms API. The native output has 49 distinct module records, 2,365 distinct constant records and one matching completion record. The Python reconciler reports PASS_RECONCILIATION, no problems, no unmatched or ambiguous explicit source declarations, and no bad named endpoints. All 1,627 explicit declarations from the 12.35 source scan are matched to native constants; 738 additional constants are not matched to those explicit source commands. This is native evidence for the imported environment and that source correspondence, not an exhaustive audit of the entire Lean/Mathlib dependency universe.

## 2. Native inventory and dependency findings

| Constant kind | Total | Empty dependencies | Conventional-only dependencies |
| --- | ---: | ---: | ---: |
| Theorem | 1391 | 1376 | 15 |
| Definition | 898 | 898 | 0 |
| Inductive | 20 | 20 | 0 |
| Constructor | 36 | 36 | 0 |
| Recursor | 20 | 20 | 0 |
| Total | 2365 | 2350 | 15 |

All 1,075 strict public named theorem endpoints, all 151 explicitly declared private helper theorem occurrences, and all 401 other explicit source declaration occurrences match native records. The 160 enumerated private constants (157 theorem constants and three definition constants) all have empty reported dependencies. There are zero enumerated unsafe constants and zero reported additional-trust dependencies beyond the conventional classification. The native inventory contains no axiomInfo constants.

Among the 738 constants additional to the explicit source mapping, 723 report empty dependencies and 15 report a conventional foundational dependency. The 15 are public generated theorem records outside the strict named gate: thirteen constructor injectivity equality lemmas (suffix mk.injEq) reporting propext alone, and two congruence lemmas lookupRows.congr_simp and selectRows.congr_simp reporting Quot.sound alone. No record reports Classical.choice or a nonstandard axiom. Full names, owner modules, visibility, constant kind and dependencies are retained in the native log and summary. The strict policy remains unchanged; none of these conventional-only records is promoted to the empty-axiom category. The statement "all 2,365 constants are axiom-free" would be false.

## 3. Verified evidence custody

The original [artifact 16181451218](https://github.com/HMarcusWH/FFBBP/actions/runs/48090255653/artifacts/16181451218) was downloaded and opened in the working container. Actual size 50,558 bytes; independently recomputed SHA-256 `709f13c606010ea5167b097be2bfc3a1de207458a06defc580f39096179802e9` matches the provider digest; ZIP CRC passed. Every member was read and hashed.

| Archived member | Bytes | SHA-256 | Git blob |
| --- | ---: | --- | --- |
| review-lean-smoke.log | 81932 | 02edcef23584825184e795cdb25171ac01999415612f10bdf55d1a34885b8dc9 | 99cf16fb5421dbd67970988e8804d811b96617b4 |
| review-dependencies.json | 1373 | 27c9e167129baf5a9875ffcfca84cfc62b7eb97e362efbf5d590669527195632 | 1c93f9d09390f90a8c98e9f47e801a25e634043f |
| review-lean-build.log | 125386 | c1fbcc2fca5a140e898093441bb6dc1e74f7737186fdcd60153505d1d3b1724c | 72645e155a7b925ad4fbaf7551c28feb9efe2152 |
| lake-manifest.json | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a | d0d5afd6f802f8159255011089485e0806a64fc1 |
| environment-audit.log | 555159 | 68a8b0e9229e97f8c169ee338e64f262f5abeef6d1d3a4e4cff6261e65fc5c27 | b5af8ae27aec696e6d4b6eac240c6ce0362477e9 |
| environment-summary.json | 5207 | 7c7eb19992d3c5581395a41f92e5fb456223b8b271a499c14d97b12a69d3fae6 | 4e3bdd801c76c880b845911b0444853b18f9edfb |

The archived environment log was parsed locally: 2,415 lines, comprising 49 module lines, 2,365 constant rows and one completion line. The 15 nonempty rows exactly equal the summary's detailed records. The complete [native environment log](evidence/BATCH12_36_ENVIRONMENT_AUDIT.log), [reconciliation summary](evidence/BATCH12_36_ENVIRONMENT_SUMMARY.json) and [dependency revision record](evidence/BATCH12_36_DEPENDENCY_REVISIONS.json) are retained with Git blob identities matching the actual archived bytes; the strict report and dependency manifest already have the same committed Git blob identities. The environment log and summary were reconstructed from actual hosted output and cross-checked against the downloaded archive; the dependency record was reconstructed from the pinned manifest plus successful observed revision check and matched the actual archived record exactly.

## 4. Disposition and remaining assurance

The static-to-visible-native declaration correspondence has passed for the accepted public mathematical library. The original strict 1,075 theorem acceptance, 126 regression methods and 208 historical native build jobs remain controlling. The additional 1,290 enumerated constants are reported separately: 1,275 with empty dependencies and 15 with conventional-only dependencies. This is not a new proof batch. The separate branch introduced only a review workflow, diagnostic source, reconciliation script and candidate documentation; the existing mathematical inputs and original gate were unchanged.

The hosted diagnostic used the historical Mathlib cache route and the project-controlled CI service. It is not independently controlled cold native reproduction or third-party mathematical sign-off. It does not prove complete environment coverage beyond the imported visible constants, audit every imported library constant, or settle statement adequacy, historical source provenance, licensing or release authorization. No policy relaxation, generated-lemma repair, new application functionality, external review, or release approval follows. Preserve the review branch, raw reports, historical failure evidence, dependency lock, frozen RC1 and existing publication boundaries. Remaining substantive assurance gates require separately controlled reproduction and external statement review; another internal documentation cycle cannot substitute for them.

**Disposition: Batch 12.36 hosted native environment enumeration and explicit-source reconciliation PASS; 2,365 visible constants classified, 15 conventional-only generated theorem records outside the strict gate; accepted 1,075 named theorem inventory unchanged.**
