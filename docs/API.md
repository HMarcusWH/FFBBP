# Installed research API

[Install](INSTALL.md) · [First run](QUICKSTART.md) · [Use your own inputs](OWN_DATA.md) · [All guides](README.md)

To reproduce the quickstart in Python, use the [finite group filter](#finite-group-filter). The count, journal and smoothing examples below each use a different model. Run the commands from the repository root with your installed environment active.

## Which interface returns what?

| Need | Entry point | Result |
|---|---|---|
| Current probabilities from two simultaneous sensor streams | [`ffbbp epoch-demo` or `ffbbp epoch-infer`](QUICKSTART.md) | Marginals, group statistics, trace and run digests |
| Inspect each possible current state or correct one report in Python | [`ExactGroupFieldFilter`](#finite-group-filter) | Joint state rows, current probabilities and correction history |
| Probability of a censored count | [`ffbbp.dev61_count`](../verification/dev61/runtime/ffbbp/dev61_count.py) | One binary64 probability |
| Inspect or correct all paths in the registered two-epoch model | [`ffbbp.dev61_posterior`](../verification/dev61/runtime/ffbbp/dev61_posterior.py) and `ffbbp.n30_durable_replay` | Joint path matrix, conditional operator distributions, revision and receipt |
| Bound association loss with a joint acquisition clock | [`ffbbp.dev61_bounds`](../verification/dev61/runtime/ffbbp/dev61_bounds.py) | Rational intervals, approximate paths, smoothed state laws, work and provenance |
| Reserve a local computation | [`ffbbp.work_control`](../runtime/source/ffbbp/work_control.py) | A resource reservation and a settlement record |
| Exercise the separate local service | [`ffbbp.api`](../runtime/source/ffbbp/api.py) and [operations guide](SECURITY_PROFILE.md) | Health and signed local analysis receipts. The HTTP result is an aggregate view. |

The examples use the **installed** versions of these modules. The [assembler](../verification/maintenance/ffbbp_maintenance.py) applies the [maintenance corrections](../verification/maintenance/README.md) to a temporary copy of the DEV61 research runtime.

## Finite group filter

The [complete Python example](OWN_DATA.md#change-camera-b-at-epoch-1) loads the quickstart JSON files, changes one report and inspects the posterior. Import these classes from [`ffbbp.multisensor_group`](../runtime/source/ffbbp/multisensor_group.py).

| Call | How to use it |
|---|---|
| `FiniteGroupFieldModel.from_dict(spec)` | Load the full contents of `model.json`. Use the same model for all epochs in one experiment. |
| `PhysicalEpoch.from_dict(row)` | Parse one element of `epochs.json`. Include all configured sensors, including any inactive ones. |
| `engine = ExactGroupFieldFilter(model)` | Create one filter per experiment. The default limits are 5,000 predicted states and 1,000,000 transition entries per epoch. |
| `engine.run(epochs, algorithm="A")` | Apply each epoch in order and return the current summary. Algorithm A enumerates mark origins. B uses polynomial convolution. Both target the same law. |
| `engine.update(epoch, algorithm="A")` | Add one epoch to an existing filter. Returns that epoch’s predictive likelihood. An identical retry is a no-op returning 1.0. |
| `engine.result()` | Obtain the current summary after at least one successful update. The CLI writes this dictionary to `posterior.json`. |
| `engine.posterior_as_rows()` | Inspect each retained current state and its probability in Python. |

Each row gives a `field_index`, a vector of `entity_states` in model order (−1 means absent), a `group_partition` of live slot indices and a `probability`. For example, `((0, 1),)` puts the first two slots together. The full row probabilities sum to one up to numerical error.

In `pairwise_group`, `p_exist_and_cogroup` gives the probability that both entities exist and form one group. Use `p_cogroup_given_both_exist` only when `p_both_exist` is positive. When `p_both_exist` is zero, the conditional probability is undefined. Expect Python `None` or JSON `null`. With a single entity there are no pairs.

### Correcting a report

For a correction in the **same** filter, construct an `ObservationOpportunity` with the original `source_id` and `event_id`, a higher revision and the digest of the updated source. Call `engine.correct(source_id="camera_b", event_id="B1", replacement=op)`. The default `lag=3` allows corrections up to three epochs behind the latest epoch. The filter rebuilds from the original sequence with the replacement in place, using algorithm A. It returns `True` for a new correction and `False` for an identical retry. Inspect `engine.result()["revision_history"]` for the change.

This filter holds its history in memory. The [persistent journal](#revision-replay) below belongs to a separate synthetic experiment.

### Diagnosing a refusal

- **Repeated source within one epoch.** Put all marks from one exposure into one opportunity. Several exposures require a justified joint law. A revised event uses the correction route above.
- **Unknown availability.** Recover whether the sensor was active. [An active empty scan and an inactive sensor](OWN_DATA.md) imply different likelihoods.
- **No numerical result.** The filter raises `NumericInconclusive` if the computed evidence is zero or nonfinite. Check the model support and numerical range. A `BudgetExceeded` exception means the calculation exceeded its limits. Catch these before their base class `Refusal` from `ffbbp.common`. If a batch fails midway, earlier successful epochs remain in the filter.

Run `python -I -B docs/examples/check_inputs.py -v` to check the tutorial, input refusals, undefined conditioning and a correction. For the other six [installed examples](examples/verify.py), run `python -I -B docs/examples/verify.py -v`.

## Count tail

```python
from ffbbp.dev61_count import poisson_two_or_more

p = poisson_two_or_more(1e-16)
print(f"{p:.3g}")  # 5e-33
```

This is the probability of at least two events for a Poisson rate, with overflow recorded as one atom. At this rate subtracting the first two probabilities from one can lose the entire tail. The implementation uses positive terms for rates through one. It requires a finite positive rate and a normal binary64 result strictly below one. Zero triggers `ValueError("invalid count rate")`. At `1e-200` the mathematical probability is positive but its binary64 representation is unresolved. A `ValueError` preserves that distinction.

## Revision replay

This N29 experiment uses a separate two-epoch law with continuous marks and a terminal measurement. Run the full example with `python -I -B docs/examples/verify.py Examples.test_revision -v`. The following excerpt shows the transaction order. The seed fixes a two-epoch synthetic experiment. Keep the complete tokens separately from the journal for later checks.

```python
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from ffbbp import dev61_posterior as post
from ffbbp import n29_variable_hgco as law
from ffbbp.n30_durable_replay import RevisionJournal
from ffbbp_research_reference.n29_independent_generator import generate

case, *_ = generate(index=0, seed=5)
with TemporaryDirectory() as work:
    path = Path(work) / "generated.sqlite"
    with closing(RevisionJournal.initialize(path, case)) as journal:
        _, initial = journal.snapshot()
        original = post.commit_posterior(journal, initial)
        value = law.make_op("H", 0, "A", "ACTIVE", "SINGLE", mark=0.15)
        current = journal.apply("late-H", "H:0:A", 1, "CORRECT", value, initial)
        revised = post.commit_posterior(journal, current)
    with closing(RevisionJournal(path)) as journal:
        journal.verify_external_anchor(current)
        post.verify_posterior(journal, current, revised)
        earlier = post.replay_archived(journal, current, initial)
        if earlier != original:
            raise ValueError("Archived posterior differs")
        print(earlier["full_joint_entries"], revised["full_joint_entries"])
        summary = post.association_bounds(journal, current, retain=2, factor_ppm=10_000)
        print(summary["origin_histories"], summary["nominal_joint_tv"])
```

The first line reports 10,000 original path entries and 26,800 revised entries. The second reports three origin histories and a nominal total variation distance of approximately 0.251168, printed as a fraction. The [paper baseline](../verification/maintenance/README.md) gives 0.251157 at this seed. Correcting the Gaussian generator covariance changed the simulated operator reading. The [example test](examples/verify.py) independently sums all 26,800 path masses by origin to verify the loss.

Changing the first H observation from a scheduled missing report to a single mark affects physical epoch 0 at time 100. Both epochs, including time 101, are recomputed. The new journal generation is 1. The source revision and posterior commit are separate transactions. A successful correction alone leaves no current committed result.

### Read the full posterior

For the initial input the joint matrix has 10,000 entries. The row label encodes the first epoch's state and origins, the column label the second epoch's state and origins. For `table = revised["path_law"]`, entry `table["probabilities"][i][j]` is the joint probability of row `i` and column `j`. Use `state_fields` to interpret state vectors. The terminal field and nuisance identify one of four mean and covariance pairs in `conditional_operator`. Their mixture weights come from summing all paths ending in each terminal class.

- `commit_posterior(journal, token)` checks the pinned current generation, compares every path against the reference and commits a verified receipt. This is a binary64 reconstruction with comparison tolerance `1e-12`.
- `replay_posterior(journal, token)` requires a receipt at the current generation. `replay_archived(journal, current_token, earlier_token)` additionally requires a strictly earlier committed prefix of the same chain. Both reconstruct from the sources.
- `verify_posterior(journal, token, posterior)` returns `True` for the canonical current JSON record. Even a change to one mass or Gaussian component raises `Refusal`. The numerical comparison tolerance used during generation does not relax this record check.
- `association_bounds(journal, token, *, retain, factor_ppm=0)` groups paths by the two epochs' H origins. Choose an integer `retain` from 1 through 81 and an integer radius from 0 through 999,999 parts per million. The example retains two of three origin histories. Its 10,000 ppm radius is an assumed 1% multiplicative perturbation per active bundle. `nominal_joint_tv` is the discarded share of the issued weights. `target_joint_tv_upper` depends on that assumption and unchanged support.

For errors, catch `StaleGeneration` and `JournalCorrupt` before their base class `Refusal` from `ffbbp.n30_durable_replay`. Review the new head before resubmitting stale work. Stop using a journal whose provenance fails. See [source admission](SOURCE_ADMISSION.md) for action and revision rules.

## Empty scan example

This example infers an earlier state using a later observation. Run `python -I -B docs/examples/verify.py Examples.test_smoothing -v`. The function `two_epochs(marks)` in [verify.py](examples/verify.py) builds a finite law with one possible emitter. It is initially present with probability 1/2 and stays in the same state. At the second epoch, a present emitter reports with probability 3/4. Independently there are zero or one clutter marks with equal probabilities. All marks share one symbol.

| Input to `two_epochs` | Observation | Smoothed probability of presence at the first epoch |
|---|---|---|
| `None` | No scan and no entry in the acquisition map | 1/2 |
| `[]` | Active scan with zero marks | 1/5 |
| `[0]` | Exactly one mark, origin uncertain | 1/2 |

For an empty scan, the likelihoods for absence and presence are 1/2 and 1/8 respectively. With equal priors, the second is one fifth of their sum. For one mark, the origin and state jointly have masses 1/2 for absence with clutter, 1/8 for presence with clutter and 3/8 for presence with detection. Keeping one origin per state loses 1/8. Keeping just the best complete path then leaves 1/2 of the original total. The two reported losses overlap.

### Smoother contract

Call `association_smoothing(request, *, association_width=16, beam_width=64, max_work=500000)`. The request has four fields, `schema`, `history`, `scans` and `clocks`. Use integers or rational strings for probabilities. Each acquisition map covers exactly the scans in the request. Each history observation is `{"kind": "missing"}` because all evidence enters through scans. The [input law and limits](../verification/dev61/BOUNDS.md) include categorical marks, finite or Poisson clutter, interval inputs and multiple joint clock hypotheses.

Read the target intervals separately from the normalized approximate path weights. The initial prior occupies `smoothing[0]`. For the example, `smoothing[1]` and `smoothing[2]` cover the first and second physical epochs. A late report requires a complete updated request. The horizon covers all supplied epochs, at most 128. A report acquired after its recorded arrival, exhausted work budget or insufficient evidence floor raises `CertificationRefusal`. The [bound derivation](specification/bounds.md#b4) describes its scope.
