# Exact S7 observable laws

Two one-state binary hidden Markov models expose an incorrect equality decision in [the earlier edition](https://github.com/HMarcusWH/FFBBP/tree/c36c5878ac6a324687e8a23354fea3ba6687d775). Give both an integer prior and transition of one. Let their probabilities of observing a one be `1/2` and `1/2 + 2^-60`. The probabilities of a zero then differ by exactly `2^-60`. The old direct constructor verified the coefficients as fractions but retained the integers. The first pivot used floating-point division and discarded this difference. The algorithm reported equality at all finite horizons.

[The RE2 problem](tiny-gap.problem.json) and [the independently checkable proof](tiny-gap.proof.json) have a rank-two row space. Its second basis row is the zero-symbol witness. Its row sum is `1/1152921504606846976`. The corrected calculation gives the same witness and exact difference. The old and corrected runs agree on the other 18 comparisons.

## Reproduce

Use the pinned [RE2 discovery companion](https://github.com/HMarcusWH/Riemann-Encabulator-2/tree/d5c6fc410671c50657682a88e606fdebc527e5db/companions/discovery) and [RE3 atlas](https://github.com/HMarcusWH/Riemann-Encabulator-3/tree/aeeec0fb397c9024d988d3e2b786302a06c00d27/v3/atlas). Set `RE2` and `RE3` to those checkout roots, and `SOURCE` to the freshly staged FFBBP tree containing the `ffbbp` package. The runner hashes the exact tool files it uses. No third-party source is embedded.

```bash
work=$(mktemp -d)
here=verification/encabulator/hmm
python -I -B "$here/check.py" --re2 "$RE2" --re3 "$RE3" --source "$SOURCE" --out "$work/corrected"
python -I -B "$RE2/companions/discovery/verify.py" "$here/tiny-gap.problem.json" "$here/tiny-gap.proof.json"
```

For the negative control use `--expect original` with the staged source at `c36c587` and a separate output directory. [The runner](check.py) requires the earlier error to reproduce in that mode. The full report's SHA-256 must equal `23b27ac711253e5f3591e1193d153e7b158e57ab040b789ea0609dde81a1bba5`. The corrected report must match [expected.json](expected.json) byte for byte. Timings appear separately on stdout. They measure wall time after imports, including isolated Python startup for each RE2 invocation.

## What the proof checks

For each symbol, multiply the signed pair of prior rows by a block-diagonal matrix. Its blocks are the conditional emission diagonal followed by the corresponding stochastic transition. The final row sum equals the difference between the two word probabilities because each transition preserves total mass.

The RE2 companion allows six operators. Exact elimination selects a spanning subset of the original matrices. The independent RE2 verifier checks each quotient, including the origin of each basis row. The FFBBP adapter then checks that the original signed prior lies in the span, every basis row stays in the span under **every original symbol**, and explicit hidden-history summation reproduces each gap. If all row sums vanish, closure proves equality for every finite word on the declared alphabet.

* Ordinary reports alone have 9 symbols, 2 operator generators and rank 2. They cannot distinguish the two specified synthetic mechanisms at any finite horizon.
* Adding both probes gives 81 symbols, 4 generators and rank 4. A single event with both reports unavailable and both probes zero has probability `5/16` versus `1/4`. Its gap is `1/16`. The total variation (TV) for all four channels active is `3/16`.
* Of the 16 repeated fixed masks, the four without probes preserve equality. Either probe alone first distinguishes the mechanisms at two epochs. The other ten masks distinguish them at one epoch.

## What a mask summary loses

Write mask bits in the order `Y1 Y2 Z1 Z2` with 1 for an active channel. A measurement and probe on the same entity (`1010`) give TV `1/16`. Changing only the probe to the other entity (`1001`) doubles TV to `1/8`. Neither the total number of active channels nor separate counts of reports and probes capture this distinction.

The [RE3 audit](https://github.com/HMarcusWH/Riemann-Encabulator-3/blob/aeeec0fb397c9024d988d3e2b786302a06c00d27/v3/atlas/audit.py) groups schedules by candidate keys and tests whether TV is constant in each group. Each entry below gives conflicting groups divided by all groups. The paired key also includes the count of entities with both channels active.

| Epochs | Schedules | Binary words | Active count | Separate counts | Paired in time order | Paired, sorted |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 16 | 81 | 2/5 | 1/9 | 0/10 | 0/10 |
| 2 | 256 | 6,561 | 19/25 | 15/81 | 0/100 | 0/55 |
| 3 | 4,096 | 531,441 | 112/125 | 213/729 | 0/1,000 | 190/220 |

Integer matrix products enumerate every word. Both laws must normalize separately for every externally fixed mask schedule. The FFBBP forward calculation independently checks all one- and two-epoch TV values. The third epoch exposes a timing effect. Two adjacent observations of the same single probe (`0000/0001/0001`) give TV `3/40`. Spacing them one epoch apart (`0001/0000/0001`) gives `9/200`. The empty epoch still advances physical time.

The all-horizon argument for the ordered key comes from symmetry. The checker verifies all 256 ordered mask pairs and all 324 state-conditional emission entries. Equal paired keys identify exactly simultaneous entity swaps or identity. In each world and each latent state, swapping both labels preserves conditional emission mass. Applying the required permutation at each epoch gives a bijection of words preserving both likelihoods and hence TV. This conclusion concerns these two symmetric synthetic laws under fixed schedules. It confers no conclusion about real sensors, general HMMs or S5.

## Optional complete-history cross-check

Run [trace_controls.py](trace_controls.py) on the corrected stage. It compares its output with [trace-coverage.json](trace-coverage.json) and needs neither Encabulator checkout.

```bash
python -I -B verification/encabulator/hmm/trace_controls.py --source "$SOURCE"
```

For each of 36 two-state laws, a separate oracle enumerates hidden paths for all 39 nonempty words through length three over the alphabet `None, 0, 1`. Every one of the 1,404 probabilities agrees with the forward algorithm. Among 666 unordered pairs including self-comparisons, 496 first differ at one epoch and 99 at two. The remaining 71 agree at every finite horizon.

Three epochs suffice for this comparison because the joint signed row space has dimension at most four. The empty word gives an initial span of rank one. If adding another epoch produces no new directions, every symbol preserves the span. Otherwise rank increases by at least one, up to four. By length three, zero output on every tested row therefore implies zero output on all words.

Two further controls test the extreme cases.

* A switching bit observed without noise and a fixed bit read with error agree through two epochs. Their probabilities of `0, None, 0` differ at three epochs, `17/64` versus `5/16`. These two laws add 78 complete-history checks outside the grid.
* A deterministic chain emits its first pulse at epoch 12. Eleven unavailable epochs followed by zero separate it from a constant zero signal. The initial row and eleven shifted rows are independent. The reported rank just before the distinguishing row is 12. The previous report included the distinguishing row and gave 13, with the same probabilities and decision.
