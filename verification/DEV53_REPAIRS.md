# Development build 53 · Post-merge repairs

The baseline is [cfbc8f1](https://github.com/HMarcusWH/FFBBP/commit/cfbc8f1d97afbcebbee5d27aaf399d2922f793f0). The package version is `2.0.0.post2.dev53+build20261213`. This change covers public research code. The historical R8 table, the strict guest assertions, the prior journal and the original bounds remain unchanged. Independent acceptances remain at 0 of 74. The release check continues to return `DENY_FULL_RELEASE`.

## Repair plan and checks

| Finding | Change | Regression check |
| --- | --- | --- |
| H1 · Negative-binomial tails | Form the small beta argument directly when the complementary probability loses precision. Refuse unresolved tails. | Closed forms, geometric cases, underflow and 80-digit integration |
| H2 · Narrow Student-t intervals | Integrate the local density with two Gauss–Legendre nodes on short intervals. Keep the existing survival or CDF difference on wider intervals. | Student-t₅ and Cauchy laws, both sides of the mode and the 80-digit reference |
| H3 · Cox moments | Check all principal minors of the represented input and output covariance matrices exactly with rational arithmetic. Dimension is limited to three. | Invalid scalar, asymmetric and indefinite matrices, singular inputs and zero effort |
| H4 · Weight overflow | Scale by the maximum before a potentially overflowing sum and verify the returned mass. | Equal and unequal large weights, subnormal, invalid and multidimensional inputs |
| H5 · Mixed CLI runs | Require new or empty destinations. Preserve the working directory for `--out .` and link `run.json` last. Publish other runs by directory rename. | Both commands in an empty working directory, reuse, symlink refusal, interrupted writes, optional files and concurrent publication |
| M1 · Theorem changes | Skip local let assignments when locating the proof boundary. Treat ambiguous spans conservatively. | Seven strict and two analytical proposition edits, proof edits and a local match |
| M2 · Revision identity | Check the proposed model digest before computing or committing an in-memory correction. | Reject exposure 1 in place of 1.0 with no state change and allow an ordinary revision |
| M3 · Recovery | Initialize a neutral staging branch before fetching the two trusted bundle tips. | Restore with both `accepted` and `analytical` as the Git default |
| M4 · Invalid inputs | Reject malformed model envelopes and invalid timeout types, including booleans. | Structured CLI refusals and positive finite timeout checks |
| L1 · Small variances | Retain the prior moments for an empty model. Accumulate in prior-centered coordinates when the mean would obscure small displacements. | Mean 1 and variance 10⁻³⁴ with no observations and with a constant likelihood |
| L2 · Duplicate work and client warning | Evaluate the joint likelihood once. Install the supported HTTP test client separately after frozen replay. | Count calls, compare joint values and run the 695 cases with warnings treated as errors |
| L3 · Example guides | Supply self-contained commands for the [Gaussian](../runtime/source/examples/e3_gaussian/README.md) and [smoothing](../runtime/source/examples/e3_g_ffbsm_cloud/README.md) fixtures. | Execute all five commands from a clean source directory |

## Numerical evidence

The [reference script](diagnostics/probability_reference.py) independently integrates the Student-t₅ density and the negative-binomial tail at 80 decimal digits. The latter uses dispersion 2, lower count 2 and a Gaussian log-rate of mean zero and variance 10⁻⁶. The reference tail is q²(3 − 2q) for q = μ/(2 + μ). Stable analytic bounds bracket both integrations. The [measured results](evidence/DEV53_NUMERICS.json) give errors on the probability scale.

| General solver input | Previous relative error | New absolute relative error |
| --- | ---: | ---: |
| Count exposure 3 × 10⁻¹⁶ | +119.13% | 8.13 × 10⁻¹⁵ |
| Student-t₅ interval from zero to 10⁻¹⁶ | +46.23% | 4.67 × 10⁻¹⁵ |

The scalar sweep uses 56 small arguments per law. All 112 returned finite estimates. The largest absolute relative error was 7.15 × 10⁻¹⁵. The integrated checks also include two controls at 10⁻⁸. These results apply to the measured inputs only. Agreement across quadrature orders remains a diagnostic. General error certification, model transfer and scientific qualification remain open.

## Owner and replay boundary

The new [bounds](../runtime/records/dev53/bounds.json) preserve every numerical field for the eleven frozen cases. Five source hashes changed. The [six-generation journal](../runtime/records/dev53/runtime_demo.json) has a new owner and receipt chain. Its source digests, estimates, certificate values, final result digest and comparison against the adaptive oracle agree with the original. The [owner checks](diagnostics/test_owner_repairs.py) compare the two records and pin both historical file hashes. The ordinary replay checks the complete new records, including the new bindings.

The [historical replay](diagnostics/replay_dev52.py) reads the exact prior runtime from Git and reproduces both original record digests in isolation. On the local Linux profile, both implementations rejected each other's temporary databases. Both could reopen their own journals with unchanged tokens. Existing journals require the implementation that created them. There is no silent migration. The CLI's Windows empty-directory fallback remains untested.

## Local verification on 13 December 2026

| Selection | Result |
| --- | --- |
| Public runtime | 192 passes across 19 modules, plus 13 runner and eight entry point controls |
| Repair checks | 28 passes across three new modules |
| Expanded pytest run | 695 passes, zero skips and all 695 original identity hashes matched |
| Fresh B16 | Each of MPFR 256 and Decimal 48 recomputed 5,832 cells. The saved output matched the frozen fresh record byte for byte. The historical B15 failure remains. |
| Distribution | The direct wheel and the wheel built through a source distribution had 408 identical members. Installed demo and inference agreed, reuse preserved all prior files, and the installed journal matched the checkout. |
| Proof diagnostics | 33 verifier, 5 archive, 13 declaration review and 11 extension tests passed. Both conflicting default branches restored the original bundle with six captures. No Lean theorem was changed. |

All eight current records, including the local privacy mount, matched exactly. The [local verification record](evidence/DEV53_LOCAL.json) gives hashes, original owner digests and the two cross-version refusal outcomes. The expanded selection already occurs among the R6 passes. The [PR #56 history](PR56_RUNTIME.md) records earlier results. Read the CI results for the exact PR revision to assess the three strict groups, reconciliation and fresh Lean jobs. The local runs above do not count PR #56 guest receipts as a pass on changed source.

## PR verification history

On [20b5ce3](https://github.com/HMarcusWH/FFBBP/commit/20b5ce3bd557f37e22f21d0b3a31621cb828beb1), staging a run with `--out .` failed in an empty working directory on Linux. The follow-up resolved the parent before staging. Tests now cover directory identity, refusal on reuse, symlinks and an interrupted publication with a competing file.

On [0be268f](https://github.com/HMarcusWH/FFBBP/actions/runs/49067089050/job/150932401280), the hosted job passed 192 checks and seven record comparisons. It reported a read-only cgroup mount and then stopped before the historical replay because Git rejected the mounted checkout's ownership. The two history commands now set `safe.directory` for the exact job workspace during each command only. A local reproduction using Git 2.47.3 with different ownership simulated passed both commands, reproduced the historical digests and confirmed Git refused the checkout again outside those commands.

## Repeat the verification

Use a full Git clone with both mathematical histories, the [public runtime environment](../runtime/README.md) and the specified arithmetic profile. Run the following commands from the repository root in that environment. Install the extended client only after the public replay.

```bash
python -I -B runtime/ffbbp_build.py check
python -I -B runtime/ffbbp_build.py test
python -I -B runtime/ffbbp_build.py replay
python -I -B verification/diagnostics/replay_dev52.py
python -I -B verification/diagnostics/programme_paths.py
python -I -B verification/diagnostics/probability_reference.py
python -m pip install --only-binary=:all: -r runtime/requirements-extended.txt
python -m pip check
python -I -B verification/diagnostics/verify_dev53.py --extended
python -I -B verification/diagnostics/test_archive49.py -v
python -I -B verification/diagnostics/test_review50.py -v
bash verification/diagnostics/verify_mathematics.sh
```

A different cgroup mount can cause an exact privacy mismatch. In that case record the mount with `privacy-host` and separately run the seven other stages as specified in the [runtime workflow](../.github/workflows/runtime.yml). Do not claim an exact eight-record match on that host.

## Historical references

The [public reference table](register/PROGRAMME_PUBLIC_PATHS.csv) accounts for all 258 historical paths. The current checkout matches 208 original digests. Seventeen paths have different bytes and 33 are unavailable. Eight of the differences have their exact historical counterpart at the previous public commit. Of 74 tasks, 34 have all matching digests in the current checkout and 42 are traceable when the previous public tree is included. B039, B063, B065 and B066 still have no cited files here. These are availability counts. They grant no acceptance.

The November CSV matched the SHA-256 pinned by the prior programme. All 74 identities agreed on title, historical status, original exit, owner, work packages, dependencies, gates, mathematics and the absence of independent acceptance. The local-only `--crosswalk` option checks those fields. The CSV contains private storage references and remains outside the repository.

Model provenance, independent custody, host qualification, prospective evaluation, distribution rights and owner approval remain outstanding. This development build does not authorize deployment or a final release.
