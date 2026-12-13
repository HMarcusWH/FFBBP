# DEV57 — renewed numerical witnesses and intended refusal controls

Seven finite numerical witness producers and their separate arithmetic checkers
completed against the current runtime in a **new, derived qualification tree**.
All **175 unchanged test bodies passed with warnings treated as errors**. Those
include counterparts of all **35** historical owner refusals and all **50**
expected-error cases whose DEV56 passes had been intercepted by an earlier
`common.py` source refusal. Each of the 50 now reached its separately declared
intended rejection reason, after the corresponding valid certificate had passed
its complete arithmetic check.

The [receipt](evidence/DEV57_CERTIFICATES.json),
[derived witness bundle](evidence/DEV57_CERTIFICATES.zip), and
[reproducer/checker](diagnostics/dev57_certificates.py) retain the exact binding,
observations and scope. This is a new counterpart campaign. It gives **zero
additional passes to the unchanged historical 8,028-identity ledger**.

## What was reissued

| Witness | Fresh production and separate recomputation |
| --- | --- |
| N15 target return rates | All 320 field/site/extent/sensor/weight combinations; a separate rational exponential construction and 320 directed MPFR cross-checks. |
| N16 inverse Beta nodes | Four birth and 16 survivor scalar nodes; MPFR production and separate rational CDF checks, retaining parent-shape propagation and the exact `1/10^14` radius. |
| N17 Beta density and Poisson | 20 source Beta log-density outputs and three Poisson probabilities; rational logarithm, Beta integral and exponential checks separate from the MPFR producer. The Beta density probes are not represented as finite-filter transition evaluations. |
| N18 population rows | 23 initial/structural parent rows and 89 outcomes; a separate structural enumeration and rational positive exponential series. Source probability mass defects remain visible. |
| N19 transition arithmetic | 89 group rows, 5,030 spatial configurations, 19,390 spatial probabilities and 2,059 exact exponential arguments; the finite transition error budget was recomputed. |
| N20 emission arithmetic | All 26,470 signatures in the three prescribed Cartesian support supersets, plus 15 Gaussian components; MPFR production and a separate integer/rational recomputation. |
| N23 conditional node transport | Two cases, eight event marginals and four conditional means; separate rational sensitivity derivations. **The historical N21/N22 premises remain unchanged and were not renewed by this campaign.** |

The finite cases, original test assertions, numerical thresholds, mathematical
program bodies and unsupported-claim flags are unchanged. There is no new
continuous-law error theorem, general floating-point implementation theorem,
whole-posterior qualification, independent scientific acceptance or release
authorization. “Separate arithmetic checker” describes different computational
constructions; it does not mean an independent external reviewer has accepted
the claims.

## How the source change is handled

The historical `common.py` digest is
`743bb3c251324041042b3d057fade5d1685fd98066322a988e3b8401829fda84`.
The current digest is
`41ab8395e307f9fc8516688d7aec99e1bf6408ba168b0f1656c43d08780988f3`.
Its overflow-safe normalization and stricter timeout validation remain in use.
The campaign copies the current source to an unused external directory. It does
not replace `common.py`, patch an imported module, modify a historical fixture,
or alter the production tree.

The seven producer/checker pairs contain explicit predecessor source and
certificate digests. The DEV57 derivation changes only whole quoted SHA-256
literal values that have an already measured predecessor replacement. A Python
AST comparison verifies that every other literal, operation, branch, assertion
and mathematical formula is identical. The predecessor certificate is then
**recomputed**, and its new digest becomes an input to the next stage. Every
producer and checker executes in its own fresh process.

The 14 derived source files, seven new certificates, seven checker results,
required persisted review fixtures, normalized JUnit and exception observations
are retained in the versioned bundle. The production files and original
certificates remain in `runtime/source` unchanged. The inherited certificate
schemas describe mathematical record types; the DEV57 envelope supplies the
revision identity. Legacy archive-digest and date fields preserve historical
algorithm provenance. They do not identify newly created archives or substitute
for the measured DEV57 source/certificate bindings.

The source inventory used by the campaign is
`8eaf93484a791bf4f91ee2bf7c092dc1376213797fc98c97a24afa42ac828be0`.
Its only differences from DEV56 are the separately documented N31 process test
and U08C duplicate-archive warning test. The complete production source inventory
and the derived tree were checked unchanged after the controls.

## Intended rejection evidence

The original test modules are copied without edits. Python exception monitoring
records `Refusal` messages during each active test call. The qualification runner
requires the exact 175 ordered selectors and compares the 50 flagged selectors
against a predeclared cause map, written from the original mutations and the
checks they must reach. A successful `pytest.raises(Refusal)` alone is
insufficient. Missing causes, multiple distinct causes and earlier source-lock
refusals fail the new check.

| Family | Previously intercepted controls | Examples of the now observed intended checks |
| --- | ---: | --- |
| N15 | 6 | Missing/duplicate rate combinations, false numerical error, unsupported claim. |
| N16 | 14 | Node identity, shape rectangle, CDF margin, radius, case identity and support completeness. |
| N17 | 4 | Error threshold, source Beta value, Poisson rate and missing rows. |
| N18 | 9 | Missing parent/branch, Gibbs denominator, source probability and concealed mass defect. |
| N19 | 9 | Field/extent/group values, spatial interval, support and uniform error. |
| N20 | 2 | Substituted source manifest and missing emission case. |
| N23 | 6 | Conditional evidence floor, node radius, target coverage, observation identity and transported bound. |
| **Total** | **50** | Every exact selector and observed message is retained in the receipt. |

The N19 spatial-interval check includes a fixed cause prefix followed by its
specific numeric diagnostics. All other expected causes require exact message
equality. Six integrity tests additionally demonstrate refusal of wrong source
causes, missing or ambiguous observations, non-digest edits and changes to
mathematical program bodies.

## Reproduction

The measured arithmetic profile is Linux x86-64, CPython 3.13.5, glibc 2.41,
MPFR 4.2.2, NumPy 2.3.5, SciPy 1.17.0, pytest 9.0.2, AVX512_SKX and SkylakeX
OpenBLAS for NumPy and SciPy. A minimal environment allowlist excludes inherited
credentials and unrelated process configuration. Output must be a new directory
outside the repository.

```bash
python -I -B verification/diagnostics/dev57_certificates.py \
  --run --python /path/to/qualified/python \
  --out /external/new-dev57-certificate-run
```

The full command executes all seven producers, all seven arithmetic checkers
and the 175-test counterpart campaign. It saves raw local receipts and refuses
unsupported source drift, altered inventory, collection drift, wrong refusal
reasons, failures or skips. The observed counterpart campaign took 50.56 seconds;
this timing describes one local test execution, not a performance qualification.

The public integrity path needs only standard-library Python:

```bash
python -I -B verification/diagnostics/dev57_certificates.py --check
python -I -B verification/diagnostics/test_dev57_certificates.py -v
```

This mode checks the recorded source and artifact hashes, reconstructs all
permitted source derivations, joins every certificate to its checker result,
verifies the exact JUnit identities and validates every intended refusal. It
**does not rerun the numerical computations** and reports that fact explicitly.
The original private JUnit/log digests are retained; the public JUnit copy only
normalizes the machine hostname.

Bundle SHA-256:
`d14ebe56b4fb427194bfbe53f89fae64dee12f6ecfd5e7258a19fc13edae7122`.

## Remaining boundary

The original owner-bound tests still refer to their original source and
certificates. Their historical ledger entries are not relabeled as passing on
the production checkout. DEV57 supplies separately traceable current-source
counterparts and resolves the intended-error observation gap within this finite
campaign. N23's historical N21/N22 numerical/indexed-path premises, general
continuous numerical certification, external reproduction and independent
acceptance remain separate obligations.
