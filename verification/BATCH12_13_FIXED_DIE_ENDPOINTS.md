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
