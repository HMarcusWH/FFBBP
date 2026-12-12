# B019 eight fixed-slot interacting group research example

Reuses the E4 two-epoch independent categorical sensor opportunities as a
mathematical demonstration, **not** an eight-entity real-world dataset.

From `research_runtime`:

```bash
python -m ffbbp b019-group-smc --model examples/b019_eight_slot/model.json \
 --epochs-json examples/e4_interacting_groups/epochs.json \
 --particles 1500 --seed 20261021 --event-boost 2 --out /tmp/b019-8slots.json
```

No exact enumeration for eight slots is asserted. Inspect ESS and work budgets.
