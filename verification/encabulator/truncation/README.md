# Positive omitted mass in tracking summaries

RE3 Atlas tests whether the reported sign of omitted mass distinguishes a
complete computation from one that drops a positive branch. Each of ten
cases pairs a zero control with a positive control. The original reports
collided in all ten pairs. The corrected reports distinguish every pair,
and the reported masses agree with the controls to relative tolerance
1e-12. This is a finite regression result, without universal authority.

The five association cases use finite and Gaussian point targets, Gaussian
multisensor targets, finite extent clusters and Gaussian return clusters.
For each, an unrestricted calculation has two positive hypotheses. A
one-hypothesis calculation must report the smaller weight as lost. The
five count cases use a Poisson or compound Poisson law with either zero
intensity or an intensity of 2⁻⁶⁰. Their reference probabilities use
the analytic probability of a nonempty return set. Two cases propagate
the count tail through field marginalization.

For the ranked filters, the unvisited disjoint subtrees in the best-first
queue supply the remaining mass from cached partition sums. Global
truncation adds any generated entries beyond the global limit. The
cluster filters sum omitted entries directly. The count calculations
use Poisson survival probabilities and, for finite extent, a sum over
the first cluster to exceed the count cutoff. The explicit PPP prefix
is bounded by the existing reference term budget. A truncated update
never supports a claim of full enumeration, however small its mass.

## Replay

From the repository root, use a Python environment containing the
runtime dependencies and pytest. Supply the RE3 source at commit
`aeeec0fb397c9024d988d3e2b786302a06c00d27` and an unpacked FFBBP source
directory containing `ffbbp/`. Each output directory must be new.

```sh
python verification/encabulator/truncation/check.py \
  --source "$BEFORE" --re3 "$RE3" --expect original --out "$OUT/before"
python verification/encabulator/truncation/check.py \
  --source "$AFTER" --re3 "$RE3" --expect corrected --out "$OUT/after"
```

The check binds imported Atlas files, reruns the controls and compares
the receipt to the corresponding JSON. The regression module in
`verification/maintenance/tests/test_truncation.py` also covers multiple
global hypotheses, exhaustive small assignment sums, count mixtures,
subnormal tails, quantile cutoffs, and refusal before a huge allocation.
