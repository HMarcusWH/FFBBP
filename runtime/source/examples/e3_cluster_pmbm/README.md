# Conditional Poisson-cluster PMBM example

These are inherited synthetic fixtures, not calibrated real observations.

From `research_runtime`:

```bash
python -m ffbbp gaussian-multireturn-pmbm \
  --model examples/e3_cluster_pmbm/model.json \
  --epochs-json examples/e3_cluster_pmbm/epochs.json \
  --field-path examples/e3_cluster_pmbm/field_path.json \
  --return-profile examples/e3_cluster_pmbm/return_profile.json \
  --verify-three-way --checkpoint-out /tmp/ffbbp-e3-cluster-checkpoint.json \
  --out /tmp/ffbbp-e3-cluster-posterior.json
```

Use `--sensor-nuisance examples/e3_cluster_pmbm/sensor_nuisance.json` to
integrate an *explicit finite Markov nuisance path mixture* instead. That
mixture cannot be written to one collapsed PMBM checkpoint.

`--hypotheses 0` exhausts represented global hypotheses (the default),
`--history-lag 0` retains full represented trajectory history. Increasing
these bounds is NOT a statistical field-detection qualification.
