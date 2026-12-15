# Third-party dependency review

DEV62-rc.1 records the libraries used to evaluate the DEV61 research runtime. The candidate contains a project wheel and source distribution. It excludes third-party wheels, model weights and external study data. Project licensing and redistribution approval remain open.

## What was checked

The reference verification profile uses CPython 3.12.16 on Linux x86-64. Its 42 packages comprise 28 runtime dependencies, four build tools and ten additional verification packages. The separate optional CPU and native research worker profiles use 40 and 43 packages respectively. Their environments and permissions must be evaluated separately.

The public registry comparison used version-specific PyPI metadata and fresh downloads. All 28 cold-install wheel digests matched. For the other 14 packages the comparison used the universal wheel for each exact version. All 114 candidate notice files matched their recorded SHA-256 digests in the selected wheels. A byte match alone establishes neither authorship nor permission to redistribute. These counts include authorship and vendored files, so they cannot be read as counts of distinct licenses.

The binary inventory in `release/evidence/BINARY_DEPENDENCY_SCAN_RECEIPTS/installed-files.json` selects 184 installed files across 11 packages by filename suffix. All 184 matched the corresponding wheel members. This check covers the listed filenames on one platform. Security review and review of bundled library obligations remain open.

The table reports each package's **declared license expression** from installed metadata. An empty expression is shown as “Unspecified”. Eleven packages lacked an expression. HTTPX, NumPy and SciPy had no declared license filenames in this inventory, although the wheel review found candidate files for each. Review the actual text for every artifact, including bundled components, dual-license choices and platform-specific obligations, before distribution. This inventory cannot replace required notices or license texts.

In the checkout, inspect `release/evidence/notices.json` for the individual paths and digests, `release/evidence/upstream.json` for the index comparisons and `release/RELEASE_SBOM.json` for the CycloneDX graph. In the review archive, the same records appear at the root and under `evidence/`.

## Verification profile

| Package | Version | Role | Declared expression | Notice files |
|---|---|---|---|---:|
| annotated-doc | 0.0.5 | runtime | MIT | 1 |
| annotated-types | 0.8.0 | runtime | MIT | 1 |
| anyio | 4.14.2 | runtime | MIT | 1 |
| attrs | 26.1.0 | runtime | MIT | 1 |
| certifi | 2026.10.19 | verification | Unspecified | 1 |
| cffi | 2.1.1 | runtime | MIT-0 | 1 |
| click | 8.4.2 | runtime | BSD-3-Clause | 1 |
| cryptography | 50.0.0 | runtime | Apache-2.0 OR BSD-3-Clause | 3 |
| fastapi | 0.141.1 | runtime | MIT | 1 |
| h11 | 0.16.0 | runtime | Unspecified | 1 |
| httpcore | 1.0.9 | verification | BSD-3-Clause | 1 |
| httpcore2 | 2.18.1 | verification | BSD-3-Clause | 1 |
| httpx | 0.28.1 | verification | Unspecified | 1 |
| httpx2 | 2.18.1 | verification | BSD-3-Clause | 1 |
| idna | 3.18 | runtime | BSD-3-Clause | 1 |
| iniconfig | 2.1.0 | verification | MIT | 1 |
| jsonschema | 4.26.0 | runtime | MIT | 1 |
| jsonschema-specifications | 2025.9.1 | runtime | MIT | 1 |
| mpmath | 1.3.0 | runtime | Unspecified | 1 |
| numpy | 2.3.5 | runtime | Unspecified | 4 |
| packaging | 26.4 | build | Apache-2.0 OR BSD-2-Clause | 3 |
| pillow | 13.0.0 | runtime | MIT-CMU | 1 |
| pip | 26.2.2 | build | MIT | 42 |
| pluggy | 1.6.0 | verification | Unspecified | 1 |
| psutil | 7.2.2 | runtime | Unspecified | 1 |
| pycparser | 3.0 | runtime | BSD-3-Clause | 1 |
| pydantic | 2.13.4 | runtime | MIT | 1 |
| pydantic-core | 2.46.4 | runtime | MIT | 1 |
| pygments | 2.21.0 | verification | BSD-2-Clause | 2 |
| pytest | 8.4.2 | verification | Unspecified | 2 |
| pyyaml | 6.0.3 | runtime | Unspecified | 1 |
| referencing | 0.37.0 | runtime | MIT | 1 |
| rpds-py | 2026.6.3 | runtime | MIT | 1 |
| scipy | 1.17.0 | runtime | Unspecified | 5 |
| setuptools | 84.2.1 | build | MIT | 17 |
| starlette | 1.6.0 | runtime | BSD-3-Clause | 1 |
| sympy | 1.14.0 | runtime | Unspecified | 3 |
| truststore | 0.10.5 | verification | MIT | 1 |
| typing-extensions | 4.16.0 | runtime | PSF-2.0 | 1 |
| typing-inspection | 0.4.3 | runtime | MIT | 1 |
| uvicorn | 0.52.1 | runtime | BSD-3-Clause | 1 |
| wheel | 0.48.0 | build | MIT | 1 |

## Other material

- **Research fixtures.** The project distributions include frozen data and a nested 47-member B16 archive. The archive comparison checks their bytes. The rights review must also address included material in the fixtures.
- **Worker software.** Tracker, graph, detector and evaluation locks identify research inputs. Access and redistribution of upstream source, binaries, model checkpoints and data involve distinct decisions. The worker manifest includes references and digests only.
- **Mathematics.** Lean, Lake, Mathlib and their build dependencies are outside the Python bill of materials. Preserve applicable upstream notices for any future distribution. The historical review in `verification/BATCH12_10_DISTRIBUTION_BOUNDARIES.md` records unresolved distribution-specific checks for nested widget packages.
- **Manuscript.** Paper sources, editorial assets and third-party figures require separate review. The runtime package supplies no permission to reuse them.

The authoritative public scope is in `governance/PUBLICATION_SCOPE.md`. The open decisions are listed in `LICENSE_AND_REDISTRIBUTION_MATRIX.json` in the candidate and under `release/` in the checkout.
