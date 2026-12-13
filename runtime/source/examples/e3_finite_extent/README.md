# Finite joint site/extent example

Run from the research-runtime root:

```sh
python -m ffbbp finite-extent-reference --model examples/e3_finite_extent/model.json --epochs-json examples/e3_finite_extent/epochs.json --algorithm PMBM --verify-three-way --out runs/e3_extent_output.json --checkpoint-out runs/e3_extent_checkpoint.json
python -m ffbbp finite-extent-reference --model examples/e3_finite_extent/model.json --epochs-json examples/e3_finite_extent/epochs.json --algorithm A --out runs/e3_extent_A.json
python -m ffbbp finite-extent-reference --model examples/e3_finite_extent/model.json --epochs-json examples/e3_finite_extent/epochs.json --algorithm B --out runs/e3_extent_B.json
```

`model.json` is a normalized, **synthetically chosen** two-site/two-extent H-family law; `epochs.json` is deliberately small same-time multi-sensor data. The result is a research diagnostic, not calibrated physical extent or a field-detection finding.
