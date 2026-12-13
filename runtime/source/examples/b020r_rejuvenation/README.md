# B020R finite interacting particle example

Run from `research_runtime` using an installed source tree or wheel:

```sh
python -m ffbbp b020-group-rejuvenate --model examples/b020r_rejuvenation/model_two_slots.json --epochs-json examples/b020r_rejuvenation/epochs_two.json --particles 300 --seed 61 --candidate-pool 3 --move-sweeps 2 --max-suffix-depth 2 --out /tmp/b020r_example.json
```

For the 12-slot fixed-Bernoulli profile change `model_two_slots.json` to `model_twelve_slots.json`, use a bounded particle count, and inspect ESS/acceptance diagnostics. These are illustrative finite model inputs, not calibrated physical observations.
