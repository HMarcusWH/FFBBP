# How FFBBP computes and checks a result

[Documentation](README.md) · [Model families](MODEL_FAMILIES.md) · [API](API.md) · [Mathematical specification](specification/README.md)

Two sensors observe the same population at the same time. Should the population advance twice? In the [finite group filter](../runtime/source/ffbbp/multisensor_group.py), the physical state and shared field advance once per epoch. Each active, conditionally independent sensor then contributes its own likelihood for the counts it observed. This is how four sensor opportunities fit into two epochs.

## Follow an observation

The [two-epoch example](QUICKSTART.md) computes a joint posterior, the distribution over possible states after conditioning on the observations. It preserves uncertainty about which entities exist, where they are, which belong together and what the shared field is. For replay, save the model and all observations in order. Separate posterior means cannot recover those dependencies.

```mermaid
flowchart TD
    A["Source records and revisions"] --> B["Check inputs"]
    M["Model and observation law"] --> B
    B --> C["Construct the joint law"]
    B --> P["Optional proposals"]
    C --> D["Compute the posterior"]
    P -->|"Guide search"| D
    D --> E["Inspect estimates or bounds"]
    C --> F["Reference calculation"]
    E --> G["Compare on the same target"]
    F --> G
```

The diagram shows the roles available across the research models. The finite demo enumerates states directly. Other models can use [graph proposals](../runtime/source/ffbbp/u06_graph_proposal_contract.py) to select candidates. Reusing the same observation both as a likelihood and as a second independent measurement derived from that proposal would count it twice.

| Role in the model | What the implementation represents | Example |
|---|---|---|
| **H** · physical histories | Histories conditionally independent given the shared field and nuisance history | [Finite reference](../runtime/source/ffbbp/reference.py) |
| **G** · groups | Dependence among entities, including alternative group partitions | [Joint group filter](../runtime/source/ffbbp/multisensor_group.py) |
| **C** · counts | Exposure and the probability of reported events, including censoring | [Count laws](../runtime/source/ffbbp/u07_count_laws.py) |
| **O** · observation operators | How a measurement depends on latent quantities and noise | [Operator laws](../runtime/source/ffbbp/u07_operator_laws.py) |

A model specifies which roles coexist, the shared field and nuisance variables, and which measurements are conditionally independent. The [source admission guide](SOURCE_ADMISSION.md) explains how to preserve source identity when processing revisions and derived data.

## Read the result in its own model

**Finite group example.** The [fixed-slot model in M3](specification/model.md#m3) describes how entities appear, move and form groups. By default, `ffbbp epoch-demo` takes the enumeration route in [the CLI](../runtime/source/ffbbp/cli.py). It saves the model, physical epochs, posterior and a run record. `ffbbp epoch-infer` can replay those inputs. The calculation uses binary64 arithmetic. The enumeration covers the specified finite states, while the output explicitly says `NOT_INTERVAL_CERTIFIED`.

**Two-epoch H/G/C/O reference.** The [generator correction](../verification/maintenance/patches/generator.patch) restores the specified operator covariance. Reuse an identical saved input when comparing old and new inference. Regenerate draws to study calibration under the corrected law. The [N29 model](../runtime/source/ffbbp/n29_variable_hgco.py) combines a physical and group history with H and C returns and a terminal Gaussian measurement model. The [observation law in M5](specification/model.md#m5) distinguishes three cases. For a count opportunity, `UNAVAILABLE` gives a factor of one. A `SCHEDULED_MISSING` report contributes the modeled probability of missing the report. An active `EMPTY` observation contributes the probability of observing and reporting zero. A count of two or more maps to one censored event. The [DEV61 count calculation](../verification/dev61/runtime/ffbbp/dev61_count.py) preserves small positive tail probabilities and refuses a tail that it cannot resolve.

**Finite association smoother.** [The smoothing implementation](../verification/dev61/runtime/ffbbp/dev61_bounds.py) takes an explicit history, ordered marks and a finite distribution over acquisition times. It applies a scan at the hypothesized physical time, even when the report arrived later. Its assumptions include a clock prior independent of the physical path. If delays depend on the state, that dependence needs its own model.

The smoother reports which mass could be lost by choosing associations and which could be lost after retaining complete trajectories. The latter calculation already includes the association selection. Adding the two loss intervals would double count some omissions. Read `joint_tv_upper` for the total variation bound on the joint finite path law. The [derivation and enumeration example](../verification/dev61/BOUNDS.md) show how the bound depends on supplied probability intervals and a positive evidence floor.

## Follow a correction

The [N30 journal](../runtime/source/ffbbp/n30_durable_replay.py) stores a synthetic N29 source history. The caller retains a token identifying the expected revision. A correction supersedes the earlier observation at its [source slot](specification/model.md#m2). FFBBP rebuilds the two-epoch law using the resulting set of observations.

```mermaid
flowchart TD
    A["Baseline and source events"] --> B["Reconstruct a generation"]
    T["Externally retained token"] --> B
    B --> C["Check path probabilities and Gaussian components"]
    C --> D["Commit verified receipt"]
    D --> E["Read back and compare"]
    A --> F["Replay committed history"]
    T --> F
    F --> G["Check reconstructed posterior against receipt"]
    D --> G
```

The [posterior API](../verification/dev61/runtime/ffbbp/dev61_posterior.py) returns a matrix over pairs of physical states and observation origins, together with the conditional Gaussian components. A repeated commit checks the entire stored receipt. To inspect a previous generation, `replay_archived` requires the current token and a token for an earlier committed prefix of the same history. The current head stays in place. The [replay tests](../verification/dev61/tests/test_posterior.py) exercise the distinction between matching summaries and matching complete paths.

A run directory from `epoch-demo` and an N30 database serve different purposes. The first holds files for a finite group calculation. The second records changes to the N29 source history. Keep each journal with the implementation that created it. The [security profile](SECURITY_PROFILE.md) describes the limits of local verification.

## How the package is built

The root [project file](../pyproject.toml) selects the maintenance backend. The [edition builder](../verification/maintenance/ffbbp_maintenance.py) starts from the [original DEV61 runtime](../verification/dev61/source.json), applies the reviewed changes in a temporary copy and compares the resulting file inventory with the [maintenance manifest](../verification/maintenance/source.json). The backend builds the distribution from that copy. A direct reading of `runtime/source/` alone misses these changes.

For example, the N29 and N30 paths above identify the inherited code. The [count and journal changes](../verification/dev61/tails.py) are applied during staging. To examine what actually enters the candidate, run these commands from the repository root in the [reference environment](INSTALL.md).

```bash
work=$(mktemp -d)
python -I -B verification/maintenance/ffbbp_maintenance.py --stage "$work/source"
```

Compare `$work/source/ffbbp/n30_durable_replay.py` with the inherited source. Keep that temporary tree outside the import path when testing the installed package. The [distribution checks](../verification/dev61/distribution.py) compare builds and exercise the installed package from an empty directory.

## What verification establishes

| Question | Where to check |
|---|---|
| Does the implementation reproduce this synthetic result? | [Reproduction guide](REPRODUCE.md) and [DEV61 checks](../verification/DEV61_ENGINEERING.md) |
| Which finite law and assumptions support a bound? | [Specification](specification/README.md), [current-marginal correspondence](../verification/DEV59_CORRESPONDENCE.md) and [joint-history argument](../verification/DEV60_JOINT.md) |
| What did the Lean kernel check? | [Formal evidence history](history/README.md#mathematics-and-review) and the [statement register](../verification/register/BATCH12_46_STATEMENT_RECONCILIATION.json) |
| How far do the scientific claims extend? | [Validation guide](SCIENTIFIC_VALIDATION.md), [evidence](../verification/dev62/README.md) and [open decisions](../RESEARCH_STATUS.md) |

A mathematical result applies under its stated hypotheses. Matching a reference fixture gives evidence about that implementation and input. External calibration and independent evaluation require separate observations.
