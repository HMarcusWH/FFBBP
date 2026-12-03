# Batch 12.4 — retained evidence integrity and reproducibility boundary

Date: 2026-12-03. Reviewed documentary parent `0df690df91e9845b6c18c960b22dfcd75ab98fe0`. Native baseline: [main replay 46958713560](https://github.com/HMarcusWH/FFBBP/actions/runs/46958713560), merge `516dfb9ae5270684b1932dccde3be46e3bf849bf`. Scope is the existing abstract mathematical proof evidence; no new mathematics, application, or native execution is introduced.

## 1. Direct archive checks

All five GitHub Actions ZIP archives were downloaded into the working container. Python hashlib computed SHA-256 from the actual archive bytes; zipfile.testzip checked CRC integrity. Every archive matched its provider byte length and digest and contained exactly lake-manifest.json, lean-smoke.log and lean-build.log.

| Archive ID | Run ID | Bytes | Locally recomputed SHA-256 | CRC |
| --- | --- | ---: | --- | --- |
| 15616599309 | 46905432275 | 16592 | 136df09d3d8b6144e7efbf332e4acc94d444e8c94fab4daf8d46cb6db2c04f0b | PASS |
| 15623514127 | 46914959047 | 16888 | 36d02f8441e00c78181f088fb96c7d40c37cca927b0fcb5dd9ac16fbaa067b30 | PASS |
| 15638072535 | 46938789508 | 16869 | 062a858d04400918bdaa72007cb28a96c6024c387d7ce9593e3803a9ea0ae173 | PASS |
| 15639919424 | 46939140498 | 16857 | 03b9e7b26a6711d3f6153fef01db131444bfbf00c8706bc3d111f55caa43481b | PASS |
| 15647172166 | 46958713560 | 16875 | 590a009978db2516f0c77c84e9e6db7f8853fd648537226fc803352354435a5d | PASS |

All five manifest members are byte-identical. All three successful 794-line smoke reports are byte-identical. The earlier 777-line smoke report is their exact byte prefix. The failed initial report differs from the accepted report on line 781 alone: the beforeTV report changes from [propext] to empty axiom dependencies. The three successful build logs end in “Build completed successfully (196 jobs).”

| Member | Bytes | SHA-256 | Computed Git blob |
| --- | ---: | --- | --- |
| Common manifest | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a | d0d5afd6f802f8159255011089485e0806a64fc1 |
| Prior report | 59148 | 8ae3b437f15b2bae1518fe73ff59275fd2ac41f4df9aea46faf35ed094b59388 | 0575037790629b1889746bf136f45466dbd2885b |
| Initial failed report | 60609 | c644a8404223bab2a7fcdbb387a4d60517af11a3c65196711474f2de6a635fe9 | 9ac6b9438afeca383ce27f9d315b0a158fcb728f |
| Successful report | 60610 | 7883cf42abb0ca531473a9b47103c4ada0e36189ddea3492f1bd5176efdd5c18 | 3d6887d831d89dbc7aecc5d12d4e97d4e6a055cf |

The computed member Git blobs match the committed manifest and three permanent evidence reports. The accepted report contains 794 unique exact empty-axiom report lines, in source audit order. Both complete report passes in hosted Lean job 143740280273 match the permanent report. Hosted Python job 143740281585 reports 111 passed methods in 0.918 s.

## 2. Source identity

GitHub compare lists 16 changed paths from the tested main replay through the reviewed parent, all documentation or retained evidence. No executable source or dependency change is present in that comparison. These critical files were individually retrieved at both commits and their content and blob IDs compared:

| Path | Common Git blob |
| --- | --- |
| FFBBP.lean | 8691c52e51cde0f72de98aeb5ca8b93e3ebec3ca |
| FFBBP/Foundations/Structural.lean | eea2612c1545242c695249d6da2b517e42672f99 |
| FFBBP/Foundations/PrefixLaws.lean | eec550472181163872079f442816c8eb00048ebf |
| examples/abstract_counterexamples.py | e3d5d7528b51cf224d5511f4cfab49aeec50c0f8 |
| .github/workflows/mathematics.yml | d8aa9ad7951d4a07d01817b4baffca885b5e73a1 |
| lean-toolchain | a6aff065db2882c535684f8c5bcd4f16e9a23915 |
| lakefile.toml | 327357be180e0cfa63b36fe6e78ad8b1f45f7eb5 |
| lake-manifest.json | d0d5afd6f802f8159255011089485e0806a64fc1 |

The current source still contains 111 test methods. The four Batch 12.1 historical endpoints appear exactly at permanent report lines 22, 23, 33 and 34. Their explicit hypotheses and interpretation boundaries are unchanged.

## 3. Evidence custody

A downloadable local preservation bundle was prepared from the five exact provider ZIP byte streams plus a machine-readable verification receipt. Its outer ZIP CRC and each enclosed original archive's byte identity were checked.

Bundle: FFBBP_Batch12_4_verified_evidence_2026-12-03.zip
- Bytes: 91007
- SHA-256: 215fa065eb497e09e69ce7141e65138b4cea7a210020ea3b71f134b2a33c2d2e
- Verification receipt SHA-256: 05a32b9e270e3902452c1a8e988740d8a356a1111e0f915b69965200b2cc8d1e

The bundle is a separate conversation attachment, not a repository file or durable repository-hosted URL. The provider artifacts are scheduled to expire on 2027-01-01. The committed receipt records their identities, not a claim that the original archives will remain available indefinitely.

## 4. Disposition and limitations

Direct archive-byte integrity, report identity and current source preservation pass. This is a new local rehash and content comparison of retained evidence, not an independent native proof replay or third-party mathematical review. Lean and Lake were not present in the working container PATH; no new native execution is claimed. The strict acceptance policy remains unchanged. No alternate proof track is enabled, no explicit theorem premise is discharged, and no structural or analytical closure or operational validation follows.

Next assurance gate: independently controlled reproduction of the existing scoped abstract mathematical baseline and separate review of its stated assumptions. Residual correspondence, structural/analytical limitations, independent mathematical review, library-wide assurance, maintenance, licensing and release authorization remain outstanding.
