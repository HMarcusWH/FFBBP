# Batch 12.10 — nested license evidence and distribution boundaries

Date: 2026-12-04. Reviewed parent: `1784f568de3c5c2ce9d1dc1b2395350a81a8738a`. Follows [Batch 12.9](BATCH12_9_DEPENDENCY_LICENSE_INVENTORY.md). Scope: source-level licensing and distribution-assurance documentation for the existing abstract mathematics repository. No project-wide license grant, rights clearance, new release, executable change or mathematical acceptance.

## 1. Follow-up on the two flagged npm entries

The pinned ProofWidgets [widget/package-lock.json](https://github.com/leanprover-community/ProofWidgets4/blob/df72b022e558978a1c50264cfc4d7fec86fa8e04/widget/package-lock.json), blob `06d5baf2fae78fed1fdae485f4c2c054a0bccfb2`, was retrieved again. It contains 387 non-root package entries. The only missing license field is for webgl-constants 1.1.1; the @vscode/codicons 0.0.40 entry declares CC-BY-4.0. The lockfile itself has not changed.

### webgl-constants 1.1.1

The [upstream MIT license](https://github.com/TimvanScherpenzeel/webgl-constants/blob/master/LICENSE) was inspected (blob `4a9fbfc94cf78ab72241925c7f76b561ee5dc262`, 2019 copyright notice for Tim van Scherpenzeel). The upstream [package.json](https://github.com/TimvanScherpenzeel/webgl-constants/blob/master/package.json), blob `33b762fee45f6ef990376a66c0f5e546575c03e0`, identifies version 1.1.1 but lacks a license field. The [npm package page](https://www.npmjs.com/package/webgl-constants) likewise identifies version 1.1.1, with MIT stated in the author's README despite the sidebar's missing license metadata. The upstream README also identifies Mozilla Developer Network documentation as the source of the constants. The attempted v1.1.1 Git ref returned 404; the upstream license was inspected at master, not at a verified version tag or in the exact published tarball.

Disposition: **MIT supported by upstream source and published README; exact package-byte and any applicable third-party attribution review remain pending.** Do not rewrite the upstream lockfile or label this package as having verified distribution-level clearance.

### @vscode/codicons 0.0.40

The upstream [v0.0.40 LICENSE](https://github.com/microsoft/vscode-codicons/blob/v0.0.40/LICENSE), blob `085c3ca0c4920beedbf179f7987e705aec84115b`, and [v0.0.40 package.json](https://github.com/microsoft/vscode-codicons/blob/v0.0.40/package.json), blob `4582328fc33d993efbe7d9c26bb5d9354defbf83`, were inspected. Both the version and CC-BY-4.0 license declaration match the pinned lockfile entry. If the licensed icon assets are distributed, the applicable attribution, license reference and modification disclosures must accompany the material, with any separate notices checked against the actual distribution. This source-tag comparison does not verify the contents or provenance of the published npm tarball.

### Byte-level check — blocked

Read-only local requests for both exact registry tarballs failed with temporary DNS resolution errors. Registry metadata and versioned CDN license URLs were also inaccessible through the web retrieval interface. No tarball bytes were obtained, no SHA-512 comparison completed, and no package was installed or executed. Retain the lockfile identities:

| Package | Locked version | Expected SHA-512 (base64, from lockfile) |
| --- | --- | --- |
| webgl-constants | 1.1.1 | LkBXKjU5r9vAW7Gcu3T5u+5cvSvh5WwINdr0C+9jpzVB41cjQAP5ePArDtk/WHYdVj0GefCgM73BA7FlIiNtdg== |
| @vscode/codicons | 0.0.40 | R8sEDXthD86JHsk3xERrMcTN6sMovbk1AXYB5/tGoEYCE8DWwya6al5VLrAmQYXC1bQhUHIfHALj8ijQUs11cQ== |

The earlier ImportGraph template MIT license finding remains in force. The remaining 385 non-root npm entries were not individually re-audited in this stage.

## 2. Build-tool source licenses

The pinned workflow (blob `d8aa9ad7951d4a07d01817b4baffca885b5e73a1`) and toolchain designation were inspected. The following source license files were retrieved at the referenced release tag or commit:

| Component | Source license and reference | Reported license blob |
| --- | --- | --- |
| Lean 4.35.0 | [Apache-2.0, v4.35.0](https://github.com/leanprover/lean4/blob/v4.35.0/LICENSE) | `813da297567374691eaae7a88739dbbefd2afdfd` |
| Elan installer source | [Apache-2.0, 3cc76985](https://github.com/leanprover/elan/blob/3cc76985a1becb3c03cd65c1c5007e6f186ae474/LICENSE) | `261eeb9e9f8b2b4b0d119366dda99c6fd7d35c64` |
| Actions Checkout | [MIT, 11d5960a](https://github.com/actions/checkout/blob/11d5960a326750d5838078e36cf38b85af677262/LICENSE) | `a67dca8b4f65d6bd351f6b1e333ce2cd84d843a5` |
| Actions Upload Artifact | [MIT, ea165f8d](https://github.com/actions/upload-artifact/blob/ea165f8d65b6e75b540449e92b4886f43607fa02/LICENSE) | `a67dca8b4f65d6bd351f6b1e333ce2cd84d843a5` |

These are root source license identifications, not a license inventory of installed toolchain binaries, all bundled dependencies of the actions, downloaded caches, or the hosted Python/runtime environment. The Elan installer script source is pinned; the observation does not establish an independently pinned installed Elan binary. No binary distribution or toolchain installation was performed.

## 3. Distribution boundary

The complete Git-tree listing of the reviewed parent was nontruncated and contains 147 regular files: 37 Lean files, one Python file, 72 Markdown files, 32 text files and five other configuration/metadata files (one each of yml, gitignore, json, toml and an extensionless file). No tracked paths under .lake, node_modules, vendor, third_party or dist were found. This is path and file-type evidence, not proof that no third-party source or notice appears inside tracked files.

| Prospective distribution | Remaining requirement |
| --- | --- |
| Existing source-only abstract mathematics repository | Owner license decision and rights review of material actually included. Dependency declarations alone are not evidence that dependency copies are distributed. |
| Source package with vendored dependencies | Identify the actual included files and retain applicable source licenses, copyright and attribution notices, including separately licensed assets. |
| Compiled distribution, cache or widget bundle | Inventory actual binary/asset contents, provenance, applicable license texts and notices; verify exact package identities and unresolved nested metadata before any redistribution. |

No new package, vendored dependency, NOTICE file, license grant or release is created. This review is not legal advice or an exhaustive rights audit.

## 4. Disposition

- Root Lake dependency license identification: 9/9 retained.
- Four additional build-tool root source licenses: identified.
- Two previously flagged npm entries: source-level license evidence clarified; exact tarball integrity and distribution-specific rights unresolved.
- Owner licensing decision and actual distribution-specific rights clearance: outstanding.
- Independent native reproduction, independent mathematical review, library-wide dependency assurance, structural and analytical obligations: unchanged.

The accepted 794 named empty-axiom reports, 111 historical regression methods, pinned dependencies, existing strict gate and frozen RC1 remain unchanged. No new proof or native run is claimed. This stage closes the targeted source-license follow-up only, not release qualification.

**Disposition: source-level license follow-up complete; exact-package and distribution-specific clearance remains open.**
