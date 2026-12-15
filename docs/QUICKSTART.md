# Two epochs and one question about groups

[Install](INSTALL.md) · [Change a report](OWN_DATA.md) · [Python API](API.md#finite-group-filter) · [All guides](README.md)

Two cameras return categorical readings at two times. Either of two entities, `a` and `b`, could be absent. A return could also be clutter. How likely is it that both entities exist and form one group? How does the answer change if we already know they both exist?

An **epoch** is one physical observation time. The cameras share the same underlying state at each epoch. This example uses four generated reports and reconstructs the answer from disk.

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

Each `ffbbp` command prints a JSON summary. The final `diff` prints nothing when both runs agree byte for byte. The first run generated the observations. The second loaded them from disk.

If `ffbbp` is missing, [check the active environment](INSTALL.md#check-the-active-environment). If the output directory already contains a run, start the block again with a fresh `demo` directory. Keep both sets of files if a comparison fails.

| File in each directory | What to inspect |
|---|---|
| `model.json` | `finite-HG-multisensor-demo-v1`, two entity slots, two field values and two sensors |
| `epochs.json` | At epoch 0 the marks from cameras A and B are 0 and 1. At epoch 1 the marks are 1 and 0. Both sensors are active at each epoch. |
| `posterior.json` | Probabilities of existence and grouping, source history, per-epoch trace and numerical status |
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

The 26 states describe the population and field **at the second epoch**. For each of two field values there is one empty state, four ways to place a single entity and eight ways to place two entities and choose their grouping. That gives `2 × (1 + 4 + 8) = 26`. Many histories can lead to the same current state. The [state law](specification/model.md#m3) describes the transition between epochs.

## Understand the evidence

`SOFT_ONLY` means the output is a model-based probability statement. The finite state space is enumerated with binary64 arithmetic. The run carries no interval certificate, empirical calibration or operational authorization. The digest check binds the three saved values to the run record within this exercise. Authenticating the source of a run requires independent provenance.

## Next experiment

[Change one report in Python](OWN_DATA.md). Keep this model and see what happens when camera B observes nothing or switches off. You can start that guide from your current directory. For other tasks, [choose a model](MODEL_FAMILIES.md) or [reproduce the research](REPRODUCE.md) from the repository root.
