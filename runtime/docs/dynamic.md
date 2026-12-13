# Dynamic groups and a space-time Gaussian residual

This private synthetic extension reuses the selected B016/B017 and U05 laws. It changes the scalar O observation by adding a Gaussian process evaluated at a random location. The resulting target has its own identifier `SYNTHETIC_U05_SPACE_TIME_GP_RESIDUAL_V1`. Its evidence cannot be substituted into U07, R90 or other targets.

## Reproduction

From the directory containing `source`, `records` and `tests`, run

```sh
PYTHONPATH=source python3 -m unittest discover -s tests -p test_dynamic.py -v
PYTHONPATH=source python3 source/scripts/advance_dynamic_study.py --output /tmp/dynamic.json
```

The Python entry points are `ffbbp.advance_dynamic.enumerate_paths`, `infer` and `revise`. `scripts.advance_dynamic_study.run()` reproduces the comparison in `records/dynamic.json`. Results use binary64. Tiny differences across numerical libraries can change a digest. The fixed parity tolerance is 1e-10 on the listed coordinates. The native dependency flags in a regenerated file describe the executing host.

### Revising a saved result

V2 binds the ordered input digest, model, observation law, kernel, method, particle count, candidates, move flag, seed, both work limits, native mode and data role in a serializable snapshot. Retain the snapshot digest separately in trusted storage. An untrusted caller who can replace both a document and its hash can replace the whole history. This API provides a consistency check without external authentication.

```python
from ffbbp.advance_dynamic import Kernel, demo_model, infer, revise, synthetic_epoch

model = demo_model(continuous=False)
epochs = [synthetic_epoch(0), synthetic_epoch(1)]
first = infer(model, epochs, seed=161, particles=128, kernel=Kernel(seconds=.9),
              max_evaluations=1024, max_draws=10000)
anchor = first['snapshot_sha256']
replacement = synthetic_epoch(0, marks=(), revision=1)
corrected = revise(model, epochs, snapshot=first['revision_snapshot'],
                   expected_digest=anchor, position=0, replacement=replacement)
assert corrected['work']['seed'] == 161
assert corrected['work']['particles'] == 128
```

A correction preserves the physical epoch, requires a new source hash and increments the relevant revision. Keep both the updated observations and the new snapshot for the next correction. Changed settings require an explicitly separate inference. V1 observation digests alone cannot establish the original run configuration. Regenerate a snapshot from verified V1 settings and compare the prior posterior digest before migrating a historical run.

## Joint law and limits

A latent history carries a field index, birth counter, variable list of entities and exclusive partition at each epoch. Entity identifiers are local birth ordinals. The existing U05 demo laws specify the bounded interacting survival and birth kernel, split and merge kernel, response process, site coupling, H origin probability and C Poisson count. B016 has categorical responses. B017 uses two continuous, nonexclusive Beta amplitudes per live entity in a fixed basis. This preserves the distinction between influence and partition. Caps are part of the law. This extension accepts one to four chronological epochs, up to three live and four lifetime ordinals and eight H marks per epoch. Explicit H, C and O opportunities, distinct raw origins and synthetic calibration identifiers are required. The source identifiers enforce consistency within the submitted history. They cannot establish external authenticity.

For a proposed population history, let \(x_t\) be the mean live site in metres on the synthetic line with sites 0 and 1. The empty population uses location 0. The independent, zero-mean GP \(f\) enters the active O observation as

\[
Y_t=m_{\rm U05}(s_t)+f(t,x_t)+\epsilon_t,\qquad
K_{ij}=v\exp[-\tfrac12((t_i-t_j)^2/\ell_t^2+(x_i-x_j)^2/\ell_x^2)] .
\]

The defaults are \(v=0.32\) squared reading units, \(\ell_t=1.8\) seconds and \(\ell_x=0.65\) metres. Sensor noise is independent with variance specified by each O opportunity. H and C are conditionally independent given the trajectory and O shares the trajectory. The path likelihood integrates the GP once. Absent O values contribute no residual or noise term. The observation-density objective comes from Gaussian conditioning with fixed parameters. No training or variational fitting occurs.

For scaled coordinates \(u_i=(t_i/\ell_t,x_i/\ell_x)\), the kernel equals \(v d_i d_j\sum_{k\ge0}(u_i^T u_j)^k/k!\), with \(d_i=\exp(-\|u_i\|^2/2)\). Each finite sum is a Gram matrix of scaled tensor powers. The limit is positive semidefinite. Positive observation variances give strict positivity for the noisy solve. Cholesky failures and negative covariance eigenvalues outside the documented implementation tolerances cause refusal. The mixture reports both the expected conditional covariance and the covariance of conditional means, combined via total covariance. H-origin summaries split each observed colour count between expected clutter and birth ordinals. Their sum must match the observed count. Inactive H has no assignment summary.

### Particle law

The filter samples the parent from the previous normalized weights, then draws K independent candidates from the original capped transition using its Gibbs rejection sampler. Each receives the current H, C and conditionally predictive O likelihood \(L_i\). Current group members exchange equal-site messages, and surviving ordinals receive a signed site-persistence message from the previous epoch. The temporal graph score \(g_i\) averages the hyperbolic tangent of incoming sums over live ordinals. Empty graphs score zero. State follows the sampled genealogy. By default a revision replays all epochs from a clean seed. [Verified checkpoints](incremental.md) allow an unchanged prefix to be reused. See [sampler selection](selection.md) and [memory measurements](memory.md) for the four-epoch comparison and updated implementation.

The graph logits are \(0.85\log L_i+0.28g_i\). The local comparison uses \(\log L_i\) alone. The common U06 bridge mixes softmax with a 5% uniform floor. Selecting index \(J\) gives weight \(L_J/(K q_J)\). Conditional expectation over this index against any bounded test function equals the average of \(L_i h(s_i)\) over the batch. Averaging over the transition draws restores the desired update. Repeated state values retain separate candidate indices. No likelihood is multiplied by a graph score.

An optional independence Metropolis step redraws the latest transition at fixed parent and accepts with probability \(\min(1,L'/L)\). Detailed balance follows from the symmetric product of the two prior masses or densities times \(\min(L,L')\). The pre-move weights remain attached to the moved particles. The smoother follows the retained genealogies. This construction supplies neither a finite-sample error certificate nor a mixing guarantee. Refused runs are not silently replaced or retried.

## Development evidence

Two synthetic two-epoch fixtures each contain 6,052 complete history paths. The online innovation calculation uses the generating-polynomial H evaluator. The reference enumerates H assignments, computes Poisson probabilities separately and evaluates the entire Gaussian density in one batch. The two routes share B016 transition enumeration. They check log evidence, cardinality, field, split and merge probabilities, joint presence and co-membership, and GP mixture means and covariances. The largest absolute differences were 2.23e-16 or less on the ordinary fixture and 3.56e-15 or less on the discordant fixture. The comparison covers selected coordinates and excludes full trajectory-distance and interval-rounding claims.

### Matched target work

Each of the 60 runs charged 1,024 logical evaluations of the joint predictive likelihood. The first three designs use 128 particles, three candidates and one move per epoch. Bootstrap with a move uses 256 particles and one candidate. Plain bootstrap uses 512 particles, one candidate and no move. Only the graph proposal with more than one candidate evaluates graph messages. All designs preserve the selection draw. The spatial rejection counts, parent counts, genealogy lengths, and wall time can differ. The logical budget is identical. Cache hits reduce physical computation by amounts that depend on the sampled states. For each of six seeds 161–166, the maximum absolute difference over the listed coordinates and epochs was calculated before averaging across seeds. ESS is the mean final effective sample size, with a different particle count for each bootstrap comparison.

| Fixture | Method | Cardinality | Field | Co-group | GP mean | Log evidence | ESS |
|---|---|---:|---:|---:|---:|---:|---:|
| Ordinary | Uniform selection | .0980 | .0775 | .0153 | .0429 | .2155 | 36.1 |
| Ordinary | Temporal graph | .0620 | .0605 | .0191 | .0272 | .1031 | 62.9 |
| Ordinary | Local likelihood | .0565 | .0572 | .0213 | .0337 | .0900 | 65.7 |
| Ordinary | Bootstrap with move | .1146 | .0213 | .0286 | .0326 | .1215 | 74.9 |
| Ordinary | Bootstrap | .0375 | .0254 | .0127 | .0139 | .0891 | 147.6 |
| Discordant | Uniform selection | .1637 | .1440 | .1652 | .1484 | .4922 | 16.6 |
| Discordant | Temporal graph | .1008 | .0860 | .0921 | .0791 | .1975 | 31.7 |
| Discordant | Local likelihood | .1511 | .1216 | .1157 | .0746 | .2710 | 27.8 |
| Discordant | Bootstrap with move | .1218 | .1153 | .1657 | .0537 | .2599 | 30.4 |
| Discordant | Bootstrap | .1180 | .0686 | .0916 | .0524 | .1396 | 52.0 |

The graph reduced mean absolute log-evidence error relative to uniform candidate selection in both fixtures. Plain bootstrap had lower log-evidence and GP-mean errors in both fixtures. The graph had smaller cardinality error on the discordant fixture. These results leave route selection open. Use `method='UNIFORM', particles=512, candidates=1, move=False` for the plain comparison.

The four-epoch continuous run included changing populations, unobserved C and O opportunities in the last epoch, and weighted genealogy smoothing. Its 384 final particles represented 100 surviving first-epoch ancestors. Target evaluations totalled 6,144 and spatial draws totalled 36,609. This records degeneracy and resource use. It supplies no accuracy guarantee for continuous weights or larger populations.

### Computation and parity

The discrete CPU sampler uses a fresh 8,192-entry least-recently-used cache for each inference. The model, observation sequence and kernel remain fixed during the run. The cache key contains the epoch index, entire discrete world and complete Gaussian process history. Entry and exit clear any reuse across requests, including corrections. Continuous and native likelihood calls use zero cache capacity. Every logical likelihood evaluation consumes the same budget as before. The separate geometry cache stores conditional solve matrices and uses no measured values.

The recorded 60 runs charged 61,440 logical target evaluations, performed 18,558 physical evaluations and computed 9,216 graph messages. The `work` object records logical `target_evaluations`, `physical_target_evaluations`, `target_cache_hits`, `graph_candidate_slots` and actual `graph_evaluations`. In the continuous transition, repeated positions within one rejection loop reuse the same acceptance probability, bounded to 64 position tuples. Every draw still consumes the original budget and a fresh random variate. Every generated world is validated. The continuous example evaluated 14,710 spatial scores while drawing 36,609 positions. All 60 discrete posterior hashes and the continuous posterior hash matched the previous records. Work metadata and snapshot fields have changed.

### Optional benchmark

Run the following separately from deterministic replay. The output must be a new file outside the extracted tree.

```sh
out="$(mktemp -d)"
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONPATH=source \
  python3 -B source/scripts/advance_dynamic_benchmark.py --seeds 12 --output "$out/benchmark.json"
```

The benchmark uses intermittent, concentrated and mixed-observation fixtures outside the two development cases. It rotates the execution order, warms each method and compares common seeds starting at 7201 against the batch reference. The equal-work comparison uses 128 graph particles and 512 plain bootstrap particles. A second bootstrap configuration estimates a similar wall-time budget from a separate pilot on the ordinary development fixture. Use `--time-particles N` to replay the same particle count on another host. Inspect actual median timings before interpreting this comparison. The script records all individual errors and summarizes mean, median, 95th percentile and maximum. Peak traced allocation is measured on a separate repeat of the first seed. This can exclude native allocations. Neither timing nor allocation figures affect replay digests.

### Calibration boundary

A separate one-ordinal experiment draws 256 independent synthetic two-epoch histories using transition rejection sampling and a joint Gaussian draw. It computes the second O reading's predictive CDF conditioned on the first O reading by summing all 100 histories. H and C are absent. The central 90% interval covered 233/256 (91.02%). The descriptive Wilson 95% interval was 86.88–93.94%. The simulation covers the specified predictive mixture and excludes graph SMC calibration, detector transfer, real observations and confirmatory inference.

## What remains open

- B016–B020 and B027 have a bounded integration example. Continuous accuracy, large populations, longer histories, source authentication and independent administration remain open.
- B025, B026 and B029 have a CPU route and optional `native=True` parity path. The path calls the existing GPyTorch regression adapter on nonempty training histories and uses PyG scatter for nonempty edge lists when the graph proposal needs messages. Torch, GPyTorch, linear-operator and PyG were unavailable in this run. Native installation, dependency provenance, execution and numerical parity remain unverified. The graph uses fixed messages without learned weights.
- B051 and B057 need independently designed route selection, out-of-domain controls, larger matched-resource studies, application-specific calibration and protected studies. The comparisons here are development evidence only.

The release decision remains `DENY_FULL_RELEASE`.

## Recorded extension

The [three-case benchmark](../records/dynamic_benchmark.json) used 12 paired seeds per case. Plain bootstrap with 512 particles had lower mean absolute error than the graph configuration on all 21 case and metric combinations at equal logical work. At the pilot setting of 363 particles it also led on 21 of 21 in this run. Pilot times are approximate. The full-work bootstrap used more peak traced memory on the recorded seed. These comparisons concern correlated metrics on synthetic cases and do not establish a general ranking. Use the stored per-seed errors, distinct calculation counts and timing quantiles to re-evaluate the choice on other hardware.
