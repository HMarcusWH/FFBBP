# FFBBP

**Bayesian inference when the origin of an observation is uncertain.**

Two sensors observe what could be the same group. Some entities may be absent, some reports may be clutter and the sensors can share a latent field. FFBBP lets you specify a probability model for those alternatives, infer a distribution over them and inspect how the answer changes when you correct an observation.

[Install](docs/INSTALL.md) · [Worked example](docs/QUICKSTART.md) · [API](docs/API.md) · [Mathematics](docs/specification/README.md) · [Results](verification/dev62/results/README.md) · [Research status](RESEARCH_STATUS.md)

## Reproduce a result

Start at the root of a clean checkout with Bash and CPython 3.12.16 on Linux x86-64. The first run downloads pinned dependencies. The experiment itself uses generated observations and runs on a CPU. See the [installation guide](docs/INSTALL.md) for cloning, offline use and other profiles.

```bash
set -eu
umask 022
work=$(mktemp -d)
python -m venv "$work/env"
source "$work/env/bin/activate"
python -m pip install --only-binary=:all: -r runtime/requirements-replay.txt \
  -r runtime/requirements-build.txt -r runtime/requirements-extended.txt
python -I -B verification/dev61/edition.py --check
python -m pip install --no-build-isolation --no-deps .
python -m pip check
(
  cd "$work"
  ffbbp epoch-demo --epochs 2 --out epoch
  ffbbp epoch-infer --model epoch/model.json --epochs-json epoch/epochs.json \
    --algorithm A --out replay
  diff -rq epoch replay
  python -I -c 'import json; p=json.load(open("replay/posterior.json")); print(p["posterior_states"], round(p["pairwise_group"][0]["p_cogroup_given_both_exist"], 6))'
)
```

Expect an empty diff and **`26 0.389189`**. The first number counts possible current states after two epochs and four sensor opportunities. The second is the posterior probability of a shared group **given that both entities exist**. The probability that both exist *and* share a group is 0.188884. [Derive the two answers](docs/QUICKSTART.md) and check every saved digest.

The example enumerates a finite model in binary64 arithmetic. Its labels are `SOFT_ONLY` and `NOT_INTERVAL_CERTIFIED`. The [finite-history bounds](docs/specification/bounds.md) require additional assumptions about the factors, evidence and retained support.

## Explore the project

| Question | Where to start |
| --- | --- |
| What changes if a sensor reports nothing? | [Model families](docs/MODEL_FAMILIES.md) and [input rules](docs/SOURCE_ADMISSION.md) |
| How do I reconstruct a result after a late correction? | [Architecture](docs/architecture.md), [Python examples](docs/examples/verify.py) and [API](docs/API.md) |
| Which claims follow from proofs? | [Mathematical specification](docs/specification/README.md), [proof map](docs/specification/proof-map.md) and [Lean entry point](FFBBP.lean) |
| What was measured? | [Reproduction guide](docs/REPRODUCE.md), [benchmarks](verification/dev62/results/README.md) and [claim register](verification/dev62/CLAIMS.md) |
| Which obligations are still open? | [Original requirements](verification/dev62/REQUIREMENTS.md), [validation](docs/SCIENTIFIC_VALIDATION.md) and [security profile](docs/SECURITY_PROFILE.md) |
| How did this implementation evolve? | [History and earlier editions](docs/history/README.md) and [changelog](CHANGELOG.md) |

## Scope and citation

DEV62 is a research candidate built around the [verified DEV61 runtime](verification/DEV61_ENGINEERING.md). Use the root package. Earlier code, evidence and historical failures remain available at their recorded paths. Independent scientific acceptance, external calibration and operational authorization remain open.

For a reproducible citation, use [CITATION.cff](CITATION.cff) and include the exact Git revision from `git rev-parse HEAD`. The [paper companion](paper/README.md) identifies the mathematical and numerical sources. See the [candidate contents](release/README.md), [third-party notices](THIRD_PARTY_NOTICES.md) and [publication scope](governance/PUBLICATION_SCOPE.md). The owner has yet to select a project-wide license.

[Browse all documentation](docs/README.md) · [Inspect verification records](verification/dev62/README.md)
