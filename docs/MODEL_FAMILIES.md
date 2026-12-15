# Select a model family

Choose the question first. The same sensor record can support several scientific questions, each with a different required population, observation model and measure. In particular, a reported count can inform a rate even when individual identities are unobservable.

| Question | Family | State and assumptions | Executable reference |
|---|---|---|---|
| Which histories could have generated the returns? | **H** | Objects with birth, survival and motion. Conditional independence given a common field and nuisance history is a premise of particular H solvers. | [Finite reference](../runtime/source/ffbbp/reference.py), [Gaussian multi-return PMBM](../runtime/source/ffbbp/gaussian_multireturn_pmbm.py) |
| Could entities exist together, form groups or change membership? | **G** | The current live set, its partition and interacting transition law. Membership histories matter for split and merge questions. | [Exact group filter](../runtime/source/ffbbp/multisensor_group.py), [variable-cardinality reference](../runtime/source/ffbbp/variable_group_reference.py), [particle solver](../runtime/source/ffbbp/variable_group_smc.py) |
| How frequent are events under measured exposure and reporting? | **C** | A count intensity, exposure, reporting process and mark law. Some observations are censored. | [Count laws](../runtime/source/ffbbp/u07_count_laws.py), [shared C/O reference](../runtime/source/ffbbp/u07_joint_reference.py) |
| Which latent quantities could explain a sensor reading? | **O** | A measurement operator acting on a latent quantity. A static inverse problem can have a single latent variable and no motion law. | [Operator laws](../runtime/source/ffbbp/u07_operator_laws.py), [shared Gaussian prior](../runtime/source/ffbbp/u07_joint_reference.py) |

## Select the target and approximation together

- **Current existence or grouping.** The [two-epoch example](QUICKSTART.md) enumerates a finite joint field and population. It reports the posterior at the current epoch. The transition acts once per physical epoch. A posterior over complete assignments cannot be reconstructed from current group probabilities alone.
- **Two-epoch H/G/C/O dependence.** For the specific synthetic N29 law, use [full posterior replay](API.md#revision-replay). The discrete path labels include both epochs and origins. Terminal field and nuisance values select conditional Gaussian moments for the operator. The journal binds observations and source revisions to that law.
- **Association loss and uncertain acquisition.** The [finite smoother](API.md#empty-scan-example) accepts a supplied finite history and a joint distribution over clock scenarios. State labels must preserve all dependencies needed for transitions and observation factors. It reports smoothed probabilities across the supplied horizon and bounds for the complete labelled paths. Its ordered-list observation measure differs from the CLI demo's categorical counts.
- **Gaussian multi-return tracking.** The conditional Poisson multi-Bernoulli mixture (PMBM) route uses specified birth, detection, clutter and measurement laws. Introducing interaction or averaging over an unmodeled common field can invalidate the closure argument. Check [I4](specification/inference.md#i4) before applying it.
- **Larger interacting systems.** Sequential Monte Carlo (SMC) samples joint states and may retain ancestry. Compare to a matched small reference before increasing population or horizon. Record proposal support, resampling, retained histories and seed variation. For past states distinguish [ancestral and backward smoothing](../runtime/source/ffbbp/interacting_group_smoothing.py).
- **Continuous effects.** The [continuous influence reference](../runtime/source/ffbbp/continuous_influence_reference.py), its [SMC approximation](../runtime/source/ffbbp/continuous_influence_smc.py) and a finite quantized law answer different numerical questions. An enclosure for a supplied finite law requires an additional justified transport argument to cover a continuous target.

## Work through a selection decision

A sensor issues a report of zero returns over a known exposure. If the quantity of interest is the aggregate rate, choose a C model that includes observation probability, exposure and reporting. If you also need probabilities of individual survival, specify an H or G population, missed detections and clutter. Reusing the same aggregate count as a second independent observation would change the posterior.

An additional calibration reading might constrain a shared nuisance variable. Include the O likelihood and integrate over that shared variable once. The [joint model](specification/model.md#m5) provides one worked construction. Arbitrary composition of standalone profile outputs needs a separate derivation.

## Before interpreting a result

Record the observation measure, what “missing” means, the sampling unit, the physical horizon and the guarantee actually returned. Compare likelihoods only on compatible experiments and measures. For external interpretation continue to [source admission](SOURCE_ADMISSION.md), [mathematical specification](specification/README.md) and [scientific validation](SCIENTIFIC_VALIDATION.md).
