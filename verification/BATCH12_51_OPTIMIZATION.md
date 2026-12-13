# Batch 12.51 · Sampling arithmetic proof experiment

[SamplingArithmetic.lean](../FFBBP/Foundations/SamplingArithmetic.lean) contains long proofs that expand both sides of polynomial identities into a common normal form. The [candidate generator](diagnostics/optimize51.py) replaces ten proof bodies in memory. All 13 public statements, the private helper and the import remain byte-identical. The current strict library continues to build the accepted source.

The candidate reuses [constructive arithmetic](../FFBBP/Foundations/FiniteArithmetic.lean). For example, the variance update groups two squared factors with `mulFour` and then applies `firstStepCollect` with the product of the two weights. The sum-of-variances proof collects the two error terms with `addFour` and uses `squareSum` for the remaining terms. This avoids reordering each product in a fully expanded expression.

| Source measurement | Accepted | Candidate |
| --- | ---: | ---: |
| Bytes before adding diagnostic commands | 75,895 | 7,947 |
| Lines | 405 | 160 |
| Public statements | 13 | 13 |

The 89.5% source-size reduction measures the text of this module only. Compilation time and kernel proof-term size are distinct measurements.

## Reproduce

From the repository root in a full clone, run the static checks and inspect the candidate in a fresh temporary directory outside the clone.

```bash
out="$(mktemp -d)"
script=verification/diagnostics/optimize51.py
python3 -I -B "$script"
python3 -I -B "$script" --source > "$out/SamplingArithmetic.lean"
```

The expected candidate SHA-256 is `94ef703f84e9b25d8d40856c27aac7041a311d21687000521a92cd6db438816f`. Static checks compare the source to the strict Git pin, check all declaration headers and report `native: null`.

With the pinned compiler and packages, build the library and run the paired comparison.

```bash
lake build FFBBP
python3 -I -B "$script" --lean > "$out/sampling51.json"
```

Each of four pairs runs the two modules in separate Lean processes with the same imported library. The order alternates. The generator writes both files under isolated temporary roots, appends the same 13 axiom probes and requires the complete output of every invocation to match the original ordered empty-axiom reports. Any warning, failure or changed output fails this comparison.

Elapsed times include `lake env`, compiler startup, loading imports, checking the module and printing the reports. The JSON retains each pair, the two medians and one minus the ratio of candidate to original median. A negative value means the candidate took longer. Hosted runner measurements can vary. A successful experiment supplies evidence for a later [reviewed baseline proposal](BATCH12_50_REVIEW.md). The generator makes no change to the accepted tree.

## Hosted measurements on 12 December 2026

| Lean bootstrap job | Accepted median | Candidate median | Reduction |
| --- | ---: | ---: | ---: |
| [PR #55](https://github.com/HMarcusWH/FFBBP/actions/runs/49019640726/job/150777918923) | 2.778 s | 1.395 s | 49.8% |
| [Merged main](https://github.com/HMarcusWH/FFBBP/actions/runs/49026457745/job/150800005760) | 1.842 s | 1.101 s | 40.2% |

Each row compares four invocations per version within that job. Reductions use the unrounded medians. Both runs retained the same 13 ordered empty-axiom reports. These timings apply only to the isolated module and include compiler startup. The repository still builds the original module.
