# Current research architecture

## DEV60 opt-in integration

The [staging contract](../verification/dev60/distribution/source.json) adds three modules to a disposable packaging copy. The finite path solver uses all target trajectories in its messages. Pruning applies to the approximating law only. The separate H/G/C/O bridge projects the existing N29 joint posterior and compares it with an exhaustive oracle. N30 retains sole authority over correction commits. No projected statistic is admitted as new evidence. The polynomial and cache APIs preserve the target model and expose their own work counts. See the [integration tests and limits](../verification/DEV60_INTEGRATION.md).

## Inherited architecture

This document describes the executable research system at development build 59. The original October architecture is a design reference; the modules and records linked here determine the implemented scope. The historical programme is preserved in [programme.json](../runtime/records/programme.json). A development test does not grant one of its independent acceptances.

## DEV59 certified calculations and work allocation

The [DEV59 numerical interface](../verification/DEV59_NUMERICAL.md) supplies two explicit entry points. `adaptive_polynomial_inference` computes rational Bernstein cell ranges and exact prior cell masses for compact univariate polynomial models, then refines cells and outward precision within declared limits. `finite_history_inference` transports a finite current-marginal error certificate through rectangular kernels, uncertain likelihoods, missing observations and approximation-only pruning. A separate exact polynomial transition example derives its cell premises; arbitrary upstream models must supply their own justified premises.

The [implementation crosswalk](../verification/DEV59_IMPLEMENTATION.md) identifies every finite-law, positive-evidence, rounding and event premise. The [58-module mathematical candidate](../verification/DEV59_EDITION.md) proves the sharpened finite bounds and typed composition while preserving inherited declarations. Candidate compilation is distinct from adoption into the accepted library and from proving executable Python correct.

The [budget module](../runtime/source/ffbbp/dev59_budget.py) caches exact immutable inputs under entry/serialized-byte limits and allocates logical work among typed targets using fixed or width-per-cost selection. The checker validates targets, consumed costs, refusal decisions and the full selection transcript. Its cache-byte bound is not a process-RSS guarantee. [Benchmarks](../verification/DEV59_PERFORMANCE.md) compare logical, wall-time and observed-memory ceilings separately and retain every nonpass.

[Portability](../verification/DEV59_PORTABILITY.md), [fresh regression](../verification/DEV59_VERIFICATION.md) and the [all-74 assessment](../verification/DEV59_PROGRAMME.md) identify the actual executed profiles and remaining qualifications. The existing runtime routes and immutable historical admission locks retain their previous behavior.

## DEV58 optional conditional inference

The [DEV58 interface](../verification/DEV58_INFERENCE.md) connects supplied normalized partition enclosures to the existing finite-cell budget engine. It reports direct initial event bounds separately from an outward-rounded rectangle used for finite transport. The target alphabet is the named partition cells; no continuous-to-atomic TV or automatic cell-kernel semantics is asserted. The historical solver routes, source files and default profiles remain unchanged. The [explicit native research profile](../verification/DEV58_NATIVE.md) and [mathematical review edition](../verification/DEV58_EDITION.md) have separate admission boundaries.

## The inferred object

FFBBP represents uncertainty over physical histories, group structure, shared fields, nuisance variables and observation origins. Different model families use different state spaces and measures. A tracked object's position, a group interaction, an aggregate arrival rate and a static inverse problem are not interchangeable state coordinates.

| Family | Meaning | Executable examples | Boundary |
| --- | --- | --- | --- |
| H | Physical histories that are conditionally independent given the shared field and nuisance history | [Finite reference](../runtime/source/ffbbp/reference.py), [Gaussian reference](../runtime/source/ffbbp/gaussian_reference.py), [multi-return PMBM](../runtime/source/ffbbp/gaussian_multireturn_pmbm.py) | PMBM closure depends on the specified conditional independence, birth, detection and clutter laws. |
| G | Populations with group structure, interacting transitions or cardinality dependence | [Exact group filter](../runtime/source/ffbbp/multisensor_group.py), [variable-cardinality reference](../runtime/source/ffbbp/variable_group_reference.py), [group SMC](../runtime/source/ffbbp/variable_group_smc.py), [joint smoothing](../runtime/source/ffbbp/interacting_group_smoothing.py) | Particle approximations retain their sampling and support limitations. Exact small examples do not establish large-system performance. |
| C | Aggregate counts and marked events with exposure, selection and reporting | [Count factors](../runtime/source/ffbbp/u07_count_laws.py), [shared C/O reference](../runtime/source/ffbbp/u07_joint_reference.py) | An aggregate count need not correspond to a recoverable identity for each event. Missing, unavailable, censored and observed-zero reports have different likelihoods. |
| O | Measurements produced by a domain observation operator | [Operator factors](../runtime/source/ffbbp/u07_operator_laws.py), [shared C/O reference](../runtime/source/ffbbp/u07_joint_reference.py) | The implemented bounded Gaussian-prior models do not establish arbitrary nonlinear inverse-problem accuracy. Static observations do not acquire an artificial trajectory. |

The [N29 joint example](../runtime/source/ffbbp/n29_variable_hgco.py) combines H, C and O observations with a shared finite physical/group law. It is a specific two-epoch synthetic model with explicit overflow atoms and Gaussian marks. It is not a universal multiplication rule for the separate profile registries. A profile identifies its own law, prior, clock, base measure and implementation owner.

## A valid inference transaction

Let \(x\) denote the complete latent state or history for one registered model, \(\pi(dx)\) its prior and \(L_j(x)\) the likelihood for each distinct admitted physical observation. The target is

\[
 Z=\int \prod_{j\in J}L_j(x)\,\pi(dx),\qquad
 \pi(dx\mid y)=Z^{-1}\prod_{j\in J}L_j(x)\,\pi(dx),\quad Z>0.
\]

This expression applies only when the model justifies that factorisation. Shared calibration or nuisance dependence belongs inside the joint law. A derived crop, feature, graph embedding or tracker hypothesis is not an additional independent observation merely because a different worker produced it.

The [evidence graph](../runtime/source/ffbbp/evidence_graph.py), [observation contracts](../runtime/source/ffbbp/observations.py) and family-specific validators track observation identity and permissible transformations. A correction replaces the admitted version of a source. It must not multiply the corrected measurement by its superseded version.

```mermaid
flowchart TD
  A[Physical observations] --> B[Source and revision checks]
  M[Registered model] --> B
  B --> C[Posterior owner]
  A --> P[Derived proposals]
  P --> C
  C --> R[Posterior and source binding]
  R --> V[Separate numerical verification]
  V --> E[Research evidence]
```

The proposal edge changes how a calculation explores its support. It does not create another likelihood factor. Numerical verification reports the target, assumptions and error domain it actually checked.

## Reference and approximation paths

The finite references enumerate the admitted support subject to explicit work limits. Gaussian references analytically integrate the components supported by their model and enumerate the remaining discrete alternatives. These paths provide comparisons for the corresponding bounded examples; enumeration does not make an inappropriate model scientifically correct.

SMC represents the complete required joint state, including ancestry where a history is required. Proposal changes must preserve support and the correct importance ratio. Rejuvenation must target the registered posterior. Forward filtering, ancestral smoothing and backward simulation have different approximation properties and are recorded separately.

The [GP contract](../runtime/source/ffbbp/u06_exact_gp_contract.py) specifies a conditional Gaussian field calculation. The [native adapters](../runtime/source/ffbbp/u06b_native_adapters.py) compare optional backend outputs with that contract. A native backend result must have the complete expected shape and finite values. Its input role, hyperparameters and reported native environment remain explicit. Graph inference provides candidates under the [proposal contract](../runtime/source/ffbbp/u06_graph_proposal_contract.py); it does not certify the posterior.

The development build 54 adapter changes preserve supplied binary64 hyperparameters and small noise, keep the caller's random state, and evaluate proposal normalisation once. See the [backend verification record](../verification/DEV54_BACKENDS.md) for tested inputs, installed versions and measured differences.

## Numerical statements

There are several distinct numerical claims in the repository.

1. **A computed estimate** is the output of the declared algorithm. Agreement between two quadrature orders is a diagnostic.
2. **A conditional enclosure** bounds the registered finite or low-dimensional problem under the assumptions stated by its certificate. The [DEV53 bounds](../runtime/records/dev53/bounds.json) cover eleven selected cases. The failed [B15 record](../runtime/records/precision_b15.json) remains part of the evidence.
3. **Exact finite error transport** uses rational arithmetic on supplied finite probabilities, weight intervals and transition rows. The [DEV54 implementation](../runtime/source/ffbbp/dev54_finite_bounds.py) checks its finite inputs and keeps provenance. It does not derive a discretisation error for an arbitrary continuous field.
4. **Scientific qualification** concerns whether a model and its uncertainty statements work on the intended external observations. None of the previous three substitutes for that evaluation.

Conditioning can amplify upstream error when observation evidence is small. A safe downstream calculation therefore needs an evidence lower bound as well as an upstream error budget. If the required denominator is not separated from zero, the appropriate result is refusal or an explicitly uninformative bound. The [finite derivations and tests](../verification/DEV54_MATHEMATICS.md) state the actual hypotheses.

The [B16 record](../runtime/records/precision.json) and its frozen archive concern one three-scan target. They do not prove a general space-time Cox model, mesh convergence, arbitrary nonlinear operators or implementation correctness for all inputs.

## Corrections, persistence and ownership

The [bounded C/O journal](../runtime/source/ffbbp/advance_runtime.py) binds the model, source revisions, numerical result, certificate and implementation owner. Its six-generation example exercises count and measurement corrections. Reopening requires the corresponding owner implementation; a changed numerical implementation cannot silently claim an older journal.

The [DEV53 repair record](../verification/DEV53_REPAIRS.md) preserves the prior owner and its replay. Development build 54 adds a separate finite arithmetic module and backend repairs; it does not migrate those existing journals. Other posterior families have separate durable owners and recovery contracts. Cross-family or distributed recovery requires the identity and full prepared state demanded by that owner, not just a matching posterior mean.

The `demo`, `infer`, `epoch-demo` and `epoch-infer` commands require a new or empty output directory. They calculate before publishing a complete result set. A working-directory destination keeps its directory identity, and `run.json` is written last. Epoch metadata binds the model, ordered epochs and posterior by digest. Filesystem publication is separate from an already committed durable database transaction.

## Reproducible verification

Start with the [runtime guide](../runtime/README.md) and its pinned replay environment. Keep the 192 public tests, the original 695-case expanded selection, the 18 guest cases and new development checks distinct. Some selections overlap; their totals cannot be added to create a larger historical pass count.

The [current-source sweep](../verification/diagnostics/dev54_regression.py) freezes one source tree, runs modules in isolated copies and joins results to the original 8,028 identity hashes. Collection errors, missing historical inputs, skips, timeouts, source mutation and unobserved identities remain visible. A native pass for one of the eighteen profile-sensitive cases does not substitute for the pinned guest result.

The [strict mathematics](../FFBBP.lean) and [analytical review](../verification/BATCH12_50_REVIEW.md) remain separate. The [51 correspondence records](../verification/register/BATCH12_46_STATEMENT_RECONCILIATION.json) contain eighteen strict scoped matches and thirty-three analytical matches under recorded hypotheses. The accepted library's named axiom audit and the wider native constant inventory answer different questions. Neither establishes that every applied model in this runtime is formally verified.

## Distribution and the next release decision

Source and wheel builds use an explicit archive epoch and normalised archive metadata. The [distribution record](../verification/DEV54_DISTRIBUTION.md) specifies build inputs, installed entry-point checks and payload comparisons. Dependency inventories identify observed packages and files; an unspecified project license or unresolved third-party permission stays unresolved.

Current engineering work and residual programme criteria are recorded in the [DEV54 assessment](../verification/DEV54_PROGRAMME.md). Independent model provenance, external custody, delegated-host qualification, prospective scientific studies, rights decisions and owner approval retain their own gates. The release guard continues to return `DENY_FULL_RELEASE`.
