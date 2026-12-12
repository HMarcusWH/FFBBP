# Three-scan precision · B15 history and the B16 successor

The v2.0.1 paper recorded the **10 October B15 failure**. A later source archive from 11 October contains B16, a different enclosure algorithm for the **same frozen model and prior**. The precommitted 12,000 leaves are a maximum. An enclosure that meets all limits with 5,832 leaves satisfies the numerical budget for that one run.

| Criterion | Frozen maximum | B15 recheck | B16 MPFR-256 |
|---|---:|---:|---:|
| Evidence interval width | 0.001 | 0.8756685738947001 | 0.000695395529784485 |
| First posterior mean width | 1 | 810723.0225320244 | 0.3768879372648194 |
| Second posterior mean width | 1 | 828186.3656176407 | 0.4032864512426971 |
| Third posterior mean width | 1 | 827461.0967512189 | 0.3669229764020439 |
| Integration leaves per run | 12,000 | Qualification absent | 5,832 |

The displayed widths are rounded for reading. The acceptance check subtracts the two original serialized endpoints as exact rational numbers. B15 retains its original disposition. B16 meets the specified finite numerical thresholds under the stated model, proof and implementation assumptions.

## Chain of custody

In the v2.0.1 proofread full release, enter `frozen/FFBBP_v2_0_FINAL_SCOPED_RESEARCH_RELEASE_2026-10-10.zip`, then `FROZEN_PARENT_V20A_ORIGINAL.zip`. Its `receipts/FROZEN_ORIGINAL_RECHECK.json` is preserved byte for byte as `records/precision_b15.json`. Descend one more level into `FROZEN_PARENT_V20_ORIGINAL.zip` for `FROZEN_V198_ACCEPTANCE.json`, preserved as `records/precision_contract.json`. This was separately checked against the contract SHA-256 recorded by B15. Descending through V199B, V199A and the V198 checkpoint also recovered `FROZEN_B15_ORIGINAL.zip` with SHA-256 `76989a94240df4d4a66cdab36397b014f111d4835533f6454918b5022f18e337` as pinned by that contract.

The original B16 parent has SHA-256 `0f46ae9b08073e5535bf4a41900e77d911fb2bc3cba6d314da7d4151557fb751`. Historical records retain this identity. The public ZIP in `source/frozen` has SHA-256 `25dba316c4edeab395cb4d6bacf27468539c95b06da96d8432c2ae0bef1ce391`. It retains the 47 original text files and omits the compiled executable. The verifier checks the public archive digest and the remaining pinned source hashes. The selected model SHA-256 is `7004149342c03dd395ed30a35775576553ff9c091c1f0fedb90e610e9a9aa885`. The prior is outside that model hash. It is tested separately along with the three observed marks and numerical integration support.

## Replay and review

The B16 method sums all 22 physical history types and all seven nonempty target blocks. The zero-detection contribution uses first-hit thinning. The AR(1) transformation preserves the correlation structure. Independent Gaussian innovation coordinates on [−8,8] use 18 bins per axis. The enclosure applies a second-order derivative bound about each cell's conditional centre and a first-order bound for signed moments. An explicit Gaussian tail bound covers the complement of the cube. Positive evidence is required before posterior division.

Both full integrations were executed again. The 48-digit directed Decimal implementation used two workers, and the 256-bit MPFR implementation used a fresh build. Each reproduced its own archived numerical fields exactly after removing elapsed time. The two sets of independently calculated endpoints overlap and differ by less than 1e-17 for evidence and 1e-15 for each posterior mean. Each used the same 5,832-cell partition. The results are in `records/precision_decimal.json`, `records/precision_mpfr.json` and `records/precision.json`.

The local MPFR replay rebuilt the C++ source with g++ 14.2 and libmpfr 4.2.2. The fresh binary matched the archived binary SHA-256. Five symbolic polynomial checks and thirteen independent 160-digit point and Gaussian CDF checks passed. The original 63-value model bridge omitted both entries of `gamma_detection`. The extended bridge compares all 65 values, including the 19 ordered binary64 endpoints, the five prior parameters and both missing detection sensitivities. The added negative tests reject a changed prior or gain, invalid width, missing posterior component, altered tail receipt or incorrect leaf count.

An additional eight-seed comparison at fixed field paths reproduced the original pointwise correspondence with the integrated runtime, its two reference routes and its PMBM implementation. The largest absolute PMBM log discrepancy was below 1.78e-15. The posterior enclosure applies to the frozen B16 integration only. Pointwise agreement is insufficient to transfer it to other inference engines.

## Reproduction

The first command verifies the saved results. The second runs the full source rebuild and both integrations on a host with g++, libmpfr.so.6 version 4.2.2, Python, NumPy, SciPy, SymPy and mpmath. The Decimal route uses two forked workers. Run from the directory containing `source`, `records` and `tests`.

```sh
PYTHONPATH=source python3 source/scripts/advance_precision.py
PYTHONPATH=source python3 source/scripts/advance_precision.py --fresh --output-dir /tmp/b16-replay
PYTHONPATH=source python3 -m unittest discover -s tests -p test_precision.py -v
```

Compiler behavior, library rounding, the link between the algorithm and mathematical inequalities, and the implementation of the probability model remain trusted. Independent peer review, formal implementation proof, measured calibration, causal identification and operational authorization remain outside the scope of this check. The release guard remains `DENY_FULL_RELEASE`.

## Distinguishing the two kinds of evidence

The [saved audit](../records/precision.json) labels its mode `SAVED_RECORDS` and verifies the recorded compiler, MPFR version and executable digest. The [fresh run](../records/precision_fresh.json) labels its mode `FRESH_TWO_BACKENDS`. It compiled with g++ 14.2.0, used MPFR 4.2.2 and reproduced the archive executable SHA-256. Both numerical outputs agree with their respective archived fields after removing elapsed time. The ordinary eight-stage replay checks the saved audit. Use the separate fresh command above to measure another machine.
