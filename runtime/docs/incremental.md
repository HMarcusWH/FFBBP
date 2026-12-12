# Revising a dynamic estimate from a saved prefix

Use a checkpoint when a late observation may be corrected repeatedly. The default `infer` and `revise` calls still perform complete runs. The optional prefix is available for the discrete and continuous synthetic reference models. Native-worker checkpointing is disabled.

## Example

`checkpoint_at=3` saves the state after epochs 0, 1 and 2. A correction at zero-based position 3 can reuse it.

```python
from ffbbp.advance_dynamic import demo_model, infer, revise, synthetic_epoch

model = demo_model(continuous=False)
epochs = [synthetic_epoch(t) for t in range(4)]
first = infer(model, epochs, checkpoint_at=3)

# Store these two digests separately from the mutable result.
snapshot_anchor = first["snapshot_sha256"]
checkpoint_anchor = first["checkpoint_sha256"]

changed = synthetic_epoch(3, reading=2., revision=1)
result = revise(model, epochs, snapshot=first["revision_snapshot"],
                expected_digest=snapshot_anchor, checkpoint=first["checkpoint"],
                checkpoint_sha256=checkpoint_anchor, position=3, replacement=changed)
assert result == infer(model, epochs[:3] + [changed])
```

The checkpoint is a compact ASCII JSON string, capped at 8 MiB. Persist it verbatim. Its digest covers the exact string bytes. Reformatting the inner JSON invalidates it. The two retained digests must come from a trusted run. An actor who can replace the payload and its trusted digest can substitute state. Keep these records private because they contain particle trajectories and random generator states.

## Reuse conditions

- Supply the original ordered observations, the latest snapshot and its separate digest for every correction. The existing source and revision rules still apply. For the next correction, use the updated observations and new snapshot.
- Choose one prefix length from 1 through the number of epochs minus 1. Its endpoint may precede the correction by several epochs. Replay starts at the first unsaved epoch. A correction inside the prefix requires an earlier checkpoint or a complete run. To perform the latter, omit both checkpoint arguments.
- The checkpoint binds the observation prefix, law, model, kernel, sampler settings, work limits, target-cache capacity, Python implementation and version, NumPy version and ten solver source files. A caller may reuse a trusted checkpoint across different revisions of the suffix. A mismatch fails explicitly. Keep the numerical libraries and host environment fixed when comparing binary64 results.
- Each retained ancestor occupies one slot per layer. Its state and parent link recover the sampled history, labels and GP residuals from the bound observations. The checkpoint restores both random number generators, normalized weights, trace, spatial rejection counts and cumulative target counts. No cached likelihood crosses the boundary. Epoch-indexed keys prevent an earlier cache entry from serving a later epoch.
- The final summaries include all epochs. A later observation changes posterior weights for earlier states, so smoothing and GP summaries run again. Returned work counters cover the whole trajectory, including the saved prefix. A resume cannot reset the original budget. For work performed during the revision alone, subtract the saved prefix's `misses` and `draws` from the final `physical_target_evaluations` and `spatial_draws`.

## Synthetic timing check

The paired check used four epochs, 256 particles, the temporal graph proposal with three candidates, one move and seed 911. It changed only the fourth epoch and used a three-epoch checkpoint. All resumed results matched the complete revision, including work counters. The test suite also compares JSON outputs for every proper boundary and all three proposals.

| Model | Full revision | Resumed revision | Reduction | Physical target evaluations, full → resumed | Checkpoint bytes |
|---|---:|---:|---:|---:|---:|
| Discrete | 368.63 ms | 155.26 ms | 57.9% | 1,743 → 679 | 41,917 |
| Continuous | 613.40 ms | 218.65 ms | 64.4% | 4,096 → 1,024 | 74,133 |

Each time is a median of nine paired runs after one warm-up, alternating run order on a shared Linux host with CPython 3.12.16 and NumPy 2.3.5. The revision timings include checkpoint validation, state restoration and smoothing. The initial capture and storage I/O are separate. Initial inference medians without and with capture were 367.41 and 337.03 ms for discrete, 595.18 and 628.89 ms for continuous. Host noise precludes a precise estimate of capture overhead. These timings apply to this fixture only. They provide no accuracy certificate or release authorization.

Run from the private build root to reproduce the tests and obtain raw timings on another host.

```sh
PYTHONPATH=source python3 -B -m unittest discover -s tests -p test_incremental.py -v
OPENBLAS_NUM_THREADS=1 PYTHONPATH=source:tests python3 -B - <<'PY'
from test_incremental import benchmark
benchmark()
PY
```
