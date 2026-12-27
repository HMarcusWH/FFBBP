# Using FFBBP

[Project home](../README.md) · [User manual](../USER_MANUAL.md) · [Revised paper](../paper/current/FFBBP.pdf) · [Mathematical specification](specification/README.md) · [Research status](../RESEARCH_STATUS.md)

Follow the [complete manual](../USER_MANUAL.md) in order, or use this index to go directly to a task.

## Start with one experiment

The quickest way to learn FFBBP is to reproduce a result, change a single observation and explain the difference. Keep the same two-camera model for the first four steps.

| Step | Guide | You should be able to… |
|---|---|---|
| 1 | [Install](INSTALL.md) | Build from the repository root, confirm the imported version and run six examples. |
| 2 | [Run the first experiment](QUICKSTART.md) | Read the four JSON files, replay the measurements and explain why 18.9% and 38.9% are both correct. |
| 3 | [Change one report](OWN_DATA.md) | Compare a detection, an observed empty scan and an inactive sensor. Resolve an unknown status. |
| 4 | [Bring your own data](OWN_DATA.md#map-a-record-to-an-opportunity) | Map source records to physical times and sensor opportunities. Decide if the observation law fits. |
| 5 | [Use the API](API.md) | Run the filter from Python and choose a separate method for counts, revisions or bounds on past states. |

For time-ordered data, try the [short calibration examples](../USER_MANUAL.md#calibration-holdouts). To check the entire installed workflow, follow the [offline replay instructions](REPRODUCE.md#offline-end-to-end-verification) or inspect the [per-command results](../verification/dev62/end_to_end/receipts/commands.csv).

## Choose your model

A count, a set of positions and a reading from an instrument can come from the same hidden process. They require different likelihoods. Start with [model families](MODEL_FAMILIES.md). Then check [how to admit observations](SOURCE_ADMISSION.md) and [how evidence moves through the runtime](architecture.md).

## Read and reproduce the research

- **From a scientific question** · Start with [what the models establish](audit/README.md). The [module ledger](audit/modules.tsv) and [programme crosswalk](audit/programme.tsv) show where to inspect the calculations, tests and open questions.

- **From a paper result** · Use the [section guide](../paper/README.md) and [exhibit instructions](../paper/exhibits/README.md) to reconstruct a table or plot from the published records. [Reproduction](REPRODUCE.md) covers new runs, installed tests and proof builds.
- **From an equation** · Read the [specification](specification/README.md), follow the [proof map](specification/proof-map.md) and check the assumptions in the [claim register](../verification/dev62/CLAIMS.md). Each guarantee has a particular target and domain.
- **From an application** · Review [scientific validation](SCIENTIFIC_VALIDATION.md), the [security profile](SECURITY_PROFILE.md) and the [original requirements](../verification/dev62/REQUIREMENTS.md). Successful synthetic tests leave questions about field performance open.

## Troubleshooting

| Symptom | First check |
|---|---|
| The CLI says “private integrated research runtime” | This is the inherited help banner. Check the version and import path below. |
| Imports work only from the checkout | Activate the installed environment and remove manual additions to the module search path. Install from the root. |
| A run refuses an output directory | Select a new or empty destination. Keep the previous run for comparison. |
| A camera’s status is unknown | Check the source log. An empty scan and a disabled sensor have different meanings. See [availability](SOURCE_ADMISSION.md). |
| A number is absent or a bound is unresolved | Inspect the status, conditioning probability, support and work limits. See [numerical scope](specification/bounds.md#b6). |
| An older result differs | Match the edition, data selection, comparison metric and environment using [history](history/README.md) and [verification records](../verification/dev62/README.md). |

## Which source am I running?

The default installation includes the [mathematical corrections](../verification/maintenance/README.md) to the paper baseline. The [build backend](../verification/maintenance/ffbbp_maintenance.py) assembles the checked edition in a temporary directory. Installing directly from `runtime/source/` selects an earlier package. Run this outside the checkout in the activated environment.

```bash
python -I -B -c "from importlib.metadata import version; import ffbbp; print(version('ffbbp-runtime')); print(ffbbp.__file__)"
```

Expect `2.0.0.post2.dev61+build20261215.2` and a path inside the installed environment. See the [source manifest](../verification/maintenance/source.json) and [release review](../release/README.md).

[Research history](history/README.md) · [Changelog](../CHANGELOG.md) · [Back to the project](../README.md)
