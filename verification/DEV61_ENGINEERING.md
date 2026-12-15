# DEV61 research runtime

Install this edition from the repository root. The build verifies the [source manifest](dev61/source.json), materializes the runtime in a temporary directory, and delegates to the pinned build backend. The historical runtime and the DEV60 package have their own identities. Building from their subdirectories reproduces earlier editions.

## Reproduce the build

Use CPython 3.12.16 on Linux x86-64. The [engineering workflow](../.github/workflows/dev61.yml) lists the numerical settings and the commands for comparing builds, validating the software bill of materials, and installing again from downloaded wheels with the index disabled.

```bash
work=$(mktemp -d)
python -m venv "$work/env"
source "$work/env/bin/activate"
python -m pip install --only-binary=:all: -r runtime/requirements-replay.txt -r runtime/requirements-build.txt -r runtime/requirements-extended.txt
python -I -B verification/dev61/edition.py --check
python -m pip install --no-build-isolation --no-deps .
python -m pip check
ffbbp --help
python -I -B verification/dev61/tests/test_tails.py -v
python -I -B verification/dev61/tests/test_posterior.py -v
FFBBP_DEV61_SOURCE=$(python -I -c "import sysconfig;print(sysconfig.get_paths()['purelib'])") python -I -B verification/dev61/tests/test_bounds.py -v
```

The distribution has version `2.0.0.post2.dev61+build20261215`. Its three additional modules implement the censored Poisson count factor, replay of the finite joint posterior and finite smoothing with a joint acquisition clock. The [P2 R4 references](dev61/p2/README.md) run separately from the package.

## What the tests establish

| Area | Evidence and limits |
|---|---|
| Small count tails | The runtime uses a positive series up to rate one and a complement above it. A separate decimal computation checks the evidence. The seed 5 regression retains all 10,000 coordinates at exposure 10⁻¹⁶. Unresolved binary64 masses must refuse before a journal write. |
| Rational evidence | The two P2 solvers keep their exact rational results. The display logarithm handles positive evidence down to the 10⁻⁴⁰⁰ regression case. Zero remains inadmissible. |
| Joint inference | [Posterior reconstruction](dev61/runtime/ffbbp/dev61_posterior.py) checks complete two-epoch paths, origins and conditional Gaussian moments at the pinned revision. Historical replay requires both the current token and a committed prefix. A new source edition rejects obsolete journal receipts. A repeated commit checks every field of the stored receipt against the recomputed result inside the write transaction. |
| Association | [Finite-history bounds](dev61/BOUNDS.md) apply to the supplied discrete law and uncertainty boxes. The two truncation estimates concern association choices and retained trajectories. Neither establishes an unrestricted continuous-state guarantee. |
| Historical comparisons | [Numerical verification](dev61/certificates/README.md) reissues seven arithmetic certificates and checks all 52 refusal reasons. [Archive verification](dev61/archives/README.md) keeps the four other source comparisons on their respective owners. [Native checks](dev61/native/README.md) distinguish missing prerequisites, archive evidence and an actual native execution. |
| Derived inputs | [Reporting and dispatch](dev61/successors.py) derive six replacement commitments from the original contracts and verified edition. Only temporary copies use those commitments. [Journal replay](dev61/journals.py) regenerates three synthetic event chains and verifies their archived trace digests before checking fresh P0 bindings. The local job includes 34 N30 tests. The host job checks the N32 and N33 worker campaigns. |

## Keep outcomes in their original contexts

The source sweep runs for each pull request to main. It exercises the historical public tree. The DEV61 workflow separately runs consumer tests and installed-package checks. The [Linux replay](dev61/host.py) uses the unchanged ten public test identities on the dedicated Ubuntu job and one legacy refusal case inside the Python container. It checks imports against the staged DEV61 source and rejects skips. The refusal test requires a container with a nondelegated cgroup mount. No positive enforcement or independent host qualification follows from this test.

For reproducible Linux comparisons, use `umask 022` inside a private work directory. A restrictive process mask changes the permissions of deliberately public test fixtures and can change wheel metadata even when all member payloads match.

Use the commands below to recreate the accounting between two full sweeps in a private environment that has the original inputs. Use new external directories for every run. The two public sweeps can return 2 for incomplete collection, and the restored runners can return 1 for retained failures or skips. Inspect raw outcomes before interpreting the census.

```bash
python -I -B verification/dev61/edition.py --stage "$work/source"
python -I -B verification/diagnostics/dev54_regression.py --run --timeout 1200 --out "$work/public"
python -I -B verification/diagnostics/dev54_custody.py --out "$work/custody"
python -I -B verification/diagnostics/dev59_replay.py --r6 "$R6" --native "$NATIVE" --out "$work/restored"
python -I -B verification/diagnostics/dev54_regression.py --run --timeout 1200 --source "$work/source" --out "$work/sweep"
python -I -B verification/dev61/restored.py --custody --out "$work/candidate-custody"
python -I -B verification/dev61/restored.py --r6 "$R6" --native "$NATIVE" --out "$work/candidate-restored"
python -I -B verification/dev61/census.py --baseline "$work" --staged-public "$work/sweep" --staged-overlay "$work/candidate-restored" --staged-custody "$work/candidate-custody" --out "$work/comparison"
python -I -B verification/dev61/audit.py --out "$work/programme.json"
```

The census records shifts for the same frozen identity and profile. A separate justified replay earns no retroactive historical pass. The programme audit preserves 74 open requirements and 370 subtasks. Native environment availability, rights to redistribute assets, independent scientific review and operational authorization require separate evidence. No release is authorized.
