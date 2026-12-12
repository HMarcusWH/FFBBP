# Finite identifiability and calibration

**Private synthetic research only.** Better forecasts coexist with exact ambiguity in the origin of the shared signal. All 1,331 complete histories and 125 censored histories lead to abstention on a field claim. The separate binary calibration controls check the scoring protocol. They cannot establish calibration on recordings.

Run from the private build root.

```bash
PYTHONPATH=source python3 source/scripts/advance_science.py --verify
PYTHONPATH=source python3 -m unittest discover -s tests -p 'test_science*.py' -v
```

The first command recomputes both studies and compares every byte against `records/science_receipt.json`. Omitting `--verify` prints the receipt. The optional argument `--output FILE` creates a new file and refuses to overwrite an existing one. The design lock in `records/science_design.json` includes the implementation hashes, parents, targets, support, dependence, selection, horizon, stopping and evidence class. It freezes a regression protocol built during development. Prospective registration would need independent custody before outcomes were exposed.

## B030 and B031 — six rivals and distinct questions

The input fixture `records/science_r83_fixture.json` matches the R90 contract byte for byte. Only the first law below uses the unchanged R90 numeric specification. Its interpretation as a field supplies a synthetic hypothesis for this example. R90 itself makes no such assertion.

| World | Generative rule | Prior |
|---|---|---:|
| Field | Shared binary driver, persistence 7/8, informative availability and three marked slots | 3/20 |
| Sensor | The instrument holds the shared driver. Each physical bit is independent and fair, shifting its slot detection probability by ±1/16 | 1/20 |
| Common nuisance | An exogenous common state replaces the interpretation of the driver, with persistence 223/256 | 1/5 |
| Independent | Each slot draws its own fair regime. Availability is an independent fair bit | 1/5 |
| Interaction | Independent baseline with the second slot detection probability increased by 1/16 when the first reports and reduced by 1/16 otherwise | 1/5 |
| Hybrid | Field baseline with the same direct interaction | 1/5 |

All laws use three epochs. Each available slot returns one of absent, high or low. The first two slots represent abstract responses and the third represents clutter. The observation records high and low totals, or only the high total in the censored interface. Unavailable remains an informative atom. A censored zero includes outcomes with low marks.

The sensor mechanism averages the conditional slot probabilities over the two independent signs. The slot probabilities are affine in detection probability, so this gives precisely the field slot law. Independence of the three signs preserves the joint law. The code checks equality of all three-epoch words separately for each interface. The full-law partition has five classes. Each class receives prior mass 1/5 and the aliased class retains odds of 3 to 1 after every word.

A model posterior, the sum over an equivalence class and an identifiable field claim answer different questions. The field indicator differs within a positive-mass class. The field decision is therefore always `ABSTAIN_ALIAS`. Independently, no class crosses the 4/5 reporting threshold in either interface. This last result depends on the bank, priors, threshold and horizon.

### Exact discrimination limits

For complete normalized laws on the same alphabet, overlap is the sum of pointwise minima. Total variation is half the sum of absolute differences. Their sum is one. The equal-prior minimum binary error is half the overlap. For any common rule with false alarm at most 5%, power cannot exceed 5% plus total variation, capped at one.

A second calculation obtains the sharp power at size 5%. Atoms with zero null mass cost nothing, then alternatives are ordered by decreasing likelihood ratio with possible randomization at the last atom. This saturates the linear budget because shifting any positive null allocation from a lower ratio to a higher ratio cannot decrease power. The receipt gives exact fractions for all 15 pairs, with the left entry as the alternative.

| Field compared with | Full TV | Full optimal power | Censored TV | Censored optimal power |
|---|---:|---:|---:|---:|
| Sensor | 0 | 5.0000% | 0 | 5.0000% |
| Common nuisance | 0.003031 | 5.0433% | 0.002799 | 5.0413% |
| Independent | 0.350647 | 25.4550% | 0.330625 | 23.5603% |

Every censored law equals the pushforward of its complete law. Neither variation nor optimal power increased after censorship. The near-equivalence calculation uses the full joint history law. An individual event gap alone would only give a lower bound.

## B032 and B033 — finite reduction and its limits

`source/ffbbp/advance_science.py` expands each synthetic chain to 56 post-emission states. For either value of the driver there is one unavailable state and 27 ordered mark triples. The map q retains the current driver and the ordered triple's observable totals, giving 22 or 10 states. The code calls the inherited `finite_quotient.check_quotient` for every world and interface, then constructs the reduced rows from the exact fractions.

| Premise | Executable check |
|---|---|
| Initial pushforward | Sum initial probabilities for all detailed states mapping to each reduced state |
| Kernel intertwining | For every state x and reduced target b, the sum of K(x,u) over q(u)=b equals K̄(q(x),b) |
| Observation compatibility | The emitted observation is identical throughout each fiber |
| Native agreement | Compare each word's marginal probability and both terminal joint masses against the R90 native enumeration of eight driver paths |

The first three equalities imply matching observable word probabilities by induction. Multiplication by the observed symbol indicator preserves fiber sums, and the next-step kernel pushes them to the reduced distribution. The native calculation independently checks the selected three-epoch baseline. Positive marginal probability allows normalization to a terminal posterior.

The adverse controls fail for specific reasons. Forgetting the marks violates observation compatibility. Forgetting the driver violates transition compatibility. In a changed world the next driver row flips when slot one emitted a high mark. This breaks transition compatibility because the totals discard slot origin. These are mathematical perturbations. Identifying real interventions, field removal and persistence effects needs additional evidence.

The design records the 5bc31d4 public theorem references for odds, factorization, variation and rule perturbation. The Python check addresses the finite hypotheses related to Permansson's KernelIntertwines. There is no Lean proof binding these Python bytes or R90 tables to a concrete theorem instance here.

## B034 — terminal predictive score

The prediction target is availability with at least one high mark at the third epoch, conditioned on the first two observations. The competing forecasts use the same binary counting measure within each interface. The mixture weights each law by its prior and prefix mass. Exact expected Brier loss is integrated over the prior predictive joint law.

| Observation | Mixture loss | Independent loss | Improvement |
|---|---:|---:|---:|
| Complete | 0.18951713 | 0.19601652 | 0.00649939 |
| Censored | 0.18954700 | 0.19601652 | 0.00646953 |

The improvement equals the expected squared difference between the two forecasts. The code verifies this identity exactly and returns rational enclosures with tick size 10⁻¹². This is a model-based calculation. No frame, recording, ELBO or selected point estimate enters it.

## G104 and B057 — fixed-horizon calibration controls

A separate experiment uses a fair latent binary label and a signal correct with probability 0.9. The stratum-specific posterior is 0.1 or 0.9. There are 4,608 planned clusters per signal, each holding three identical copies. The effective count is 9,216 clusters across the two strata, with 27,648 rows per control. Each cluster contributes once. The evaluator refuses partial panels, extra observations, altered copies, reordering and duplicate identities.

The positive control predicts the conditional posterior. The vacuous control predicts 0.5 and always supplies both labels. The reversed control swaps the conditional probabilities. Each control uses the same labels and tie draws. Randomization within each posterior atom gives a ten-bin probability integral transform. A uniform value on 45 discrete points supplies uniform allocation over any atom occupying one, five or nine bins.

For each stratum the protected means are the positive-label rate, coverage, singleton rate, Brier gain and ten bin frequencies. These 14 means are each bounded in an interval of width one. The 84 simultaneous means span three controls and two strata. With independent clusters within each stratum, a two-sided Hoeffding bound and union bound give family error at most 168 exp(−9) at radius 1/32. The code replaces exp(9) by its positive 25-term lower sum and verifies an upper bound below 0.02074. Dependence between controls and endpoints is permitted. The bound assumes independent hypothetical clusters. The deterministic hash-based test stream is a repeatable regression fixture and cannot demonstrate those sampling assumptions.

The protocol checks conditional bias and PIT deviations, coverage within 85–95%, singleton frequency, Brier improvement over 0.5, and sensitivity and false alarm at the 0.9 posterior threshold. Rate ratios use simultaneous bounds on the two stratum probabilities and require positive denominator floors. The positive control passed all checks with sensitivity lower bound 0.8732 and false alarm upper bound 0.1312. The vacuous control failed despite 100% coverage. The reversed rule failed despite always giving a singleton.

The protocol remains specific to this fixed design. The R66 transfer failure remains open. Untouched studies, external provenance, protected evaluation, physical sensor qualification, validation of the broader bank and independent statement review are outstanding.

## Frozen forecast controls in revision 2

The [exact experiment](../records/science_receipt.json) now records five predictors for each observation mode. Each is evaluated against every generating law and the declared mixture. On the all-scores mixture, matching the event rate accounts for 81.26% of the full Brier improvement over the independent forecast. Adding availability raises the cumulative share to 97.73% and the high-count predictor reaches 99.54%. These are fractions of the same improvement. They must not be added together. The full forecast worsens loss under the independent and interaction laws. The report also checks five shifts toward the independent law with the predictors held fixed.

For a separate thought experiment, the field and sensor laws gain one conditionally independent binary reading. Identical response probabilities give 5% power at 5% size. Assumed responses of 0.75 versus 0.25 would give 15% power at the same size. No such channel has been calibrated. The original 1,456 histories still require abstention on attribution.
