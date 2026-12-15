# DEV59 — integrated mathematics, numerical inference and qualification

Baseline: merged DEV58, commit `891fd00b48b9e2fcade398e4be4b1e5f7effff4b`, tree `20b036e98ffcdfc4f1f08cf29b849675ea7a3019`.

This development candidate implements the fourteen work packages agreed for the next PR. The verification record is the authority for completed executions. Code availability, finite theorems, numerical certificates, measured performance and independent programme acceptance are separate outcomes.

## Work packages and acceptance criteria

| Package | Deliverable | Acceptance criterion |
| --- | --- | --- |
| W01 Evidence consolidation | [Per-identity ledger](evidence/DEV59_REGRESSION.json), [preserved CI artifacts](evidence/DEV59_BASELINE_ARTIFACTS.json) | Reconstruct all 8,028 frozen identities and the disjoint 7,989 observed-pass union from original receipts; preserve 39 nonpasses and source/profile scopes. |
| W02 Dobrushin contraction | [Mathematics](DEV59_MATHEMATICS.md) | Kernel-check computed row-TV contraction and weighted perturbation for actual finite laws; include zero coefficient and sharp examples. |
| W03 Likelihood normalization | [Mathematics](DEV59_MATHEMATICS.md) | Prove signed-surplus normalization with unequal positive evidence and the larger-normalizer denominator, plus evidence enclosure premises. |
| W04 Finite composition | [Mathematics](DEV59_MATHEMATICS.md) | Compose the proved transition, likelihood and approximate-only pruning steps for arbitrary supported finite histories and current-marginal events. |
| W05 Implementation correspondence | [Implementation crosswalk](DEV59_IMPLEMENTATION.md) | Identify each statement, representation, outward-rounding operation and refusal limit; check independent references without calling testing a proof of Python. |
| W06 Adaptive integration | [Numerical inference](DEV59_NUMERICAL.md) | Implement computed rational polynomial cell enclosures, deterministic refinement, precision adaptation, cache accounting and bounded refusal. |
| W07 Multi-epoch certificates | [Numerical inference](DEV59_NUMERICAL.md) | Exercise rectangular transitions, likelihood uncertainty, missing observations, pruning, small evidence and finite cardinality changes against separate references. |
| W08 Profiling and optimization | [Performance](DEV59_PERFORMANCE.md) | Profile actual work and add a bounded exact-input cache; require unchanged checked outputs and count setup and cache costs. |
| W09 Resource comparisons | [Frozen benchmark protocol](diagnostics/dev59_benchmark_protocol.json) | Compare declared evaluation, time and memory budgets separately, with actual consumption, quality, latency tails and all refusals retained. |
| W10 Adaptive allocation | [Budget module](../runtime/source/ffbbp/dev59_budget.py) | Compare fixed and adaptive allocation under the same logical budget; preserve target identity and check the complete selection transcript. |
| W11 Native and portability | [Portability](DEV59_PORTABILITY.md) | Execute declared Python/platform profiles, cold-install probes and native comparisons; separate exact replay from numerical equivalence. |
| W12 Mathematical edition | [Edition](DEV59_EDITION.md) | Rebuild the assembled candidate and compare previous types, owners, constants, direct dependencies and axiom reports. |
| W13 Full regression | [Verification](DEV59_VERIFICATION.md) | Attempt all 244 public source modules and restored/native contexts, retain every disposition, require no lost prior passes or unexplained outcomes, and obtain current-source guest/host receipts. |
| W14 Programme and publication | [All 74 requirements](DEV59_PROGRAMME.md), [DEV60 inputs](DEV60_PUBLICATION_INPUTS.md) | Bind the new engineering evidence, preserve original exit criteria and prepare reproducible manuscript inputs without granting external acceptance. |

## Dependencies

W01 establishes the evidence baseline. W02 and W03 feed W04; W05 maps their assumptions to W06/W07. W08 establishes the optimization baseline; W09 evaluates W08 and W10 using a protocol frozen before measurement. W11 measures only available profiles. W12 and W13 must validate the integrated candidate before W14 records its final results.

## Deliberate limits

The adaptive integrator supports explicit rational univariate polynomial models on compact domains. The filtering certificate supports finite current marginals with supplied kernels and likelihood enclosures. Specific continuous synthetic examples derive their own cell premises. These results do not establish arbitrary upstream bounds, continuous-to-atomic total variation, infinite horizons or a complete joint-history theorem.

The default historical solver, Q2 rule, native admission locks and accepted mathematical edition are retained. The candidate edition and native compatibility profile have explicit versioned entry points. Project licensing, independent study administration, off-host custody, external data rights, final manuscript qualification and final release remain separate programme obligations.

## Review and merge evidence

Use the [verification record](DEV59_VERIFICATION.md) and checks for the exact PR head. Historical artifact verification is a readback, not a new experiment. The comprehensive accounting job may succeed while explicitly retaining historical owner refusals and unavailable contexts; its `all_source_tests_passed` field remains truthful. New tests receive no credit in the original 8,028-identity count.
