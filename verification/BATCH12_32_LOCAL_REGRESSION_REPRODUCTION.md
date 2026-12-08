# Batch 12.32 — fresh source-bound local arithmetic regression reproduction

Date: 2026-12-08. Pinned documentary parent `89932522b6a92611482f8a0564ff4e3505bacbf4`. Accepted native source `47d7075eb5704debb8f5a458abae20e431763ee4`, main replay 48060533302. Scope: selected existing public standalone mathematical regression tests; no new theorem, mathematical method, application-specific functionality, or external review.

## 1. Actual local reproduction

The GitHub connector retrieved the original public [regression source at the accepted revision](https://github.com/HMarcusWH/FFBBP/blob/47d7075eb5704debb8f5a458abae20e431763ee4/examples/abstract_counterexamples.py), blob `cff729d4d47d0546638c2c2a3391788f5a18e655`. It contains 126 named methods. The header and 12 complete existing methods were selected, covering relevant arithmetic support for the four correspondence reviews and the most recent four executable batches. Thirteen exact inclusive line ranges were transcribed and joined with one newline separator. Each individual range and assembled source matched connector-side byte counts and FNV-1a 64-bit checksums. The connector also generated a Git blob directly from the selected source ranges; the local assembled source's computed Git object hash independently matched it exactly, strengthening the transcription check.

| Evidence | Bytes | Local SHA-256 | Matching Git blob |
| --- | ---: | --- | --- |
| [Source extract](evidence/BATCH12_32_LOCAL_REGRESSION_SOURCE.txt) | 14734 | 0097cd28b75302f427953cc70e6bde7031e790014df8d5ab0c9c718bd83a5b8e | 64633474ac05915d7528a087cbf01ecf91225a16 |
| [Actual execution log](evidence/BATCH12_32_LOCAL_REGRESSION_EXECUTION.log) | 1533 | f654ddb90b554a352af22baf9c7a123abb83f6ee68971fb39c6aa11bb66985ea | f1aec9bb2b12fb4f0f4d235d6354629be224050f |
| [Machine-readable local receipt](evidence/BATCH12_32_LOCAL_REGRESSION_RECEIPT.json) | 5953 | 7c0477134834a368b70f2b553b67712554106f3af4cb8ab9c55708343607f5d3 | 783b6410e97be2a0f22c746eeca9c14724104935 |

The retained source extract is a text evidence record, not an additional build input. The permanent receipt and log were reconstructed from actual local output; their Git blob IDs match the locally computed hashes. The local delivery ZIP contains the exact source extract as regression_subset.py, execution log and receipt; 6,863 bytes, SHA-256 `e98c14035e6f2f56dfb70bbce66b74743a0b234cf5e017fa83e7a62ec81d55d3`; ZIP CRC verification passed.

Python 3.13.5 on Linux x86_64 executed the source-bound subset using python -m unittest -v regression_subset. Result: 12 tests in 0.261 seconds, OK, zero failures, errors or skips.

| Existing source method | Source lines | Observed result |
| --- | --- | --- |
| test_m09_observational_agreement | 73–77 | PASS |
| test_m01_prior_odds | 181–190 | PASS |
| test_m08_intersection_bounds | 223–231 | PASS |
| test_m02_conditional_law_agreement | 289–308 | PASS |
| test_m15_coverage_diameter_counts | 387–401 | PASS |
| test_b10a_pushforward_and_composition | 493–515 | PASS |
| test_b10b_conditional_multiplication_and_null_rejection | 539–560 | PASS |
| test_b12_15_two_weight_normalization | 2315–2336 | PASS |
| test_b12_24_rare_outlier | 2525–2562 | PASS |
| test_b12_25_signed_scalar_intervals | 2565–2611 | PASS |
| test_b12_26_signed_midpoint | 2614–2641 | PASS |
| test_b12_27_fixed_event_counterexamples | 2644–2698 | PASS |

This is a new bounded local regression execution on verified excerpts. It is not a full-file local checkout, a full 126-method local execution, new Lean evidence, or an external mathematical attestation. The 12 methods already belong to the accepted suite; the accepted method count does not increase. The four correspondence assessments remain documentary and retain their stated unresolved mathematical/provenance limits.

## 2. Fresh local evidence comparison

All five retained predecessor/R1/R2/PR/main archives were reopened, locally SHA-256 rehashed and ZIP CRC checked. Their lengths and digests match the accepted records. All manifest and inherited integer diagnostic bytes agree; the predecessor report is the exact prefix of the passing PR/main reports; both passing reports and fixed-event diagnostics agree byte-for-byte. The main report's locally computed Git blob is `99cf16fb5421dbd67970988e8804d811b96617b4`; 1,075 lines. Detailed archive digests are retained in the receipt. This is actual local byte verification, not new Lean execution.

## 3. Remaining independent gates

Fresh local preflight: Lean, Lake and Elan absent from PATH; GitHub hostname lookup failed with temporary name-resolution failure. Independent native reproduction therefore remains blocked here. The full source was read through the connector, but a full local source checkout was not obtained; the verified subset was selected to make useful progress without overclaiming the reproduction scope. The previous 12.6 historical 15-method local execution remains a separate record and is not added to the current subset count.

The [12.31 reviewer handoff](BATCH12_31_PROVENANCE_ASSURANCE_HANDOFF.md) remains controlling for independent review of the current public evidence. No external reviewer has been appointed or contacted. Independent native reproduction and mathematical sign-off, original historical source provenance, library-wide dependency assurance, licensing and release authorization remain outstanding. A properly provisioned independent reviewer and environment are needed for further assurance; no further native or mathematical closure follows from the selected Python checks. Preserve frozen RC1, the strict named empty-axiom policy and all accepted/failed evidence.

**Disposition: fresh verified local selected arithmetic regression PASS (12/12); full local regression, independent native reproduction and external sign-off remain outstanding. Accepted baseline unchanged: 1,075 named declarations, 126 regression methods, 208 native build jobs.**
