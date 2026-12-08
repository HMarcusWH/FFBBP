# Batch 12.35 — static public theorem audit coverage

Date: 2026-12-08. Reviewed documentation parent `c16267a6660130dd20be4daa4bf3974d03b80ddf`. Accepted native source [`47d7075eb5704debb8f5a458abae20e431763ee4`](https://github.com/HMarcusWH/FFBBP/commit/47d7075eb5704debb8f5a458abae20e431763ee4), exact tree `5c0028f97585351d8604110c0b97fda9c2197f6d`. Scope: source-level inventory and evidence correspondence of the existing public standalone mathematical library only; no new theorem, inference functionality, source build input, native execution, independent reviewer sign-off or release.

## 1. Observed inventory and method

A nontruncated recursive Git tree was retrieved at the pinned accepted merge. The tree contains 212 regular blob entries. The production Lean scope is the root FFBBP.lean and all 48 Lean files under FFBBP/ (49 files); the two separate verification/diagnostics Lean files are intentionally outside this count. In seven groups of seven files, each production file was retrieved at the exact accepted revision, and the connector-reported Git blob identity was checked against its tree entry. All 49 matched. This is a provider-object identity check, not an independently recomputed local hash of every full source file.

A namespace-aware lexical source scan masked nested block comments, line comments and double-quoted strings while preserving line positions; it tracked namespace/section/end commands and recognized line-leading theorem, lemma, def, abbrev, structure, inductive, class, axiom, opaque, instance and example commands with common declaration modifiers and single-line attributes. It distinguished private/local from public declarations. Each detected public theorem/lemma occurrence's qualified name was tested for exact membership in the root audit list. All seven groups returned no unmatched public theorem occurrences, no namespace-balance anomalies, no unmatched comment/string state and no detected other-command markers in the inspected lexical command patterns. The scanner also searched the masked source for unqualified lexical markers sorry, admit, sorryAx, native_decide, axiom, unsafe, partial and run_tac; it detected none. This is a limited lexical scan, not a Lean parser or an assertion that all possible forms of those constructs or dependencies are absent.

The [per-module inventory](evidence/BATCH12_35_PUBLIC_DECLARATION_INVENTORY.csv) retains the source path, provider Git blob, source byte size, counts and scan dispositions from all 49 actual source reads. The root audit list was rechecked: 1,075 unique qualified names, exact order matching the workflow and the permanent 1,075-line empty-axiom report. The sum of the public theorem/lemma occurrences is also 1,075 and every detected occurrence matched a named audit entry. The lexical inventory does not separately prove a global source-name bijection through elaboration; cross-module compiler-generated names and aliases are outside the method. The native run remains the authoritative evidence for the actual named constants.

| Source-level category | Count | Direct named gate correspondence |
| --- | ---: | --- |
| Public theorem/lemma occurrences | 1075 | 1075 matching names; zero unmatched detected |
| Private theorem/lemma occurrences | 151 | Not enumerated individually by the root gate |
| Other explicit public declarations | 401 | No separate matching names in root gate |
| Other private declarations | 0 | None detected |
| Total explicit declarations recognized | 1627 | 1075 public theorem occurrences match |

## 2. Assurance interpretation

The count correspondence is stronger than treating the current strict report as an arbitrary sample of public theorem names: all public theorem/lemma occurrences identified by this source scan have matching named entries. No direct public theorem omission was detected. The 151 private theorem occurrences and 401 other explicit declarations are not thereby shown to have forbidden axioms, nor individually certified to be free of them. A named theorem's transitive dependency report can cover helpers and definitions used in its proof or type. The current report does not enumerate every private helper, every definition, compiler-generated constant, recursor, equation theorem, imported declaration or library environment object independently. A separate diagnostic inspects selected primitives and definitions, including intentionally retained historical nonempty reports. Preserve those reports and the strict acceptance policy. Do not equate empty dependencies with intended mathematical statement completeness or the absence of explicit hypotheses.

The remaining library-wide assurance question requires native elaborated-environment enumeration and actual dependency inspection in an appropriately controlled review environment; this lexical count does not close it. No proof repair or additional implementation is proposed or performed here. The earlier G70/G71/G75/M15.02 residual statement and provenance dispositions remain unchanged.

## 3. Native reproduction and retained evidence

The actual local file FFBBP_Batch12_34_Independent_Native_Replay_Kit.zip was reopened in this session: 25,771 bytes, SHA-256 `7ce92b00c0da0ae9c5a76505a026ec8368d4aa2e43b6ded10c88555e1ec63e94`, matching the prior record; ZIP testzip reported no damaged member and 14 members were listed. The current local preflight again found Python 3.13.5 and git but no lean, lake or elan on PATH. A bounded search of common installation/cache locations found no toolchain executable, and getent returned no GitHub addresses. No new native replay is claimed. No separate cloud resource was provisioned or reviewer contacted. The prepared [12.34 replay handoff](BATCH12_34_INDEPENDENT_NATIVE_REPLAY_HANDOFF.md) remains available for an independently controlled run. The earlier full local Python run remains accepted as a local execution, not independent external attestation.

The last accepted main native replay remains [48060533302](https://github.com/HMarcusWH/FFBBP/actions/runs/48060533302), 1,075 named reports, 126 regression methods and 208 historical native build jobs. Current source comparison from that merge to the reviewed parent lists 22 changed paths, all documentation or retained evidence. No executable source or build input changes are admitted by this assessment.

## 4. Disposition

Static public theorem coverage assessment complete within its explicit lexical limits; all 49 production files inspected and all 1,075 detected public theorem occurrences match the strict named inventory. The private-helper, other-declaration and generated-environment coverage question remains open for native inspection. Independent native reproduction is blocked locally; external mathematical review, historical provenance, project-wide licensing and release authorization remain outstanding. Preserve accepted and failed evidence, frozen RC1, the strict named policy and existing publication boundaries. No new native proof acceptance, theorem inventory increase or release follows.

**Disposition: static source-to-named-report coverage review PASS within scope; full elaborated-environment dependency assurance and independent native replay remain outstanding.**
