# Batch 12.13 — fixed M13.03 dice endpoint candidate

Date: 2026-12-04. Pinned parent `065508319a81884d8dbe8f32254df29de4d22629`. This candidate concerns only the two original six-face textbook endpoint distributions at m = 1. The accepted [12.12 baseline](BATCH12_12_FIXED_PERIODIC_EXAMPLE.md) is 799 named empty-axiom reports, 112 regression methods and 196 native build jobs. No general identified-set or estimation method, arbitrary-parameter normalized correspondence, real-valued extension, or application is introduced.

Six closed candidate propositions cover exact correspondence with the historical endpoint count records at m=1, total weights, all six face probabilities for each fixed law, both even-face probabilities, and exclusion of 1/4 for the probability of face two in each fixed law.

- `FFBBP.FixedDieEndpointExample.historicalRows`
- `FFBBP.FixedDieEndpointExample.rowMasses`
- `FFBBP.FixedDieEndpointExample.lowFaceProbabilities`
- `FFBBP.FixedDieEndpointExample.highFaceProbabilities`
- `FFBBP.FixedDieEndpointExample.evenProbabilities`
- `FFBBP.FixedDieEndpointExample.quarterExcluded`

The additional 673-byte regression method was executed locally in isolation under Python 3.13.5: 1/1 passed. Its SHA-256 is `a59bbf0e2e062c903e10ffff284d425027b31e6f2c60734899f26df02244fc8e`; its FNV-1a 64-bit checksum `fc3fc3e265cf54f2` and length match the appended source. This does not constitute a full local regression suite run.

The root and workflow inventory both contain 805 names, preserving the previous 799-name order. The source has 113 test methods with the prior 112 preserved. Static removal of the appended declarations, audit entries and regression recovers the prior source, workflow and tests byte-for-byte. Existing dependencies, policy and reports remain unchanged. No new proof accepted before the strict native gate passes.

**Status: draft candidate; native verification and main replay pending.** Local Lean/Lake/Elan not available. Independent reproduction/review, broader formal correspondence and structural/analytical obligations remain open. No change to historical review sets or release authorization.

## Final acceptance — 2026-12-05

**Disposition: accepted and replayed within the fixed m = 1 textbook-example scope.** [PR #27](https://github.com/HMarcusWH/FFBBP/pull/27) merged at [`2f02be5b23a7fbb16ca6b09710c187da7a6fb78f`](https://github.com/HMarcusWH/FFBBP/commit/2f02be5b23a7fbb16ca6b09710c187da7a6fb78f). [PR run 47432060207](https://github.com/HMarcusWH/FFBBP/actions/runs/47432060207) and [main run 47459800538](https://github.com/HMarcusWH/FFBBP/actions/runs/47459800538) passed both jobs: 805 unique named empty-axiom reports, 113 regression methods and 196 native build jobs. Main Python job 145482243006 ran 113 tests in 1.663 s and returned OK. Main Lean job 145482243262 checked out the exact merged commit and reported successful compilation; its log contains the same 805 named reports. Existing nonblocking compiler warnings remain.

The candidate `ac53e554c53026e538c49540077ac84d0f3ca5d3`, tested PR checkout `37538c8e167bc1a6e435a57940d1a96148d992b6`, and actual merged commit all have tree SHA `49d3041072fea5e3df040f89c09dbaf5bf22489d`. Root and workflow ordered audit inventories agree exactly at 805 names. The checked Python source has 113 test methods.

All three original evidence ZIPs were read in the working container, rehashed and CRC checked, and contain exactly the expected manifest, smoke report and build log. Provider sizes and digests agree:

| Archive | Bytes | SHA-256 |
| --- | ---: | --- |
| Batch 12.12 main, 15880836763 | 16932 | eeeddae70d00d131c86cdc32a256b91b42720d9e350dfeb68df4c47350629204 |
| Batch 12.13 PR, 15897081370 | 17042 | 239dfc381c6aa07a7d395b675bbffa80d10e9d928b4b533c7be7c4341aa62159 |
| Batch 12.13 main, 15905094985 | 17029 | 578d16195e3b468c8bf91acd6e35c11ca6a792d4505d4f44bb89d02dda4d6faa |

All three manifests are byte-identical (SHA-256 `4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a`, Git blob `d0d5afd6f802f8159255011089485e0806a64fc1`). The PR and main reports are byte-identical (61,489 bytes; SHA-256 `46fc2400bf8d24689bf40de773fae4a87a97ccfa0267dfea2f0078cd89220a36`; Git blob `1b4f025236c1b67f69513d952dd530fba80d6c5c`). The 799-line, 61,015-byte preceding report is their exact byte prefix. The [permanent Batch 12.13 report](evidence/BATCH12_13_AXIOM_REPORT.txt) has the same Git blob identity as the archived bytes. All three archived build logs contain the successful 196-job completion. The previous report remains unchanged.

The six new closed propositions establish the declared fixed endpoint probability tables and their historical row correspondence only. No arbitrary-parameter normalized family, general identification theorem, structural or analytical closure, independent native reproduction or external review is established. The prior review sets, frozen RC1, pinned dependencies, strict policy and publication boundaries are unchanged. This reconciliation changes only documentary records and adds the permanent exact report. No new release or license is granted.
