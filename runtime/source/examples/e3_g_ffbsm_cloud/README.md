# Conditional finite-cloud smoothing

The dev18 example uses a frozen synthetic multi-axis model and observations.
The hidden synthetic states are excluded. This example runs the sampled
backward paths (FFBSi) and the deterministic marginal smoother (FFBSm) on
the same filtering clouds.

Start in the repository root with the [runtime dependencies](../../../README.md)
installed in your active Python environment. Run the block in Bash.

```bash
cd runtime/source
work="$(mktemp -d)"
data=examples/e3_g_ffbsm_cloud
python3 -B -m ffbbp e3-g-joint-history \
  --model "$data/model.json" --epochs-json "$data/epochs.json" \
  --particles 12 --seed 1701 --path-draws 7 --max-backward-terms 200 \
  --ffbsm-marginals --max-ffbsm-terms 144 --out "$work/smoothing.json"
```

Open the printed output path. Compare `smoothing` and `marginal_smoothing`
using the summary in `marginal_vs_path_sampling`. The two-epoch example
budgets 12 × 12 backward pairs for FFBSm. The marginals are conditional on
these particles. Differences from seven sampled paths do not bound the error
of the continuous posterior or establish causation or real-world attribution.
