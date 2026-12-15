# What can shared observations tell us about a group? Identifiability and approximation in latent-field tracking

**Marcus Hermansson · Revised research preprint · 15 December 2026**

16 pages of results and four pages of appendices and references

[Read the revised paper](current/FFBBP.pdf) · [LaTeX](current/FFBBP.tex) · [Reproduce the results](current/README.md) · [User manual](../USER_MANUAL.md)

Two instruments can agree because two objects share a physical cause or because the instruments share a disturbance. How much more can we learn by adding a measurement? And how much of that information survives when the inference algorithm discards possible histories?

The revised paper follows these questions through exact finite examples, a continuous amplitude integrated by two methods and a clock experiment with uncertain origins. It uses the [corrected runtime](../verification/maintenance/README.md). [The software companion](current/README.md) links each calculation to its assumptions, script, data and checks.

## Citation

Hermansson, Marcus (2026). *What can shared observations tell us about a group? Identifiability and approximation in latent-field tracking*. FFBBP, DEV62 revised research preprint. [PDF](current/FFBBP.pdf)

For software use [CITATION.cff](../CITATION.cff) and include your exact Git revision. The original paper below remains available for its historical methods, benchmarks and evidence. Its section numbers belong to that edition.

---

## FFBBP: A Composite Bayesian Runtime for Latent-Field Inference Under Uncertain Association, Adversarial Deception, and Privacy Constraints

Marcus Hermansson · Research preprint · DEV62 · 15 December 2026 · 47 pages

[Read the paper](FFBBP_2_0_MASTER_PAPER.pdf) · [Download the PDF](FFBBP_2_0_MASTER_PAPER.pdf?raw=1) · [Find a section in the code](SECTIONS.md) · [Rebuild the exhibits](exhibits/README.md) · [Citation](#original-citation)

**Post-publication audit.** The PDF describes the original runtime. Read the [mathematical corrections](../docs/audit/README.md) before interpreting the simulation, pruning and verification results. The [rewrite plan](../docs/audit/PAPER_PLAN.md) identifies the results to retain, repeat and qualify. Both [builds](../verification/maintenance/README.md) are available from the checkout.

Can two trackers agree on every position distribution and still disagree about the trajectory? Yes. Imagine that an object is equally likely to be on the left or the right at both observations. In one model it always stays where it started. In another it always switches sides. The snapshots agree, yet the models give opposite answers to the question of whether the object moved.

FFBBP keeps the observation times, possible origins of each report and physical states together in a history. The paper asks how much the answer can change when a computation keeps only some histories.

## Choose a reading path

| I want to understand… | Start in the paper | Follow the calculation |
|---|---|---|
| Which explanations compete for a report | §§3–9 on clocks, groups, counts and fields | [Joint law and observation measures](../docs/specification/model.md) |
| What the algorithms compute | §§10–16 on filtering, proposals, corrections and identifiability | [Inference and replay](../docs/specification/inference.md) · [What observations can distinguish](../docs/specification/interpretation.md) |
| When a bound applies | §§17–23 on contraction, truncation and polynomial cells | [Error bounds](../docs/specification/bounds.md) · [Counterexamples](../docs/specification/check.py) |
| Which results have formal support | §24 and Tables T1–T2 | [Proof map](../docs/specification/proof-map.md) · [Correspondence checks](../verification/DEV59_CORRESPONDENCE.md) |
| What was measured | §§25–28 and Tables T3–T11 | [Reconstruct a number](exhibits/README.md#read-one-result-from-start-to-finish) · [Timing trials](../verification/dev62/results/README.md) |
| What remains open | §§29–31 and Table T12 | [Reproduction guide](../docs/REPRODUCE.md) · [Scientific assessment](../RESEARCH_STATUS.md) |

## Check a result

From the checkout root, check all 14 tables and five figure datasets with the Python standard library. The [exhibit guide](exhibits/README.md) shows how to export the data and draw the figures.

```bash
python -I -B paper/exhibits/reproduce.py --check
```

With the [runtime installed](../docs/INSTALL.md), run the [exact arithmetic examples](examples.py).

```bash
python -I -B paper/examples.py
```

**Section 22.** Multiplying a likelihood by three leaves the posterior expectation at 5. The evidence changes from 1 to 3. This is why the calculation must restore the likelihood scale when it reports evidence.

**Section 26.** In three epochs the example generates 107 histories with positive mass. The evidence is 1540033/388800000. The probability of the early clock changes from 1/3 to 355646/1540033. The last column measures total variation from the full distribution over histories.

| Origin limit | Path limit | Histories kept | Total variation |
|---:|---:|---:|---:|
| 1 | 1,024 | 16 | 4540805/13860297 ≈ 0.327612 |
| 2 | 1,024 | 51 | 579955/4620099 ≈ 0.125529 |
| 16 | 5 | 5 | 503233/1540033 ≈ 0.326768 |
| 16 | 1,024 | 107 | 0 |

A large path budget cannot recover an origin discarded earlier. Compare the first and last rows at the same path limit. See [B4](../docs/specification/bounds.md#b4) for the observation convention and the conditions for this comparison.

## Read the test counts

Section 30 uses three views of the same 8,028 historical identities.

- The staged DEV61 run recorded 7,357 passes.
- The [public PR 66 run](https://github.com/HMarcusWH/FFBBP/actions/runs/49549991746) recorded 7,419 passes, 231 failures, 191 errors, 12 skips and 26 unobserved identities. A further 149 needed separate inputs. The [saved counts](source-sweep.json) include the revision and artifact digest.
- Table T12 combines evidence across runs. Its [ledger](../verification/dev62/results/DEV61_CENSUS.json) assigns 7,807 identities to direct or restored evidence, 217 to separate verification and four to historical comparisons.

The runs used different inputs. No single run passed all 8,028. The [74 independent decisions](../verification/dev62/REQUIREMENTS.md) remain open, including evaluation on external data. The [claim register](../verification/dev62/CLAIMS.md) gives the scope and limits of each result.

## Original citation

Hermansson, Marcus (2026). *FFBBP: A Composite Bayesian Runtime for Latent-Field Inference Under Uncertain Association, Adversarial Deception, and Privacy Constraints*. DEV62 research preprint, 15 December. [PDF](FFBBP_2_0_MASTER_PAPER.pdf)

For the software, use [CITATION.cff](../CITATION.cff) and include the revision and installed version. The paper identifies the [code examined](https://github.com/HMarcusWH/FFBBP/tree/f87088bec6d39afe57a0b2b2b40a69ec09126e72) and the [reproduction scripts](https://github.com/HMarcusWH/FFBBP/tree/e388ee558984774a24fe12af4bfc197b81b9d215/paper) separately. The preprint has no assigned DOI. See the [publication scope](../governance/PUBLICATION_SCOPE.md) for reuse considerations.

PDF SHA-256 `208074106b47ee1c05921b82d656087c52223195b5529eb1145e96632279d681`

[Back to the project](../README.md) · [Documentation](../docs/README.md)
