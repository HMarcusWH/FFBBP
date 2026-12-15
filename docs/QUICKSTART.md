# Two epochs and one question about groups

Suppose two sensors report on the same pair of possible entities, `a` and `b`. How likely are they to form a group? The answer depends on whether we condition on both existing. This example computes both probabilities from four synthetic reports and verifies the reconstruction from disk.

## Run the experiment

Activate the [installed environment](INSTALL.md). These commands use a new directory so prior results remain intact. Each output destination must be new or empty.

```bash
set -eu
demo=$(mktemp -d)
cd "$demo"
ffbbp epoch-demo --epochs 2 --out epoch
ffbbp epoch-infer --model epoch/model.json --epochs-json epoch/epochs.json \
  --algorithm A --out replay
diff -rq epoch replay
```

A successful comparison prints nothing. The two commands wrote equivalent runs from independently loaded inputs in the same environment.

| File in each directory | What to inspect |
|---|---|
| `model.json` | `finite-HG-multisensor-demo-v1`, two entity slots, two field values and two sensors |
| `epochs.json` | At epoch 0 the marks from cameras A and B are 0 and 1. At epoch 1 the marks are 1 and 0. Both sensors are active at each epoch. |
| `posterior.json` | Current-state probabilities, factor lineage, per-epoch trace, numerical status and limitations |
| `run.json` | Algorithm, claim and three digests of canonical JSON values. This file is written last. |

## Read the probabilities

In the same directory run the following Python snippet.

```bash
python -I -B - <<'PY'
import json
from pathlib import Path
from ffbbp.common import digest

root = Path("epoch")
run = json.loads((root / "run.json").read_bytes())
data = {}
for field in ("model", "epochs", "posterior"):
    data[field] = json.loads((root / f"{field}.json").read_bytes())
    if digest(data[field]) != run[f"{field}_digest"]:
        raise ValueError(f"{field} differs from the recorded run")
p = data["posterior"]
pair, = p["pairwise_group"]
print(p["physical_epochs"], p["sensor_opportunities"], p["posterior_states"])
for key in ("p_both_exist", "p_exist_and_cogroup", "p_cogroup_given_both_exist"):
    print(key, round(pair[key], 6))
print(run["claim"], p["status"], p["numeric_certification"])
PY
```

Expected output on the reference profile follows.

```text
2 4 26
p_both_exist 0.485326
p_exist_and_cogroup 0.188884
p_cogroup_given_both_exist 0.389189
SOFT_ONLY FINITE_JOINT_ENUMERATION_BINARY64 NOT_INTERVAL_CERTIFIED
```

The model gives a probability of about **18.9%** that both entities exist and belong to the same group. Restrict attention to worlds where both exist, about **48.5%** of total probability, and the same-group proportion rises to **38.9%**. Divide the unrounded joint probability by the unrounded existence probability to obtain the conditional result.

The 26 states describe current possibilities across two field values. Within each field there is one empty state, four one-entity states and eight two-entity states. Each physical epoch advances the population once, even though it contains two opportunities. The [specification](specification/README.md) defines the law and the [model guide](MODEL_FAMILIES.md) explains when to choose another one.

## Understand the evidence

`SOFT_ONLY` means the output is a model-based probability statement. The finite state space is enumerated with binary64 arithmetic. The run carries no interval certificate, empirical calibration or operational authorization. The digest check binds the three saved values to the run record within this exercise. Authenticating the source of a run requires independent provenance.

For a second experiment, compare [an empty report with no report](API.md#empty-scan-example). For a late correction and exact access to the saved posterior coordinates, see [revision replay](API.md#revision-replay). Return to the repository root before using the paths in those guides.
