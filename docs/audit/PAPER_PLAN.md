# Plan for the FFBBP paper

The [revised article](../../paper/current/FFBBP.pdf) and [reproduction guide](../../paper/current/README.md) supersede the planning references below. This document records the earlier audit.

**Working title** — *What can shared observations tell us about a group? Identifiability and approximation in latent-field tracking*

**Proposed claim.** In explicit finite models, a shared physical cause and a measurement effect can agree on the law of every observed sequence while disagreeing on physical synchrony. A specified probe can separate them. For a chosen model, a distinct analysis can bound the effects of approximating its posterior on histories. The paper should show exactly when each argument works and where it stops.

The existing [preprint](../../paper/FFBBP_2_0_MASTER_PAPER.pdf) remains the version of record for this audit. Preserve it and its [exhibits](../../paper/exhibits/README.md). Draft the new manuscript against a pinned corrected build, regenerate results that depend on changed calculations, and assign each result to one build. The [audit](README.md) identifies the affected computations.

## The reader's route through the main paper

Aim for 15 pages before references. Keep the notation for the physical state, common field, measurement nuisance, clock, origin assignment, observed report and estimand stable throughout.

| Pages | Reader's question | Argument and evidence |
|---|---|---|
| 1–2 | Why can a confident tracker be wrong? | Open with the stay/switch example. Add the identical adjacent pairs in the 0011 construction. Distinguish a path query from a sequence of one-time queries. State the two contributions and their finite scope. |
| 3–4 | What exactly was observed? | Use one two-sensor example to introduce the joint history and its observation kernel. Give the dominating measure for unordered returns. Marginalize a shared nuisance only after multiplying conditionally independent sensor terms. Separate missing, unavailable and observed empty. Contrast exclusive partitions with overlapping continuous memberships. |
| 5–7 | Can these observations identify a physical cause? | Define an estimand constant on observational equivalence classes. Prove the reachable-subspace test, giving its initialization, invariant and stopping rule. Show identical observations with different physical agreement, then the separating probe. Distinguish the changed observation interface from changing the physical transition. |
| 8–9 | How much can a test or predictor learn? | Present the exact three-epoch rival study. Give the sample spaces, priors, optimal randomized test and a proper predictive score. Plot a point at size 0.05. Reconcile useful forecasts with unresolved attribution. Give the all-horizon and three-epoch models different names. |
| 10–11 | How much does computation change the result? | Explain why prediction may contract TV while conditioning amplifies it. Give the 500-fold witness and a rescaling control. Present the retained-set calculation as a lemma, then the usable inequality with an independently computed omitted-weight bound and an approximation term inside the retained set. |
| 12–13 | Can a discrete choice and a continuous effect be bounded together? | Show the exact polynomial experiment below. Explicitly connect the observation factor to a shared scalar amplitude and the history index to origins. State conditional inputs for the distinct Gaussian and Poisson reference. |
| 14–15 | Where do the guarantees fail? | Plot the measured error, certified ceiling, refused cases and work against horizon and width. Show the rare-clutter regression. Close with the assumptions for transferring a result to another measurement interface. Consolidate scientific limitations here. |

## Three experiments to finish before writing the abstract

### 1. Identification under a changed observation interface

Use [the rational counterexample](../../runtime/source/ffbbp/e7_s7_causal_counterexample.py) and [the exact finite comparison](../../runtime/source/ffbbp/advance_science.py). Supply the matrices and priors in a machine-readable supplement. Verify closure of the reachable span and its zero output at every basis vector. Report the full interface, the unavailable sensors, the two-probe event and its complement. The particular event gap of 1/16 and the full four-channel TV of 3/16 describe different comparisons.

Include a minimal reporting example from [the independent selection calculation](../../runtime/source/scripts/verify_e7_e3g_a_independent.py). Let $q$ denote the probability of no return. Let $r_0,r_+$ denote the probabilities of reporting an empty and a nonempty return. The visible probabilities are $(qr_0,(1-q)r_+,1-qr_0-(1-q)r_+)$. The triples $(1/2,4/5,1/5)$ and $(4/5,1/2,1/2)$ both give $(2/5,1/10,1/2)$. This statement concerns the coarsened categories only. Use it to decide which measurements an external study must retain.

### 2. A worked bridge from continuous amplitudes to retained histories

**New executable exhibit.** Give the source of each report a latent binary label, object or clutter. Let a shared amplitude $\theta$ have a uniform prior on $[0,1]$. Two available channels independently select the object with probability $\theta$ conditional on this amplitude. The observed positive mark has probability $3/4$ under the object and $1/4$ under clutter. Both marks are positive. Specify two separate opportunities, so an object can contribute once to each channel.

For a fixed origin history with $k$ object labels, its joint unnormalized integrand is

$$
w_h(\theta)=(3\theta/4)^k((1-\theta)/4)^{2-k}.
$$

The four integrals in order OO, OC, CO and CC are $3/16,1/32,1/32,1/48$. Their sum is $13/48$. Dropping CC removes exactly $1/13$ of the posterior. Using only its maximum integrand $1/16$ and the retained integral $1/4$ gives the conservative bound $1/5$. This calculation illustrates how to obtain a bound before integrating the dropped component.

The [executable calculation](bridge.py) compares independent Beta integrals with the repository’s Bernstein product and cell integration routine. It checks all four masses, conditional means, interval containment and normalized TV using rationals. Next, replace explicit enumeration with a prefix bound over discarded subtrees. Count visited prefixes, retained leaves and bound evaluations. If that computation still requires exhaustive traversal, identify it as a small-model reference.

This is a compact polynomial reporting law. A Gaussian field with a log-linked Poisson observation requires different enclosures. Give the [actual conditional reference](../../runtime/source/ffbbp/p1p2_r80_ref_a.py) its own diagram showing origin weights, conditional Gaussian parameters, projected count tilt and mixture reconstruction. List the upstream intervals needed by the last two steps.

### 3. Conditioning and pruning across horizons

Begin with the [107-history reference](../../paper/examples.py). Confirm support, evidence, early-clock probability and all four pruning settings. Vary horizon, beam width, origin cap, clutter rate, detection probability and rarity of the observed event on a predefined feasible grid. Keep an unpruned small reference at matching inputs. Use fixed seeds for stochastic comparisons and store attempted cases including timeouts.

| Quantity | Purpose |
|---|---|
| Actual full-history TV and target event error | Separate loss in the joint law from loss in a particular query. |
| Excluded mass and within-retained approximation | Identify the source of the error. |
| Evidence lower bound and interval width, relative to likelihood scale | Distinguish conditioning difficulty from arbitrary units. |
| Usable ceiling below one, saturated ceiling, or numerical refusal | Count all outcomes in the denominator. |
| Work by category, active frontier and peak memory | Show when the bound costs as much as the reference. |

Include exact reruns after common positive likelihood scaling, an unchanged-model correction replay, a zero-support control and the $10^{-18}$ clutter case. If the bound frequently saturates, publish the regime and restrict the conclusion accordingly. No realistic-horizon claim follows from three epochs.

## What moves out of the main text

| Destination | Content |
|---|---|
| Mathematical appendix | Full state spaces, set densities, common nuisance and clock factorizations, model priors, origin conditionals, filtering and smoothing recursions, limitations of posterior-family closure, particle support, variational objectives, finite contraction and Bernstein derivations. |
| Numerical appendix | Independent calculations, covariance basis check, exact versus binary64 group coefficients, scalar tilt and interval widths, terminal-count enclosures and failed refinements. Give each result its input law, precision, arithmetic assumptions, denominator and stopping criterion. |
| Formal companion | [51 statement entries](statements.tsv), their hypotheses and exact referenced declarations. Distinguish strict, analytical and later finite editions. Explain alternative proof bodies. State which continuous and implementation steps remain outside formal verification. |
| Software companion | Installation, data contracts, execution routes, admission decisions, resource accounting, source registers and reproducible commands. Keep historical timing tables, host effects, package hashes and test totals here. |
| Study limitations | Distinguish competing explanation models from a game against an optimizing adversary. Describe distance disclosure and any bounded release mechanism at its actual adjacency and composition scope. Omit general adversarial robustness and privacy claims from title and abstract. |

### Resolve the 29 requirements without a direct claim link

Use the [complete programme crosswalk](programme.tsv) to follow the evidence and outstanding acceptance conditions. A direct claim link is an editorial relationship. It confers no qualification.

- Add explicit scientific treatment of B010, B013, B017, B030 and B033. Show the generator, shared nuisance, nonexclusive influence weights, competing-model priors and conditions for a valid intervention.
- Document B002, B008, B036–B039, B041–B043, B047, B049 and B059 in the software companion. Identify which adapters were actually exercised and which require external resources.
- Put B044–B046, B052–B056, F004 and F006 in the evidence and open-study register. Keep proposed datasets and experiments separate from completed measurements.
- Track B065 and B066 in editorial production. A new manuscript requires a revised section crosswalk, archive and build record. Record any departure from the historical 31-section brief.

## Submission checks

1. Match each theorem to assumptions, proof and either a formal declaration or a written derivation. Distinguish a standard identity, an original construction and a numerical result. Compare novelty claims with the primary literature before submission.
2. Regenerate affected simulations after the covariance fix. Run the predeclared stress grid, including failures. Recheck all numerical labels against generated data. Use paired workload counts and distributions if timing is discussed.
3. Build the LaTeX twice from a clean checkout. Inspect the PDF visually at every equation, table, caption and page break. Check extracted text separately for missing symbols, signs, interval endpoints, subscripts, command spacing and ligatures. Keep a rendered comparison of the critique's flagged locations.
4. Execute the exact commands printed in the manuscript in a fresh environment. Rebuild all tables and figures, verify source hashes, validate citations and links, and review which of the [programme decisions](../../verification/dev62/REQUIREMENTS.md) remain open.
5. Freeze the manuscript, companion, evidence manifest and version together only after these checks. Preserve the earlier PDF under its original revision.
