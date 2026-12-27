# D24 history and finite-extent checks

The [earlier census](../../paper/current/README.md#what-happened-to-the-remaining-cases) recorded 394 history regressions. One compared the D24BH source graph with an old file digest. The other 393 encountered source or evidence locks downstream. [history.py](history.py) prepares all 1,364 tests in the 28 D24BH through D24BT modules and 100 tests in five related witness modules. This includes 43 checks that required missing inputs. The phase 3 assertion checks the new owner digest in the disposable stage. All numerical and refusal assertions run. The integration suite uses the same D24BN witnesses.

## Reissue and independent review

Run from the repository root in the public maintenance environment with the Haswell/AVX2 profile.

```bash
python -I -B verification/maintained/history.py --verify
```

The command creates a disposable copy of the [locked maintenance edition](../maintenance/source.json). It verifies the complete source inventory before work and the exact expected inventory afterward. The JSON result contains 73 updated file digests, 22 regenerated output digests and 28 rejection causes. The digest lists overlap where the certificate itself contains a source commitment.

The preparation verifies the three changed inputs in the maintenance manifest. It rebuilds the function graph directly from the finite-extent, variable-group and continuous-influence sources. All owners, edges, claim flags and scopes must agree with the archived graph. The reviewed graph digest also binds the new locations and text hashes.

The [ordered projection](d24-pins.json) identifies 72 additional files. Each row specifies a path, an exact number of quoted SHA-256 substitutions and the resulting digest. The runner requires the archived bytes before substitution and compares Python syntax trees with only digest literals masked. The [runtime check](run.py) permits exactly the reviewed post-projection digests for the 19 affected producers. The earlier D24AQ pointwise study runs in a separate copy with two updated source hashes in the witness and its reviewer. Its 40 samples stay unchanged.

The regeneration step deletes the candidate outputs before executing the corrected producers. Each arithmetic reviewer runs in a fresh interpreter. Every byte must match the independent expectation, including numerical bounds, source observations, native probes and scope limits. The module sweep uses the expected files separately.

| Stage | What the review covers |
| --- | --- |
| D24BH | Rebuild all 11 function records. Validation moved outside the cached population kernel. The conditional population calculation and both zero-birth numerical results remain unchanged. |
| D24BI | The reviewer assembles 16 late-birth pointwise densities per case in a different order with rational intervals. |
| D24BJ | The reviewer checks survivor paths and the separate nine-origin synthetic two-return experiment. |
| D24BM | The reviewer recomputes 32 local binary64 path discrepancies and checks 12 exponential probes per case. The scoped summary matches R6. |
| D24BN | The reviewer checks original and synthetic conditionals on 16 worlds per case and verifies 48 and 42 recorded logarithmic probes. C06 precedes C08 to reproduce the issued cache context. |

[The rejection controls](history_controls.py) first require valid inputs to succeed. They then change a source file, parent, certificate, density, error bound, probe set or claim in isolation. Each of C06 and C08 must produce 14 specific exception types and messages. A stale digest cannot satisfy an arithmetic or scope check. The BP and BQ gates retain `NUMERIC_INCONCLUSIVE` for the native history calculation. The results preserve the original conditional scope and confer no operating authority.

## Direct likelihood tests

The graph covers the Gaussian density function. [The 38 additional tests](test_extent.py) exercise `_admit`, `likelihood_a` and `likelihood_b` directly. One state, two sensors and two epochs give three possible life histories. For birth intensity 2, survival probability `s`, active return rates `3r` then `2r`, and `q(x) = exp(-x)`, their combined positive intensity is

```text
2 ((1-s) (1-q(3r)) + s (1-q(5r)) + (1-q(2r)))
```

The tests compute this expression at 80 decimal digits. A single centered mark at the second epoch contributes a target block of weight `4r (s q(5r) + q(2r)) / sqrt(2π)`. Each algorithm must match the analytic block, intensity and log evidence. With `r = 2⁻⁶⁰` the binary64 no-return probability rounds to one, yet the hit probability remains positive. Zero absolute tolerance on these quantities keeps this distinction observable. Separate tests exercise unavailability, unknown availability and a duplicated source.

All 38 passed on the corrected copy. As a sensitivity check, substituting only the archived finite-extent file in a second disposable copy failed the three admission checks and all 12 rare-event likelihood cases.

## Missing witnesses and R6 comparison

The runner generates the AU certificates and reviews for AV, the AZ, BA and BD synthetic witnesses, and both missing BP and BQ gates. Each output must match an exact digest. The historical independent reviewers and mutation tests run on those inputs.

The optional [read-only archive comparison](history_compare.py) verified 33 reference hashes against the original R6 archive. To repeat it with a local copy, run

```bash
python -I -B verification/maintained/history_compare.py "$R6_ZIP"
```

D24BA reproduced the R6 bytes on SkylakeX. The Haswell result differed at 29 posterior means and one covariance across the 27 scenarios and six revisions, by one or two binary64 steps. The comparison checks the structure, field types, unchanged inputs and signed differences. CI pins the exact Haswell bytes and uses the original independent reviewer. No private archive is needed for the maintained runs.
