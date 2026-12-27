# FFBBP user manual

[Home](README.md) · [Research paper](paper/current/FFBBP.pdf) · [Python API](docs/API.md) · [Specification](docs/specification/README.md) · [Command reference](#command-reference)

FFBBP estimates probabilities under a model of how objects move, form groups and produce observations. A detection might come from an object or from clutter. Several instruments might see the same object. The first exercise uses two cameras and two possible objects. You will answer three questions, change one observation and check the result using a second algorithm.

**What you need.** For the exercises, use a CPU, a complete Git checkout, Linux x86-64, Bash and CPython 3.12.16 with `venv`. Installation uses the package index. The tutorials use synthetic files already in the repository. You can follow them without a camera, external data, model weights, a running service or Lean.

| I want to… | Go to |
|---|---|
| Get the package running | [Install](#installation) → [Two cameras](#two-cameras) |
| Use my own observations | [Choose a model](#choosing-an-observation-model) → [Categorical data](#categorical-data) or [CSV calibration](#calibrated-csv) |
| Score a short calibration sequence | [Calibration holdouts](#calibration-holdouts) |
| Work in a Python process | [Python filter](#using-python) → [Corrections](#revisions-and-durable-replay) |
| Choose an inference method | [Compare methods](#comparing-calculations) → [Read uncertainty](#what-a-result-warrants) |
| Check a claim in the paper | [Reproduction](#reproducing-the-article) → [Results and limitations](paper/current/README.md) |
| Investigate an error | [Troubleshooting](#troubleshooting) → [All 49 commands](#command-reference) |

## Installation

Clone [the repository](https://github.com/HMarcusWH/FFBBP) with Git and enter its top-level directory. The [installation guide](docs/INSTALL.md) gives the clone command, platform assumptions and the offline procedure. Use the directory containing `pyproject.toml`, `paper` and `verification`. Run the Bash blocks in this manual in order in the same shell. Each experiment has its own output location.

```bash
set -euo pipefail
umask 022
git rev-parse HEAD
python --version
work=$(mktemp -d)
python -m venv "$work/env"
source "$work/env/bin/activate"
python -m pip install --only-binary=:all: -r runtime/requirements-replay.txt \
  -r runtime/requirements-build.txt -r runtime/requirements-extended.txt
python -I -B verification/maintenance/ffbbp_maintenance.py --check
python -m pip install --no-build-isolation --no-deps .
python -m pip check
python -I -B docs/examples/verify.py -v
```

Expect six tests ending in `OK`. Record the Git hash. Several builds have used the same local version string. The corrected root build applies the [source manifest](verification/maintenance/source.json) to a staged tree. Installing `runtime/source` directly selects an earlier implementation. To reproduce the original preprint use the [two-edition instructions](verification/maintenance/README.md).

```bash
command -v ffbbp
python -I -B -c 'import ffbbp; print(ffbbp.__version__, ffbbp.__file__)'
ffbbp doctor
```

Look for `2.0.0.post2.dev61+build20261215.2` and `LOCAL_RESEARCH`. Both paths should be inside the environment you activated. The help banner retains the word “private” from a development build. The CLI works locally. The first run below does not start a server.

## Two cameras

An **epoch** is one physical observation time. An **opportunity** describes what a particular sensor could report at that time. A **mark** is an observed value, and an **origin** says which object or clutter process produced it. The categorical example combines two opportunities per epoch into a single update.

```bash
ffbbp epoch-demo --epochs 2 --out "$work/epoch"
ffbbp epoch-infer --model "$work/epoch/model.json" \
  --epochs-json "$work/epoch/epochs.json" --algorithm A --out "$work/replay"
diff -rq "$work/epoch" "$work/replay"
```

The comparison should print nothing. Read the files in this order.

| File | Question | Inspect |
|---|---|---|
| `model.json` | What can exist or change? | Entity order, sensor definitions, field values, prior, transitions, detection and clutter probabilities |
| `epochs.json` | What evidence entered the run? | Physical times, which sensors were active, marks, event identifiers and revisions |
| `posterior.json` | What should I report? | Numerical status, state count, pairwise probabilities, log evidence and per-epoch trace |
| `run.json` | Can I match the result to its inputs? | Model, epoch and posterior digests and algorithm |

```bash
python -I -B - "$work/replay" <<'PY'
import json, sys
from pathlib import Path
from ffbbp.common import digest
folder = Path(sys.argv[1])
def read(name):
    return json.loads((folder / (name + ".json")).read_bytes())
receipt = read("run")
for name in ("model", "epochs", "posterior"):
    assert digest(read(name)) == receipt[name + "_digest"]
p = read("posterior")
pair, = p["pairwise_group"]
print(p["posterior_states"], p["status"])
for key in ("p_both_exist", "p_exist_and_cogroup", "p_cogroup_given_both_exist"):
    print(key, round(pair[key], 6))
PY
```

The example has 26 current states. Each of two field values allows one empty configuration, four single-object configurations and eight two-object configurations. Many past histories can end at one current state.

| Quantity | Value | How to say it |
|---|---:|---|
| `p_both_exist` | 0.485326 | There is a 48.5% posterior chance both objects exist. |
| `p_exist_and_cogroup` | 0.188884 | There is an 18.9% chance both exist and form one group. |
| `p_cogroup_given_both_exist` | 0.389189 | Among cases where both exist, 38.9% put them together. |

Use the unrounded joint probability divided by the unrounded probability of both existing for the third answer. A zero denominator gives JSON `null` or Python `None`. A single slot has no pair to report. A current-state probability supplies no guarantee that the objects stayed together throughout the observation window.

## Choosing an observation model

First choose what a record means physically. Next decide how to integrate over the unknowns.

| Observation or question | Starting route | Check before fitting |
|---|---|---|
| Simultaneous category counts | `epoch-infer` | All expected instruments, a common physical time and known availability |
| One calibrated vector scan per time | `adapt-csv` then `infer` | Units, state dimension, noise covariance, time offsets and birth horizon |
| Several returns per object | `finite-extent-reference` or `gaussian-multireturn-reference` | Count distribution, set-density convention and field path |
| Gaussian sensors with uncertain time | `gaussian-epoch-clock-mixture` | Common timing alternatives, acquisition windows, nuisance dependence |
| Interacting groups | `e4-group-joint` or `b019-group-smc` | Fixed slots and exclusive partitions. For changing identities see `b016-variable-group`. For overlapping influence see `b017-continuous-influence`. |
| Competing causes of correlated reports | `e7-mechanism-compare` and `e7-s7-identifiability` | Priors, admissible observations and which predictions distinguish the mechanisms |
| An event in the past | [Smoothing and path API](docs/API.md) | State or path target, observation measure, clock law and admissible loss |

Use the [model and fixture catalogue](docs/MODEL_FAMILIES.md) to find a valid starting file. Two commands accepting `--epochs-json` can require different schemas. A single-return detector assigns zero probability to some configurations that a cluster model allows. A particle budget cannot repair that mismatch.

## Categorical data

Start by changing only the second camera's last exposure. The following code makes new inputs and keeps the original files intact.

```bash
python -I -B - "$work" <<'PY'
from pathlib import Path
from copy import deepcopy
from ffbbp.common import digest
import json, sys
root = Path(sys.argv[1])
original = json.loads((root / "epoch/epochs.json").read_bytes())
for name, status in [("empty", "ACTIVE"), ("off", "INACTIVE")]:
    epochs = deepcopy(original)
    op, = [x for x in epochs[1]["opportunities"] if x["source_id"] == "camera_b"]
    source = dict(camera="camera_b", event="B1", status=status, marks=[])
    op.update(status=status, marks=[], source_sha256=digest(source))
    (root / f"{name}.json").write_text(json.dumps(epochs))
PY
for case_name in empty off
do
  ffbbp epoch-infer --model "$work/epoch/model.json" \
    --epochs-json "$work/$case_name.json" --algorithm B --out "$work/$case_name"
done
```

| Last camera B opportunity | Both exist | Both and grouped | Grouped given both |
|---|---:|---:|---:|
| `ACTIVE`, `[0]` | 0.485326 | 0.188884 | 0.389189 |
| `ACTIVE`, `[]` | 0.290546 | 0.112353 | 0.386695 |
| `INACTIVE`, `[]` | 0.542466 | 0.207987 | 0.383410 |

A category-zero mark is an actual detection. An empty active exposure favors explanations with fewer objects. An inactive sensor contributes no observation factor in this model. `UNKNOWN` is refused. If the probability of reporting depends on the state, use a model that includes reporting. Treating every missing report as a known outage can change the answer.

### Replace the synthetic records

1. Preserve the full model schema. Give your experiment a distinct model ID. Calibrate detection, clutter, field and motion parameters independently of the observations you intend to use for evaluation.
2. Number epochs from zero in consecutive order with strictly increasing finite event times. Combine simultaneous sensors in the same epoch. This route requires zero clock uncertainty.
3. Include one opportunity per configured source per epoch. Keep a unique source and event pair, a revision, calibration identity, availability and the source digest. Marks must be integer categories zero or one and can occur only on active exposures.
4. Bind the report to the original source record. This example hashes a synthetic dictionary. The CSV adapter below hashes the actual source bytes. Preserve shared evidence identifiers where several features came from one observation.
5. Start with a short interval. Compare algorithms A and B on the same input. Inspect any disagreement before scaling up. Use the [field mapping and negative examples](docs/OWN_DATA.md) and [source admission rules](docs/SOURCE_ADMISSION.md).

The small categorical implementation accepts one to three slots, one to three sensors and one to three object states. Its demo generator allows one to four epochs. A filter has separate work limits, including default ceilings of 5,000 predicted states and 1,000,000 transition entries per epoch.


## Using Python

Use a fresh filter for each experiment. `update` adds one epoch to the mutable state. `run` processes a sequence. `result` gives the summary and `posterior_as_rows` exposes the distribution. Algorithm A enumerates mark origins. Algorithm B convolves polynomials and extracts the coefficient for the observed counts.

```bash
python -I -B - "$work" <<'PY'
from pathlib import Path
import json, math, sys
from ffbbp.multisensor_group import (
    ExactGroupFieldFilter, FiniteGroupFieldModel, PhysicalEpoch, ObservationOpportunity,
)
root = Path(sys.argv[1])
def read(name):
    return json.loads((root / name).read_bytes())
model = FiniteGroupFieldModel.from_dict(read("epoch/model.json"))
epochs = [PhysicalEpoch.from_dict(row) for row in read("epoch/epochs.json")]
engine = ExactGroupFieldFilter(model)
for epoch in epochs:
    engine.update(epoch, algorithm="A")
rows = engine.posterior_as_rows()
assert len(rows) == 26 and abs(math.fsum(x["probability"] for x in rows)-1) < 1e-12
joint = math.fsum(x["probability"] for x in rows if (0, 1) in x["group_partition"])
assert round(joint, 6) == 0.188884
print("joint", joint)
replacement, = [op for op in read("empty.json")[1]["opportunities"]
                if op["source_id"] == "camera_b"]
replacement["revision"] += 1
op = ObservationOpportunity.from_dict(replacement)
change = dict(source_id=op.source_id, event_id=op.event_id, replacement=op)
assert engine.correct(**change)
assert not engine.correct(**change)
p = engine.result()["pairwise_group"][0]["p_both_exist"]
assert abs(p - read("empty/posterior.json")["pairwise_group"][0]["p_both_exist"]) < 1e-12
print("corrected", round(p, 6))
PY
```

An entity state of −1 means the slot is absent. `group_partition` lists blocks of live slot indices. In this example the block `(0, 1)` puts both slots together. The calculation independently sums the relevant states, then compares a corrected A run to a fresh B run. Expect `corrected 0.290546`. The tolerance applies to these inputs.

## Revisions and durable replay

An identical update retry returns 1.0 without applying the observation again. To replace a report, keep the same source and event identifiers, supply a higher revision and the digest of the corrected record. By default `correct` accepts changes up to three epochs behind the latest and replays with A. An identical correction retry returns `False`. Inspect `revision_history` in the result. If a batch fails after some valid epochs, recover from the last successful prefix. Avoid submitting earlier observations again with new IDs.

For an auditable local run, write a fresh SQLite database and verify it in a separate process.

```bash
ffbbp epoch-ledger-infer --model "$work/epoch/model.json" \
  --epochs-json "$work/epoch/epochs.json" --database "$work/session.sqlite" \
  --out "$work/recorded"
ffbbp epoch-ledger-verify --model "$work/epoch/model.json" \
  --database "$work/session.sqlite" --out "$work/checked"
python -I -B - "$work" <<'PY'
from pathlib import Path
import json, sys
reports = [json.loads((Path(sys.argv[1])/d/"durable_verification.json").read_bytes())
           for d in ("recorded", "checked")]
a, b = reports
assert a["status"] == b["status"] == "PASS"
assert a["generation"] == b["generation"] and a["head"] == b["head"]
print(b["status"], b["generation"], b["head"])
PY
```

Save the returned head and receipts with the inputs. Matching heads and a successful verification establish replay consistency. The instrument may still be miscalibrated. `PASS_EMPTY` means the ledger contains no operations. Always inspect the report even when the process exits successfully. For a different model or software edition create a new database and replay the preserved inputs.

For Gaussian clusters supply a return profile, field path, windows and operations carrying the expected generation and revision. For corrections to the full joint trajectory in the registered two-epoch example, use the [revision journal tutorial](docs/API.md#revision-replay). Its example grows from 10,000 to 26,800 path entries. Keeping two of three aggregated origin histories gives TV about 0.251168 on the corrected build. These interfaces represent different state spaces.

## Calibrated CSV

This exercise changes both the data type and model. The adapter converts one source's timestamped vector observations to one JSON scan per line. Start with [the input](runtime/source/examples/measurement_input.csv), [the calibration](runtime/source/examples/measurement_calibration.json) and [the expected scans](runtime/source/examples/measurement_expected.jsonl).

```csv
epoch,event_time,event_id,marks,active,partition,units
2,12.0,csv-2,"[[0.35], [0.55]]",true,EXPERIMENT,synthetic-raw-unit
```

The row illustrates quoting of a JSON array containing commas. Keep the header and every epoch when running the example. `true` with `[]` means an observed empty exposure. `false` requires no marks. The calibration belongs to the training partition. Its source hash covers the CSV bytes, including line endings.

```bash
eg=runtime/source/examples
ffbbp adapt-csv --input "$eg/measurement_input.csv" \
  --calibration "$eg/measurement_calibration.json" --out "$work/scans.jsonl"
python -I -B - "$work/scans.jsonl" "$eg/measurement_expected.jsonl" <<'PY'
import sys
from ffbbp.observations import load_jsonl
actual, expected = (load_jsonl(path) for path in sys.argv[1:])
assert len(actual) == 5
assert [x.to_dict() for x in actual] == [x.to_dict() for x in expected]
print(actual[0].event_time, actual[0].marks, actual[0].extra_covariance)
PY
ffbbp infer --model "$eg/gaussian_field_model.json" \
  --observations "$work/scans.jsonl" --particles 6 --out "$work/inferred"
```

The first timestamp moves from 10 seconds to 0. The affine map $y'=Ay+b$ has $A=1.2$ and $b=-0.1$, so zero becomes −0.1. Covariance transforms as $ACA^\top$, giving $1.2^2\times 0.02=0.0288$. The six-particle example gives log evidence about −9.015648. Read `posterior.json` for estimates, `decision.json` for scope and `run.json` for inputs and settings.

For your own file, use unique event IDs, contiguous indices, chronological times, explicit outages, matching vector dimensions and the units used for calibration. Record the input hash after the data are fixed. Require a positive-semidefinite covariance and separated adjacent cross-source clock intervals on this route. Group truly simultaneous exposures in a suitable joint model. Keep evaluation labels out of the model inputs. A file that passes validation still needs a defensible observation model.

## Calibration holdouts

The bundled S3 and S4 sequences contain three and six observations. Set the first held-out epoch explicitly. The [calibration example](docs/examples/calibration.py) runs the installed commands with the splits below and writes `s3.json` and `s4.json` into a new directory.

```bash
python -I -B docs/examples/calibration.py --out "$work/calibration"
```

| Sequence | CLI option | Prefix epochs | Scored epochs | Held-out mixture log score |
|---|---|---|---|---:|
| [S3](runtime/source/examples/e7_s3_calibration/observations.json) | `--holdout-start 2` | 0, 1 | 2 | −4.058349 |
| [S4 drifting calibration](runtime/source/examples/e7_s4_drifting_calibration/observations.json) | `--holdout-start 4` | 0–3 | 4, 5 | −7.678055 |

The score is the mixture log evidence for the entire sequence minus the log evidence for the prefix. The two examples score different observations and lengths, so these numbers do not rank the models. For your own time series, fix the split before inspecting the scores. Keep at least one observation on each side.

The defaults of 12 for `e7-s3-calibration-compare` and 8 for `e7-s4-drifting-calibration-compare` exceed the lengths of these short examples. Omitting the option on these inputs correctly returns `REFUSED` with exit code 2 and writes no report.

## Comparing calculations

Start with two ways of computing the same finite law.

```bash
for method in A B
do
  ffbbp reference --model "$eg/finite_model.json" \
    --observations "$eg/reference_scans.jsonl" --algorithm "$method" \
    --out "$work/ref-$method.json"
done
```

Both references give log evidence about −5.811664. They use different inputs from the Gaussian CSV example, so the two log evidences cannot be compared as an accuracy test.

Now use a matched interacting-group experiment.

```bash
group=runtime/source/examples/e4_interacting_groups
ffbbp e4-group-joint --model "$group/model.json" --epochs-json "$group/epochs.json" \
  --verify-alternate --out "$work/joint.json"
ffbbp b019-group-smc --model "$group/model.json" --epochs-json "$group/epochs.json" \
  --particles 256 --seed 17 --compare-exact --out "$work/particles.json"
```

The finite calculation checks 170 worlds. At this seed the log evidences are approximately −6.660335 and −6.686250. Their absolute difference is 0.025915. Yet `exact_overlap_diagnostic.posterior_total_variation_empirical` is about 0.365321. A similar evidence estimate can coexist with a substantially different state distribution. The small exact comparison requires at most three slots and three epochs and enough work budget.

To assess sampling error repeat the same model and observations at several seeds and particle counts. Keep failed runs. Compare the target event, effective sample size, state errors and cost. Retaining more particles need not improve a particular seeded result. Following sampled ancestors and recalculating backward weights on a cloud are different smoothing procedures. Neither can recover a state missing from that cloud.

## What a result warrants

| Output or diagnostic | Interpretation |
|---|---|
| `FINITE_JOINT_ENUMERATION_BINARY64` or `EXHAUSTIVE_FINITE_BINARY64` | Exhaustive calculation under the finite model with floating-point arithmetic. Check numerical conditioning. |
| `APPROXIMATE_DIAGNOSTIC` | Record the seed, budget and reference comparison if available. |
| `SOFT_ONLY` | Research output for interpretation. No operational decision follows automatically. |
| `NOT_INTERVAL_CERTIFIED` | The run carries no rigorous interval guarantee. Agreement within a test tolerance has a separate meaning. |
| `certificate_valid` and `tolerance_met` | Read both. A valid outer interval can be wider than requested. Record endpoints and the bound's target. |
| `joint_tv_upper` | Upper bound on the largest event-probability error on the specified joint space. A bound of one is uninformative. |
| `max_local_discarded_mass` | Local loss. Do not report it as the error of the complete path posterior. |

For `infer` the default particle count is 32, seed 17, hypothesis budget 32, lag 4 and timeout 120 seconds. `--hypotheses 0` disables global truncation. `--lag 0` keeps the full trajectory. Both can increase resource use sharply. A fixed-lag history, a revision window and a complete path comparison answer different questions.

## Reproducing the article

```bash
ffbbp e7-s7-identifiability --out "$work/alias.json"
python -I -B paper/current/reproduce.py
python -I -B docs/manual/guide_walkthrough.py
```

The ordinary two-channel observations have the same law at every horizon in the two specified models. Adding both noisy probes gives one-epoch TV of 3/16 across all four channels. The two probes on their own give 1/8. A single event whose probability changes by 1/16 witnesses a difference but misses part of it.

The [article companion](paper/current/README.md) connects each figure to an input law and a script. The [walkthrough](docs/manual/guide_walkthrough.py) also checks every state in the first example, the digest and covariance controls, all 16 observation masks and a matched particle comparison. Compare your run with the [reference transcript](docs/manual/guide_walkthrough.txt).

## Troubleshooting

| Symptom | What to check | Next action |
|---|---|---|
| Wrong version or missing command | Executable, interpreter and package location | Reactivate the intended environment and reinstall from the repository root. |
| Exit code 2 | Usage text or JSON with `status=REFUSED` on stderr | Check `ffbbp COMMAND --help` for flags. For a refusal read the reported reason and retain the original input. |
| Unknown sensor availability | Was the instrument active? | Reconcile source records or model reporting explicitly. |
| Source digest differs | Raw file bytes, line endings and calibration | Verify provenance before issuing a new record. A changed hash alone does not justify changed data. |
| Invalid covariance | Units, symmetry, diagonal entries and correlations | Inspect calibration. A singular covariance can be valid. A separate solve can still be singular. |
| Zero evidence | Does any history support the scan? | Check count limits and structural zeros. A particle collapse alone cannot establish impossibility. |
| Zero lower evidence bound | Could feasible parameter combinations still have positive evidence? | Examine dependence among parameters. A missing guarantee leaves the question open. |
| Work or precision limit | Width, horizon, state count and tolerance | Reduce to a reproducible case and compare against a reference before increasing limits. |
| Stale ledger or incompatible checkpoint | Model ID, source edition, generation and event revision | Preserve the old database. Rebuild from source observations in a new location. |
| Output path already populated | A previous successful or interrupted experiment | Inspect it, then use a new destination. |

Keep the commit, wheel hash, dependency versions, raw and calibrated input hashes, observation units, model, event definition, budgets, seeds and all outputs together. When comparing revisions hold the observation bytes fixed. Some study generators incorporate the source digest into their random seed, so generating a new dataset can change both inputs and results.

## Command reference

Run `ffbbp COMMAND --help` for the installed syntax. This inventory covers the main parser. `ffbbp-journal` has separate help. Service commands have additional prerequisites in the [local service guide](docs/SECURITY_PROFILE.md). For optional methods follow the [model catalogue](docs/MODEL_FAMILIES.md) and [API](docs/API.md). A listed command indicates an available entry point. Evidence and limits depend on the selected model.


| Command | Required arguments | Optional arguments and defaults | Destination |
|---|---|---|---|
| `demo` | --out | --family=continuous (finite-state, continuous), --steps=8, --engine=rbpf (rbpf, finite), --particles=32, --seed=17, --hypotheses=32, --lag=4, --timeout=120.0, --adaptive, --rejuvenation=0, --compare | new or empty directory |
| `infer` | --model, --observations, --out | --engine=rbpf (rbpf, finite), --particles=32, --seed=17, --hypotheses=32, --lag=4, --timeout=120.0, --adaptive, --rejuvenation=0, --compare | new or empty directory |
| `reference` | --model, --observations, --out | --algorithm=A (A, B), --field-path | JSON file |
| `adapt-csv` | --input, --calibration, --out | — | JSONL file |
| `keys` | --out | — | local custody file |
| `serve` | --model, --database, --keys, --auth-config | --host=127.0.0.1, --port=8765, --tls-cert, --tls-key, --particles=32 | service and database |
| `epoch-demo` | --out | --entities=2 (1, 2, 3), --epochs=2 | new or empty directory |
| `epoch-infer` | --model, --epochs-json, --out | --algorithm=A (A, B) | new or empty directory |
| `epoch-ledger-infer` | --model, --epochs-json, --database, --out | --nuisance-profile, --algorithm=A (A, B) | directory and database |
| `epoch-ledger-verify` | --model, --database, --out | --nuisance-profile, --algorithm=A (A, B) | directory and database |
| `gaussian-cluster-ledger-infer` | --model, --return-profile, --field-path, --windows-json, --database, --out, --operations-json | --sensor-nuisance, --partition=EXPERIMENT (EXPERIMENT, TRAIN, SELECT, CONFIRM), --max-total-marks=4 | directory and database |
| `gaussian-cluster-ledger-verify` | --model, --return-profile, --field-path, --windows-json, --database, --out | --sensor-nuisance, --partition=EXPERIMENT (EXPERIMENT, TRAIN, SELECT, CONFIRM), --max-total-marks=4 | directory and database |
| `e4-group-joint` | --model, --epochs-json, --out | --algorithm=A (A, B), --verify-alternate, --max-worlds=800, --max-work=300000, --max-marks=8 | JSON file |
| `b019-group-smc` | --model, --epochs-json, --out | --particles=2048, --seed=1701, --event-boost=1.0, --max-marks=128, --max-epochs=20, --max-stage-draws=10000, --max-total-draws=1000000, --compare-exact | JSON file |
| `b020-group-smooth` | --model, --epochs-json, --out | --particles=2048, --seed=1701, --event-boost=1.0, --smoothing=ANCESTRAL (ANCESTRAL, EXACT_OVERLAP_FFBS, EXTENDED_CLOUD_FFBS), --path-draws=256, --max-backward-terms=400000, --max-backward-site-assignments=4000000, --max-backward-population-masks=4000000, --max-marks=128, --max-epochs=20, --max-stage-draws=10000, --max-total-draws=1000000 | JSON file |
| `b020-group-rejuvenate` | --model, --epochs-json, --out | --particles=512, --seed=1701, --event-boost=1.0, --candidate-pool=3, --move-sweeps=1, --max-suffix-depth=2, --max-candidate-evaluations=300000, --max-marks=128, --max-epochs=20, --max-stage-draws=10000, --max-total-draws=1000000 | JSON file |
| `b016-variable-group` | --model, --epochs-json, --out | --particles=1000, --seed=1701, --event-boost=1.0, --max-stage-draws=10000, --max-total-draws=1000000, --max-marks=64, --max-epochs=6, --compare-tiny-exact | JSON file |
| `e3-g-gaussian-bridge` | --model, --epochs-json, --out | --particles=2500, --seed=1701, --event-boost=1.0, --max-stage-draws=10000, --max-total-draws=1000000, --max-marks=64, --max-epochs=4, --compare-tiny-quadrature, --compare-two-entity-quadrature, --compare-two-epoch-quadrature, --quadrature-order=12 | JSON file |
| `e3-g-joint-history` | --model, --epochs-json, --out | --particles=800, --seed=1701, --path-draws=120, --max-backward-terms=200000, --event-boost=1.0, --max-stage-draws=10000, --max-total-draws=1000000, --max-marks=64, --max-epochs=4, --compare-two-entity-two-epoch, --compare-three-entity-two-epoch, --compare-three-entity-multiaxis, --three-multiaxis-order=1 (1, 2), --quadrature-order=2, --max-quadrature-terms=2500000, --ffbsm-marginals, --max-ffbsm-terms=12000 | JSON file |
| `e3-g-durable-replay` | --model, --windows-json, --arrivals-json, --sqlite, --out | --particles=200, --seed=1701, --event-boost=1.0, --max-marks=24, --max-stage-draws=10000, --max-total-draws=1000000, --partition=EXPERIMENT (EXPERIMENT, TRAIN, SELECT, CONFIRM) | JSON file and SQLite |
| `e3-g-durable-history` | --model, --windows-json, --arrivals-json, --sqlite, --out | --particles=60, --seed=1701, --event-boost=1.0, --max-marks=24, --max-stage-draws=10000, --max-total-draws=1000000, --path-draws=10, --backward-seed=170117, --max-backward-terms=18000, --max-spatial-assignments=20000, --partition=EXPERIMENT (EXPERIMENT, TRAIN, SELECT, CONFIRM) | JSON file and SQLite |
| `b017-continuous-influence` | --model, --epochs-json, --out | --particles=2500, --seed=1701, --event-boost=1.0, --max-stage-draws=10000, --max-total-draws=1000000, --max-marks=64, --max-epochs=6, --overlap-threshold=0.5, --compare-tiny-quadrature, --quadrature-order=10 | JSON file |
| `finite-extent-reference` | --model, --epochs-json, --out | --algorithm=PMBM (A, B, PMBM), --verify-three-way, --hypotheses=0, --history-lag=0, --checkpoint-out | JSON file |
| `gaussian-multireturn-reference` | --model, --epochs-json, --field-path, --return-profile, --out | --sensor-nuisance, --algorithm=A (A, B), --verify-both | JSON file |
| `gaussian-multireturn-pmbm` | --model, --epochs-json, --field-path, --return-profile, --out | --sensor-nuisance, --verify-three-way, --hypotheses=0, --history-lag=0, --checkpoint-out | JSON file |
| `gaussian-epoch-reference` | --model, --epochs-json, --out | --field-path, --integrate-finite-field, --algorithm=A (A, B, PMBM), --verify-three-way | JSON file |
| `gaussian-epoch-replay` | --model, --field-path, --windows-json, --arrivals-json, --checkpoint, --out | --resume | JSON file and checkpoint |
| `gaussian-epoch-clock-mixture` | --model, --field-path, --hypotheses-json, --out | --algorithm=A (A, B) | JSON file |
| `e7-mechanism-compare` | --observations-json, --out | --holdout-start=5 | JSON file |
| `e7-s2-probe-compare` | --observations-json, --out | --holdout-start=12 | JSON file |
| `e7-s5-reference-integrity-compare` | --observations-json, --out | --holdout-start=10 | JSON file |
| `e7-s4-drifting-calibration-compare` | --observations-json, --out | --holdout-start=8 | JSON file |
| `e7-s3-calibration-compare` | --observations-json, --out | --holdout-start=12 | JSON file |
| `e7-s7-identifiability` | --out | — | JSON file |
| `e7-s7-nonalias-one-epoch` | --out | — | JSON file |
| `e7-s7-temporal-identifiability` | --out | — | JSON file |
| `e7-s8-source-temporal-envelope` | --scenario-json, --out | — | JSON file |
| `e7-s8-source-global-envelope` | --scenario-json, --out | — | JSON file |
| `e7-s8-parameter-envelope` | --scenario-json, --out | — | JSON file |
| `e7-s8-joint-selection` | --observations-json, --profiles-json, --out | — | JSON file |
| `e7-s8-missingness-identifiability` | --observations-json, --signed-source-json, --trust-json, --out | — | JSON file |
| `e7-s8-dependency-drift` | --observations-json, --signed-source-json, --trust-json, --witness-json, --witness-trust-json, --out | --candidate-id=BASE_80 | JSON file |
| `e7-s8-source-admission` | --observations-json, --signed-calibration-json, --pinned-trust-json, --out | --candidate-id=BASE_80 | JSON file |
| `e7-s8-calibration-support` | --observations-json, --independent-calibration-json, --out | --candidate-id=BASE_80 | JSON file |
| `e7-e3g-janossy-quantization-bound` | --scenario-json, --out | — | JSON file |
| `e7-e3g-count-quantization-bound` | --scenario-json, --out | — | JSON file |
| `e7-e3g-population-quadrature` | --scenario-json, --out | — | JSON file |
| `e7-e3g-selected-multireturn` | --scenario-json, --out | — | JSON file |
| `doctor` | — | — | stdout |
