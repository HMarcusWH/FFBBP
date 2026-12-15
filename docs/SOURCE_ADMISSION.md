# Admit observations and corrections

[Map a sensor record](OWN_DATA.md#map-a-record-to-an-opportunity) · [Correct a report](API.md#correcting-a-report) · [Model choices](MODEL_FAMILIES.md)

**Decide what was actually observed before computing a likelihood.** Two features extracted from one return share a physical source. Two sensors can share calibration error. A late report can refer to an earlier state. Each case changes how the joint law should be constructed.

## Check the experiment

1. Select the [model family](MODEL_FAMILIES.md), prior, observation measure, units, physical clock and source profile. Verify permission to use the observations and keep evaluation labels separate. The examples below accept generated data.
2. Identify the physical source, event, acquisition time, available exposure, revision, calibration and observation status. Distinguish the arrival time from the physical epoch. Preserve the observed bytes and their provenance outside the calculation.
3. List shared nuisance variables and derived views. Use a joint factor for dependent observations or explicitly condition on the common variables. Admit a derived proposal only in the role the model allows. A digest identifies a representation. Establishing statistical independence needs evidence about the experiment.
4. Replace a corrected observation once using the [in-memory filter](API.md#correcting-a-report) or the [journal](API.md#revision-replay) for the corresponding model. Invalidate stale results and recompute every affected epoch. Inspect the new and prior posterior separately. Reusing the prior result as an additional measurement would count its information twice.

See [M2, opportunities and clocks](specification/model.md#m2) for the corresponding mathematical assumptions.

## Translate availability using the selected profile

| Observation | CLI epoch model | N29 H or C | Finite association smoother |
|---|---|---|---|
| Sensor known to be unavailable | `INACTIVE`, no marks | `UNAVAILABLE`, no origin, C exposure zero | Omit scan and acquisition entry when absence is uninformative |
| Scheduled report missing under a modeled reporting process | Unsupported | `SCHEDULED_MISSING`, origin retained | Requires an explicit model if missingness carries information |
| Sensor active, zero returns | `ACTIVE` with `marks=[]` | `ACTIVE` with `event="EMPTY"` | Include the scan with `marks=[]` |
| One observed mark | `ACTIVE` with one category (0 or 1) | `ACTIVE` with `SINGLE` and one numeric mark | One ordered mark in the declared alphabet |
| Two or more returns | An unordered multiset of observed categories | Censored as `OVERFLOW_2PLUS` without marks | An ordered list, up to 24 marks |

The CLI [epoch model](../runtime/source/ffbbp/multisensor_group.py) requires exactly one explicit opportunity for each configured source at each epoch. It refuses `UNKNOWN` availability during inference, nonzero clock uncertainty and declarations that violate its conditional independence assumption. Dependencies omitted from the input may go undetected. A mark of `0` is a return in category zero. [Try both cases](OWN_DATA.md) to see how its likelihood differs from an empty list.

## The two-epoch synthetic profile

[The N29 source validator](../runtime/source/ffbbp/n29_variable_hgco.py) checks a specific synthetic model. Start with `generate(index=0, seed=5)` from `ffbbp_research_reference.n29_independent_generator`. It returns a case and ancillary data. Use the first item. The case includes two H and two C bundles at physical times 100 and 101, plus one O bundle at 101. Each contains opportunities A and B. Group membership is latent.

- Call `law.validate(case)` with `ffbbp.n29_variable_hgco` imported as `law`. The two returned values are a family-indexed opportunity map and a five-entry factor ledger. Entirely unavailable bundles have unit likelihood. The posterior's `ancestry` reports the number of active factors.
- For C, a scheduled or active exposure must be positive and at most 5. The absolute value of a single H or C mark cannot exceed 10. Only active O readings contribute Gaussian measurements. Their absolute value cannot exceed 12. O sensor A must remain active.
- Use `law.make_op` to construct a source revision, preserving the slot. Derived candidates refer to an admitted root and use `role="DERIVED_CANDIDATE_ONLY"` and `not_evidence=True`. The test deliberately breaks the latter condition and expects `law.Refusal` for attempted double counting.
- The profile requires `SYNTHETIC_GENERATED_SOURCE_SEPARATED_ONLY` and `SOFT_ONLY`. Replacing a source-class label or computing a new digest cannot qualify external inputs.

## Corrections are ordered by the journal

The [N30 journal](../runtime/source/ffbbp/n30_durable_replay.py) stores a baseline and revision history. The [runnable correction](API.md#revision-replay) uses `journal.apply(event_id, slot, revision, action, op, token)`. Choose a fresh event identifier, 3–72 letters, digits, underscores or hyphens. The slot is `family:epoch:sensor`, for example `H:0:A`. The next revision is exactly `token["revisions"][slot] + 1`.

| Action | Required previous slot | Payload |
|---|---|---|
| `INSERT` | Unavailable | A new admitted opportunity |
| `CORRECT` | Present, including a scheduled missing report | A changed, present opportunity |
| `WITHDRAW` | Present | `None`. The journal removes candidate references that have lost their root. |

A correction to `H:0:A` arrives after physical time 101 in the example. It affects time 100 first. The recomputation covers times 100 and 101. Revision 1 changes the support from 10,000 to 26,800 paths. Compare posterior events by their labelled coordinates, since the matrix dimensions can change. Preserve the returned current token, then commit the recomputed posterior. Replay of a prior generation requires the current token and a separate, previously committed prefix token.

## Admit computational work separately

Run the following checks after installation.

```bash
python -I -B docs/examples/verify.py Examples.test_grant Examples.test_revision -v
```

[The grant example](examples/verify.py) derives factor IDs from the ledger and reserves one reference calculation. `BudgetLedger.admit(proposal)` checks the current generation, the proposal's memory request and available CPU/GPU budgets. The returned `WorkGrant` is `RESOURCE_ONLY`. The example measures process CPU, hashes the report and calls `settle` once. The settlement grants no claim authority.

If work fails, settle the open grant with the measured effort and `disposition="FAILED"` or `"CANCELLED"` as appropriate. An overrun is recorded and raises `BudgetExceeded`. Discard its result. On a source change, `supersede()` retires reservations and advances the generation. The caller coordinates that change with journal updates. This in-memory ledger does not enforce host memory, interrupt workers at deadlines or recover reservations after a crash.
