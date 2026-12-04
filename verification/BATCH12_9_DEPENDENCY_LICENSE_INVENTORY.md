# Batch 12.9 — pinned dependency license inventory

Date: 2026-12-03. Reviewed parent: `fbf7420cb6c9ef1b67c189b3829976b2a4f0982f`. Scope: documentary license identification and outstanding redistribution questions for the existing standalone abstract-mathematics repository only. No project-wide license grant, legal clearance, new release, new software or mathematical functionality is introduced.

## 1. Pinned root-license evidence

The existing Lake manifest (Git blob `d0d5afd6f802f8159255011089485e0806a64fc1`) lists nine Git packages. The root LICENSE file of each package was retrieved at its exact manifest revision and its license text inspected. All nine recursive dependency tree listings returned as nontruncated. The table records the provider-reported license blob IDs; it is not an independent local hash or a full per-file rights audit.

| Lake package | Pinned revision and license text | Declared root license | Provider-reported license blob |
| --- | --- | --- | --- |
| mathlib | [56a005855ea17e0b0958f73ec801ae140b0a1679](https://github.com/leanprover-community/mathlib4/blob/56a005855ea17e0b0958f73ec801ae140b0a1679/LICENSE) | Apache-2.0 | `8dada3edaf50dbc082c9a125058f25def75e625a` |
| plausible | [dfa4f38190d07c37e315953e08b90fe2d95b3c24](https://github.com/leanprover-community/plausible/blob/dfa4f38190d07c37e315953e08b90fe2d95b3c24/LICENSE) | Apache-2.0 | `261eeb9e9f8b2b4b0d119366dda99c6fd7d35c64` |
| LeanSearchClient | [d6b4c7be5be75ec4917c873ac50c756dc1436372](https://github.com/leanprover-community/LeanSearchClient/blob/d6b4c7be5be75ec4917c873ac50c756dc1436372/LICENSE) | Apache-2.0 | `261eeb9e9f8b2b4b0d119366dda99c6fd7d35c64` |
| importGraph | [a41f0e9a4dea23188ea9cc1c41ac9f8bbafe0b93](https://github.com/leanprover-community/import-graph/blob/a41f0e9a4dea23188ea9cc1c41ac9f8bbafe0b93/LICENSE) | Apache-2.0 | `261eeb9e9f8b2b4b0d119366dda99c6fd7d35c64` |
| proofwidgets | [df72b022e558978a1c50264cfc4d7fec86fa8e04](https://github.com/leanprover-community/ProofWidgets4/blob/df72b022e558978a1c50264cfc4d7fec86fa8e04/LICENSE) | Apache-2.0 | `261eeb9e9f8b2b4b0d119366dda99c6fd7d35c64` |
| aesop | [4a174c490d8707121c4a9290800489f105d85e07](https://github.com/leanprover-community/aesop/blob/4a174c490d8707121c4a9290800489f105d85e07/LICENSE) | Apache-2.0 | `261eeb9e9f8b2b4b0d119366dda99c6fd7d35c64` |
| Qq | [dce0ad79c486cb1fb504af04f953c3466b0c6db8](https://github.com/leanprover-community/quote4/blob/dce0ad79c486cb1fb504af04f953c3466b0c6db8/LICENSE) | Apache-2.0 | `261eeb9e9f8b2b4b0d119366dda99c6fd7d35c64` |
| batteries | [66e469188fe07963e5cf666c7d4433f45b8131c5](https://github.com/leanprover-community/batteries/blob/66e469188fe07963e5cf666c7d4433f45b8131c5/LICENSE) | Apache-2.0 | `261eeb9e9f8b2b4b0d119366dda99c6fd7d35c64` |
| Cli | [c24fe6078c630e89b489bffe59b3e20ac30d12c8](https://github.com/leanprover/lean4-cli/blob/c24fe6078c630e89b489bffe59b3e20ac30d12c8/LICENSE) | MIT | `98b19b60b19889fb74443ff5fe2cf36babf017f9` |

Result: 9/9 root license files identified, eight Apache-2.0 and one MIT. These are permissive root licenses, not proof that every asset in every dependency is covered by its root license.

Apache-2.0 section 4 describes redistribution conditions, including supplying a copy of the license, identifying modified files, retaining relevant notices, and retaining applicable NOTICE attributions when a NOTICE file exists. MIT requires retention of the copyright and permission notice in copies or substantial portions. No root NOTICE file appeared in the inspected dependency tree path listings. This is a source-based summary, not a legal opinion, and does not establish a license for FFBBP itself.

## 2. Nested assets and package ecosystems

The recursive dependency path review identifies the following distinct questions.

- **ImportGraph:** [html-template/LICENSE_source](https://github.com/leanprover-community/import-graph/blob/a41f0e9a4dea23188ea9cc1c41ac9f8bbafe0b93/html-template/LICENSE_source), blob `9c0b6d7205b531c3afbaef35b18acd460bc8d2a5`, is an MIT license text with a 2021 copyright notice for Eric Wieser. Preserve this separately where applicable; do not assume the Apache-2.0 root file covers all template assets.
- **ProofWidgets:** [widget/package.json](https://github.com/leanprover-community/ProofWidgets4/blob/df72b022e558978a1c50264cfc4d7fec86fa8e04/widget/package.json), blob `1d23bde82bbaf997d884842fc36bc7e6c3cd345f`, declares Apache-2.0 for the widget package. Its [widget/package-lock.json](https://github.com/leanprover-community/ProofWidgets4/blob/df72b022e558978a1c50264cfc4d7fec86fa8e04/widget/package-lock.json), blob `06d5baf2fae78fed1fdae485f4c2c054a0bccfb2`, is lockfile version 3 and contains 387 non-root package entries. The counts below come directly from the lockfile license fields, not independent retrieval of each package's license.

| Declared lockfile license | Package entries |
| --- | ---: |
| MIT | 296 |
| ISC | 42 |
| BSD-3-Clause | 20 |
| Apache-2.0 | 14 |
| BlueOak-1.0.0 | 8 |
| CC-BY-4.0 | 1 |
| CC0-1.0 | 1 |
| Unlicense | 1 |
| BSD-2-Clause | 1 |
| 0BSD | 1 |
| MIT AND ISC | 1 |
| No license field | 1 |
| Total | 387 |

The entry for webgl-constants 1.1.1 lacks a declared license field. This is missing metadata, not a conclusion that the package is unlicensed. The codicons entry declares CC-BY-4.0. The remaining distinct license expressions and any necessary attribution must be assessed against the actual files and distribution scope before bundling. These 387 entries include build/development dependencies and potentially repeated packages; they are not a count of redistributed packages or unique legal works. No JavaScript package installation, bundle inspection, individual nested package license verification or redistribution clearance was undertaken.

## 3. Current repository boundary

The complete reviewed FFBBP tree contains 146 regular files. No tracked path under .lake, node_modules, vendor, third_party or dist was found by the directory-name check, and .gitignore excludes .lake and generated Lean build outputs. The reviewed tree contains no root or nested path named LICENSE, COPYING or NOTICE. These path-based observations do not constitute an exhaustive audit of copied code or assets. The existing [publication scope](../governance/PUBLICATION_SCOPE.md) still reserves project-wide licensing and rights decisions to the owner.

Root license identification for the nine pinned Lake packages is complete. A distribution-specific audit of nested assets, toolchain distribution, CI components and any files copied into a future package remains outstanding. Do not equate root license identification with release approval or a right to redistribute all dependencies.

## 4. Disposition

- Root dependency license identification: PASS (9/9).
- Nested license/metadata inventory: preliminary; the specific findings above remain open for distribution-specific verification.
- FFBBP project-wide license choice: outstanding owner decision.
- Rights clearance, independent native reproduction and independent mathematical review: outstanding.
- New release or license: not created.

The accepted 794 named empty-axiom reports, 111 historical regression methods, frozen RC1, pinned dependencies and strict proof policy remain unchanged. No source, configuration, executable artifact, mathematical proof or verification threshold was modified. This record supplies documentary evidence only, not a publication or implementation authorization.

## Batch 12.10 nested license evidence and distribution boundaries — 2026-12-04

[Targeted source-license follow-up](BATCH12_10_DISTRIBUTION_BOUNDARIES.md) identifies four build-tool root source licenses and clarifies the webgl-constants 1.1.1 MIT evidence and Codicons v0.0.40 CC-BY-4.0 source-tag evidence. Both exact npm tarball requests failed due to local DNS restrictions; package-byte verification and distribution-specific clearance remain open. No project license, package, release, executable change or new mathematical acceptance. Strict baseline retained.
