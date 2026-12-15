# Change one report, then bring your own data

[Install](INSTALL.md) · [First run](QUICKSTART.md) · [Python API](API.md#finite-group-filter) · [Model choices](MODEL_FAMILIES.md)

The record for camera B contains an empty list. Did it look and see nothing, or was it switched off? In the first case, a missing detection can make the presence of two entities less plausible. In the second, the camera supplies no evidence. Here you can measure the difference without changing the model.

## Change camera B at epoch 1

Run these blocks in order in one Bash session with the [installed environment](INSTALL.md) active. Start in any directory. The first command creates a new workspace so the original experiment stays intact.

```bash
lab=$(mktemp -d)
ffbbp epoch-demo --epochs 2 --out "$lab/base"
```

The Python version of the demo reads the same two JSON files as the CLI. Keep camera A and both earlier observations fixed. For each experiment, translate one synthetic source record into a camera B opportunity and start a fresh filter. Keep the same calibration and clock settings.

```bash
python -I -B - "$lab" <<'PY'
from copy import deepcopy
import json
from pathlib import Path
import sys
from ffbbp.common import Refusal, digest
from ffbbp.multisensor_group import (
    ExactGroupFieldFilter, FiniteGroupFieldModel, PhysicalEpoch,
)

lab = Path(sys.argv[1])
model = FiniteGroupFieldModel.from_dict(json.loads((lab / "base/model.json").read_bytes()))
original = json.loads((lab / "base/epochs.json").read_bytes())

for name, status, marks in [
    ("return", "ACTIVE", [0]),
    ("empty", "ACTIVE", []),
    ("off", "INACTIVE", []),
    ("unknown", "UNKNOWN", []),
]:
    data = deepcopy(original)
    source = {"camera": "camera_b", "event": "B1", "status": status, "marks": marks}
    report, = [op for op in data[1]["opportunities"] if op["source_id"] == source["camera"]]
    report.update(event_id=source["event"], status=source["status"],
                  marks=source["marks"], source_sha256=digest(source))
    epochs = [PhysicalEpoch.from_dict(row) for row in data]
    engine = ExactGroupFieldFilter(model)
    try:
        result = engine.run(epochs, algorithm="A")
    except Refusal as error:
        if status != "UNKNOWN":
            raise
        print(name, error)
        continue
    (lab / f"{name}.json").write_text(json.dumps(data))
    pair, = result["pairwise_group"]
    print(name, len(engine.posterior_as_rows()), result["trace"][-1]["active_factors"],
          round(pair["p_both_exist"], 6), round(pair["p_exist_and_cogroup"], 6))
PY
```

| Camera B report | Current states | Active sensors at epoch 1 | Both exist | Both exist and form one group |
|---|---:|---:|---:|---:|
| `return` · one mark of category 0 | 26 | 2 | 0.485326 | 0.188884 |
| `empty` · no marks | 26 | 2 | 0.290546 | 0.112353 |
| `off` · inactive | 26 | 1 | 0.542466 | 0.207987 |

The fourth line reads `unknown UNKNOWN availability cannot become inactive or observed-empty`. Resolve the sensor’s availability at the source. If reporting itself is uncertain, choose a [model that represents missing reports](SOURCE_ADMISSION.md#translate-availability-using-the-selected-profile).

The first row reproduces the [original probabilities](QUICKSTART.md#read-the-probabilities). A category-zero mark is one return. For the empty scan, every live entity has to escape detection by B and B must produce zero clutter. For the inactive camera, the likelihood factor is one. Both cases still have four recorded opportunities over the two epochs.

## Replay the empty scan from the CLI

Algorithm A enumerates possible origins. Algorithm B computes coefficients of a polynomial for the same [categorical count law](specification/model.md#m4). Replay the saved input using B.

```bash
ffbbp epoch-infer --model "$lab/base/model.json" --epochs-json "$lab/empty.json" \
  --algorithm B --out "$lab/replay"
python -I -B - "$lab/replay/posterior.json" <<'PY'
import json
from pathlib import Path
import sys

pair, = json.loads(Path(sys.argv[1]).read_bytes())["pairwise_group"]
print(round(pair["p_both_exist"], 6), round(pair["p_exist_and_cogroup"], 6))
PY
```

Expect `0.290546 0.112353` after the CLI summary. Compare probabilities at the precision you need. The two algorithms can differ in the last binary digits. The [automated example](examples/check_inputs.py) checks all 26 state probabilities within an absolute tolerance of `1e-12` on these inputs. This tolerance describes the comparison and supplies no certified error bound.

## Map a record to an opportunity

Suppose your source at time 1 supplies this record.

```json
{"camera": "camera_b", "event": "B1", "status": "ACTIVE", "marks": []}
```

This is the input to the `empty` case above. The Python loop maps `camera` to `source_id`, maps `event` to `event_id` and preserves the empty list. Open `$lab/empty.json` to see the complete two-epoch input with **both** cameras. The filter advances the physical state once between the two times.

| Input | Where it goes |
|---|---|
| Time of acquisition | Group simultaneous records into one epoch. Use `epoch` indices 0, 1, … and strictly increasing finite `event_time` values. Record the time unit and fit the transition to the observation schedule. |
| Camera and event | Put `source_id="camera_b"` and `event_id="B1"` in one element of `opportunities`. Include each configured sensor exactly once per epoch. Keep the source and event pair unique across epochs. |
| Availability and readings | Use `status="ACTIVE"` and `marks=[]` here. Marks are an unordered list of integer categories 0 and 1, including repetitions. An inactive source requires an empty list. |
| Source and calibration | Use a nonnegative integer for `revision` and supply the actual `calibration_id`. Set `source_sha256` to the source digest in 64 lowercase hexadecimal digits. Preserve the representation you hashed. Here `digest(source)` hashes the canonical JSON value of this one record. |
| Clock and dependence | This CLI expects `clock_uncertainty=0`, `independence="CONDITIONAL_INDEPENDENT"` and `reference_measure="CATEGORICAL_COUNT_POISSON_V1"`. Record shared origins with `raw_evidence_id`. Two features from one image cannot serve as two independent observations. |

## Replace the demonstration model

Start with the complete `$lab/base/model.json` schema. The parser requires every top-level model key. Give your model a new `model_id` and choose parameters justified for the acquisition process.

- **Population.** Specify 1–3 entity slots, 1–3 physical states, birth and survival probabilities, birth distribution, motion transitions and group interactions. Slot labels index possible entities. The observations carry no known entity assignment.
- **Field.** Specify 1–4 configurations with 1–3 coordinates each, initial probabilities, transition rows, per-slot response weights and gains. See [the state law](specification/model.md#m3) for the coupling terms.
- **Sensors.** Match 1–3 distinct source IDs. For each sensor supply detection and mark-one probabilities by physical state, the field gain, a Poisson clutter rate and the two clutter proportions. Check that each distribution and transition row sums to one.

Use your model and epochs in place of the two input paths in the [replay command](#replay-the-empty-scan-from-the-cli), with a new output directory. Check the [input assumptions](SOURCE_ADMISSION.md) and [validation requirements](SCIENTIFIC_VALIDATION.md) before interpreting results. A successful parse cannot validate a calibration. For continuous readings, uncertain acquisition times or a different population law, [select another model](MODEL_FAMILIES.md).

These variants are separate synthetic experiments at revision zero. To replace a previously admitted report while preserving its source identity, see [correcting a report](API.md#correcting-a-report).
