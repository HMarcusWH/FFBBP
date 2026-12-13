# E3/G three-entity multi-axis numerical demonstration

Contains only the frozen in-model configuration and admitted Gaussian sensor opportunities.
Synthetic oracle entity states are NOT passed into inference or saved here.

Run from research_runtime with:

```bash
python -m ffbbp e3-g-joint-history --model examples/e3_g_three_multiaxis/model.json --epochs-json examples/e3_g_three_multiaxis/epochs.json --particles 250 --path-draws 15 --max-backward-terms 4000 --compare-three-entity-multiaxis --three-multiaxis-order 1 --max-quadrature-terms 1500000 --out /tmp/e3g18_out.json
```

The reference uses complete finite histories but *numerical* Beta Gauss-Jacobi
quadrature, not certified intervals. Model is capped at three birth ordinals,
two physical epochs, two sites, two extents and two discrete field states.
No hard action or real-domain mechanism claim is supported.
