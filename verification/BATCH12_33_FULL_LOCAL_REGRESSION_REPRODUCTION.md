# Batch 12.33 — complete source-bound local arithmetic regression reproduction

Date: 2026-12-08. Pinned documentary parent `e02f7e6c95915713da43092cdf81629e2a7cf829`. Accepted native source `47d7075eb5704debb8f5a458abae20e431763ee4`, main replay 48060533302. Scope: reproduction of the existing public standalone mathematical regression file; no new tests, proofs, mathematical methods, operational functionality or external review.

## 1. Complete local source verification

The GitHub connector retrieved the full [accepted Python regression source](https://github.com/HMarcusWH/FFBBP/blob/47d7075eb5704debb8f5a458abae20e431763ee4/examples/abstract_counterexamples.py). Local GitHub DNS and direct public-source download were unavailable. The exact connector text was transferred losslessly in five checked chunks and reconstructed locally. The complete file's locally computed Git blob and length match the pinned original. The final source hash was checked before execution; no test was rewritten or replaced. The source contains 126 unique test methods, and AST inspection identified only the existing standard-library mathematical regression imports and test class.

| Item | Locally verified value |
| --- | --- |
| Source bytes | 127721 |
| Source SHA-256 | `6ac5bebf5200f871cfb3387b3825e8185eb5251c7a961e0463b30eba0f76f70e` |
| Source Git blob | `cff729d4d47d0546638c2c2a3391788f5a18e655` |
| Source identity | Exact match to accepted revision |
| Test inventory | 126 distinct methods |

## 2. Actual full-suite execution

Python 3.13.5, Linux x86_64. Command: `python3 -I -B abstract_counterexamples.py`. The process exited successfully; the full execution log contains 126 individual passing results and the final unittest summary, 126 tests in 1.809 seconds, OK. All 126 logged method names match the source inventory exactly. Failures, errors and skips: zero.

This closes the complete local Python-file reproduction gap recorded in [12.32](BATCH12_32_LOCAL_REGRESSION_REPRODUCTION.md). The earlier 12-method selected run remains a separate historical result; the accepted suite count is not increased. Local execution is not external independent attestation.

| Permanent evidence | Bytes | Local SHA-256 | Matching Git blob |
| --- | ---: | --- | --- |
| [Full execution log](evidence/BATCH12_33_FULL_LOCAL_REGRESSION_EXECUTION.log) | 14964 | 875639bb8da0469e5119c7b2425bee776272f4a23df6baff6b735714d3727ff8 | 2411308bcd82fb7d530a13dfc853831e73164e75 |
| [Machine-readable receipt](evidence/BATCH12_33_FULL_LOCAL_REGRESSION_RECEIPT.json) | 1576 | c9227fd36e2c56367f49bd566444f3b041a3e339dc68e58796243b1f9aed7b37 | 648af1ff2d8b617fb31ab59b46cbdff99805396a |

The permanent log and receipt were reconstructed for repository storage from actual locally observed output, and their Git object identities match the locally computed hashes exactly. The complete source remains at its existing accepted repository path and pinned revision; it is not duplicated as a new build input.

A separately delivered local ZIP contains the exact source, log and receipt: 28,937 bytes; SHA-256 `b54ec0a98699f9c56e020add852c4f2c567e6399d430d29e47d2fc65c361883c`. ZIP CRC and byte-by-byte member checks passed. The repository's permanent records do not depend on continued attachment availability.

## 3. Outstanding assurance gates

Fresh local preflight: Lean, Lake and Elan absent from PATH; GitHub hostname lookup failed with temporary name-resolution failure. Independent native Lean reproduction remains blocked in this environment. The accepted hosted native replay remains the controlling executable proof evidence: 1,075 unique named empty-axiom reports, 126 regression methods and 208 build jobs. No new native replay or theorem acceptance follows from the present Python run.

The [12.31 reviewer handoff](BATCH12_31_PROVENANCE_ASSURANCE_HANDOFF.md) remains controlling for independent review of the existing public mathematics. External mathematical sign-off, original historical source provenance, library-wide dependency assurance, project-wide licensing and release authorization remain outstanding. No reviewer has been appointed or contacted. Preserve frozen RC1, the strict named empty-axiom policy, all historical evidence and mathematical claim boundaries.

**Disposition: full exact-source local Python regression PASS (126/126); independent native reproduction remains blocked locally and external sign-off pending. Accepted mathematical inventory unchanged.**
