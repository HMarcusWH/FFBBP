# FFBBP

**Bayesian inference for groups, uncertain observations and shared latent fields**

Two cameras report detections. How likely is it that both entities exist and form one group? Some reports might be clutter. An entity might have left, or a sensor might have missed it. FFBBP assigns probabilities to these alternatives and lets you inspect how the answer changes with the evidence.

[User manual](USER_MANUAL.md) · [Install](docs/INSTALL.md) · [First example](docs/QUICKSTART.md) · [Bring your own data](docs/OWN_DATA.md) · [Python API](docs/API.md) · [Read the paper](paper/current/FFBBP.pdf) · [All guides](docs/README.md)

FFBBP stands for **Field-Flocking Bandit Birds Problem**. The research software includes finite reference models, sampling methods, and tools for studying how much probability is lost when an algorithm discards possible histories. You supply an observation model and measurements. The first example uses synthetic reports and runs on a CPU.

**Start with the [user manual](USER_MANUAL.md)** to run a synthetic experiment, adapt your own measurements or replay a correction. For the science, read [the revised paper](paper/current/FFBBP.pdf) and [reproduce its four figures](paper/current/README.md). The [original preprint](paper/FFBBP_2_0_MASTER_PAPER.pdf) predates the [mathematical corrections](docs/audit/README.md).

## Try the two-camera example

From a clean checkout, run this block in Bash at the repository root. The tested environment is **Linux x86-64 with CPython 3.12.16**. Installation downloads pinned packages. The experiment needs no camera, dataset, model weights or Lean installation. [Start here for cloning, environment setup or offline use](docs/INSTALL.md).

```bash
set -eu
umask 022
work=$(mktemp -d)
python -m venv "$work/env"
source "$work/env/bin/activate"
python -m pip install --only-binary=:all: -r runtime/requirements-replay.txt \
  -r runtime/requirements-build.txt -r runtime/requirements-extended.txt
python -I -B verification/maintenance/ffbbp_maintenance.py --check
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

The comparison should print no differences. The last line should be **`26 0.389189`**. The model has 26 possible current states after two observation times. The probability that the two entities form one group **given that both exist** is 38.9%. The probability that both exist *and* form one group is 18.9%.

[Inspect the four output files](docs/QUICKSTART.md) to see how those probabilities relate. This example enumerates the finite model in binary64 arithmetic. Its output carries no interval certificate or real-world calibration.

## Change one report

What if the second camera returned an empty list? The answer depends on what that list means.

| Second report from camera B | Probability that both entities exist |
|---|---:|
| One detection marked category zero | 48.5% |
| Camera active, no detections | 29.1% |
| Camera inactive | 54.2% |

An active camera that sees nothing provides evidence. A switched-off camera contributes none. Unknown availability causes the program to refuse the update. [Run all four cases in Python](docs/OWN_DATA.md), then map your own observations to the [input fields](docs/OWN_DATA.md#map-a-record-to-an-opportunity).

## Check the installed system

After installation, run `python -I -B docs/examples/calibration.py` from the repository root. The [short S3 and S4 examples](USER_MANUAL.md#calibration-holdouts) reserve the last one and two observations respectively. Their held-out log scores round to −4.058349 and −7.678055.

The [offline end-to-end suite](verification/dev62/end_to_end/README.md) rebuilds the wheel and exercises all 49 `ffbbp` commands and seven `ffbbp-journal` commands. It compares a restarted local service, a late correction and a restored snapshot with fresh batch inference. The [verification summary](verification/dev62/end_to_end/receipts/summary.json) and [command list](verification/dev62/end_to_end/receipts/commands.csv) record the synthetic checks and their scope.

## Where to go next

| I want to… | Start here |
|---|---|
| Choose a model or correct a report | [Model families](docs/MODEL_FAMILIES.md) · [Observation rules](docs/SOURCE_ADMISSION.md) · [API](docs/API.md) |
| Understand the inference algorithms | [Architecture](docs/architecture.md) · [Mathematical specification](docs/specification/README.md) |
| Reproduce a paper result | [Paper and citation](paper/README.md) · [Current calculations](paper/current/README.md) · [Reproduction guide](docs/REPRODUCE.md) |
| Check a claim or a proof | [Claim register](verification/dev62/CLAIMS.md) · [Proof map](docs/specification/proof-map.md) · [Open requirements](verification/dev62/REQUIREMENTS.md) |
| Reproduce the numerical audit | [Encabulator checks](verification/encabulator/README.md) · [Maintained test profiles](verification/maintained/README.md) |
| Find earlier work | [Research history](docs/history/README.md) · [Changelog](CHANGELOG.md) |

## Scope and citation

DEV62 is a research edition built around the [DEV61 runtime](verification/DEV61_ENGINEERING.md). Install the root package. [Historical research status](RESEARCH_STATUS.md) describes the evidence, missing external studies and independent decisions that remain open.

Cite the [preprint](paper/README.md#citation) for the mathematics. For software, use [CITATION.cff](CITATION.cff) and include the revision from `git rev-parse HEAD`. Existing rights are reserved. This edition adds no project-wide license. See [publication scope](governance/PUBLICATION_SCOPE.md), [dependency notices](THIRD_PARTY_NOTICES.md) and [corrected software candidate](release/current/README.md).
