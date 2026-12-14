# DEV58 — current-source N21/N22/N23 numerical chain

DEV58 completes the missing N21/N22 renewal and recomputes N23 against those
renewed premises. It also executes the original D4 enumerator again and compares
**every source-issued factor in the two frozen indexed tapes** with a fresh
current-source calculation. These are finite, source-conditional numerical
results for the existing C06/C08 Q2 cases.

The campaign retains the current `common.py` implementation. It does not restore
an older implementation, edit a historical certificate, replace a source
function, relax a numerical threshold or change an original test body.

## Evidence and executable checks

- [Renewal receipt](evidence/DEV58_CERTIFICATES.json).
- [Derived source, certificates, checker results and observations](evidence/DEV58_CERTIFICATES.zip).
- [All-path factor replay receipt](evidence/DEV58_TAPE_REPLAY.json).
- [Numerical renewal runner and saved-evidence checker](diagnostics/dev58_certificates.py).
- [Full current-source factor comparison](diagnostics/dev58_tape_replay.py).

| Observation | Coverage and result |
| --- | --- |
| Original D4 source execution | Both cases, each with 1,058 first worlds and 1,153,156 second-step paths. Every resulting native field and hexadecimal float record matches the frozen original execution. |
| Current-source factor comparison | All 2,116 parent factors and 2,306,312 child factor records match the sealed tapes. Parent weights, path offsets, category bytes, binary64 child products and ordinal order are compared. The freshly computed factor streams have exactly the original tape digests. |
| N21 fresh production | Reconstructs all indexed masses with exact integers on the source dyadic lattice, then transports the inherited N19/N20 error budget to four event marginals per case. |
| N21 separate checker | Recomputes all 2,306,312 indexed products using `Fraction` arithmetic, independently checking normalization, positive evidence and the eight marginal bounds. |
| N22 fresh production and separate checker | Re-enumerate the source transition order and reconstruct first-live conditional means. Integer and separate rational constructions cover all 2,306,312 path records and four conditional means. |
| N23 fresh production and separate checker | Recompute the issued-to-ideal-Q2-node transport for eight event marginals and four conditional means, now referencing the fresh N21/N22 certificate bindings. |
| Original tests | All 66 unchanged N21/N22/N23 test bodies pass with warnings treated as errors: 24 N21, 25 N22 and 17 N23. |
| Intended rejection controls | All 23 predeclared negative controls reach their intended exception reason or explicit exception translation chain. |

Both saved-evidence checkers pass, and all **16 new integrity tests** pass.
The derived witness ZIP is 99,376 bytes, SHA-256
`2ced5ea31edc82c2d59316c2052ff21baf4f910764a45b8e864fd05a71ca38a0`.

The all-path comparison addresses a specific provenance gap. Merely recomputing
an exact sum from an old tape would not establish that the current source still
emits the tape's individual factors. The comparison calls the current
`transition_row` and `selected_epoch_likelihood` implementations directly for
each original path, checks each rounded product against the next sealed record,
and rejects any missing, extra, reordered or different record. It does not
memoize likelihood calls or substitute an optimized producer.

## What is inherited and what is recomputed

N15–N20 remain the already executed and separately checked DEV57 witnesses.
DEV58 verifies their exact receipt and archive hashes, reconstructs their
permitted source derivations and imports their measured certificate bindings.
It **does not claim to execute those six producers again**. N23 does execute
the inherited N16 checker as part of its established prerequisite validation.

The current campaign performs a fresh original D4 execution, three fresh
producers, three separate arithmetic checks and the complete 66-test campaign.
The additional factor comparison executes separately against the same pinned
current source and numerical profile.

The recomputed N22 certificate is byte-identical to its original mathematical
record: the numeric factors and bounds did not change. This is an observed fresh
execution, not a claim that different certificate bytes establish freshness.
Its new producer/checker source bindings, measured process results and renewed
N21 input are recorded in the DEV58 envelope and derived source files. N21 and
N23 have new certificate digests; the envelope records all three explicitly.

Six N21/N22/N23 producer/checker files receive new derivations in this campaign;
the twelve N15–N20 programs retain their already verified DEV57 derivations.
Changes in a new derivation are
restricted to complete quoted SHA-256 literals identifying measured predecessor
source or evidence objects. AST comparison preserves every other literal,
branch, formula and assertion. The newly produced certificate digest becomes
the next stage's binding. Original source and evidence remain unchanged.

The scope includes all 1,690 existing DEV57 source paths, individually pinned to
their original hashes. New DEV58 modules are recorded by DEV58 integration
separately and do not enter this computation. The renewal envelope records the
staged source map, the source transformations, process return codes and log
digests. The wrapper's own hash is checked before and after each process and
across the whole campaign.

Historical release-ZIP digests and inherited `PRIVATE` classification fields
inside the old mathematical schemas retain their original provenance meanings.
They are not labels for a newly issued release archive. The DEV58 envelope and
measured source/certificate digests identify this new derived campaign.

## Scope of the numerical bounds

These are absolute errors for the named **finite Q2 comparisons**. The values
below are display approximations of exact rational bounds retained in the
certificates, not estimates of continuous quadrature error.

| Frozen case | N21: four event marginals, native to exact issued-node Q2 | N22: two first-live means, native to exact issued-node Q2 | N23: four event marginals, native to ideal inverse-node Q2 |
| --- | ---: | ---: | ---: |
| C06: B1 unavailable and unscheduled | `1.299e-11` | `2.405e-11` | `1.331e-11` |
| C08: B1 shifted by −0.25 | `3.785e-10` | `4.195e-10` | `3.789e-10` |

The table rounds upward for readability. Each N21/N22 entry is the maximum over
that case's named outputs, and each N23 event entry is the maximum over its four
event bounds. N23's separate first-live bounds also include the inherited node
radius and are retained in full in the receipt bundle.

These small arithmetic bounds do not remove the much larger finite-quadrature
bias investigated in DEV56. They do not certify a continuous Beta integral,
continuous-to-atomic total variation, arbitrary observations, larger
populations, a whole joint trajectory posterior, platform-independent
floating-point behavior or scientific calibration. The source model's stated
factorization assumptions remain premises.

## Negative-control integrity

The 23 controls comprise six N21, seven N22 and ten N23 cases. They include
altered native observations, incorrect error budgets, source and index drift,
unsupported claims, missing outputs, false denominator floors, incorrect node
radii and malformed serialization. Valid certificates pass their full positive
arithmetic checks before these controls execute.

Exception monitoring records distinct exception reasons in first-observed order
during the original test calls. A `pytest.raises` pass
alone is insufficient: each selected test must exhibit its predeclared reason.
Source refusal is acceptable only in the tests that deliberately mutate a
source or predecessor. It cannot satisfy a test intended to reject a false
mathematical bound.

The existing duplicate-key parser has one deliberate exception translation:
`N23 duplicate JSON key` is followed by `N23 malformed certificate`. That test
must exhibit exactly this ordered distinct exception-reason chain; repeated
propagation of the same reason is deduplicated. Other distinct extra reasons,
missing reasons or an earlier unrelated refusal are rejected.

Original test identities are joined through their frozen identity hashes. Some
historical ledger display names hide parameter values as `case-001`, etc.; those
display labels are not treated as executable pytest selectors. The raw actual
test identities and the unchanged original test-file hashes are retained.

The first development wrapper stopped after all 66 tests passed because it had
compared the raw parameterized names to those display labels. Its raw outputs
are retained privately. The final evidence comes from a complete rerun of the
corrected wrapper. The first all-path observation is likewise retained
separately; the published observation was rerun with the final bound helper.
No numerical program or original assertion was changed for this correction.

## Reproduction

The measured arithmetic profile is the existing DEV57 profile: CPython 3.13.5,
Linux x86-64, glibc 2.41, MPFR 4.2.2, NumPy 2.3.5, SciPy 1.17.0, pytest 9.0.2
and SkylakeX OpenBLAS with AVX512_SKX. A minimal environment allowlist excludes
inherited credentials, Python overrides and unrelated process configuration.

Full renewal requires the original pinned R6 package solely to recover the
sealed index archive and original native replay record. The package digest and
both recovered object digests must match. No unrelated private object is
extracted, and no source tree is overwritten.

```bash
python -I -B verification/diagnostics/dev58_certificates.py \
  --run --python /path/to/qualified/python \
  --r6 /path/to/FFBBP-Private-Build-R6-2026-12-12.zip \
  --out /external/new-dev58-renewal

python -I -B verification/diagnostics/dev58_tape_replay.py \
  --run --python /path/to/qualified/python \
  --out /external/new-dev58-factor-replay
```

The tape `--run` command stores the complete fresh observation in the requested
external directory before creating its versioned public receipt. If that public
receipt already exists, its publication step refuses replacement; the complete
new external observation is retained. Certificate publication is a separate
`--pack` step and likewise refuses replacing an existing versioned bundle.
Neither publication path overwrites a previously recorded campaign.

The saved-evidence checks use standard-library Python:

```bash
python -I -B verification/diagnostics/dev58_certificates.py --check
python -I -B verification/diagnostics/test_dev58_certificates.py -v
python -I -B verification/diagnostics/dev58_tape_replay.py --check
python -I -B verification/diagnostics/test_dev58_tape_replay.py -v
```

Those commands verify the saved source derivations, receipt bindings, exact
test coverage, intended rejection causes and all-path comparison record. They
explicitly report that they do not execute the numerical calculations again.
The public JUnit copy only normalizes its hostname; any disposable output path
in the public pytest-log display is normalized separately. Private original
digests remain recorded. Native producer/checker logs are retained unchanged.

## Admission boundary

This gives **zero additional passes to the unchanged historical 8,028-identity
ledger**. N21/N22 historical tests already had recovered-input observations;
DEV58 establishes separately traceable current-source numerical counterparts
and completes the previously inherited N23 premises.

The independent constructions are computational checks, not independent
external scientific acceptance. Scientific acceptance, continuous integration
qualification, default-runtime admission and release authorization remain
separate decisions. No claim is promoted from a small numerical error bound
or from the test count.
