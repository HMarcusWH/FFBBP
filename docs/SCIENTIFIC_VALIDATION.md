# Evaluate the scientific claims

Use the [claim and requirement register](../verification/dev62/README.md) to identify the precise claim, model, intended population and evidence. A successful reconstruction supports a statement about that particular calculation. A claim about observations outside that experiment needs its own evaluation.

## Match the question to the evidence

| Question | Reproducible check | Remaining uncertainty |
|---|---|---|
| Did the installation reproduce the selected result? | Rebuild the wheel, install it outside the checkout, compare the CLI files and verify the [six exercises](examples/verify.py). | Compatibility with other hosts, package provenance and independent cold reproduction. |
| Are the probabilities internally consistent? | Sum the joint matrix, reconstruct conditional moments and compare every path to the separate [finite oracle tests](../verification/dev61/tests/test_posterior.py). | Suitability of the chosen model and the real data-generating process. |
| What error is covered? | Check the event definition, lower evidence bound, uncertainty premises and [exact small comparisons](../verification/dev61/tests/test_bounds.py). | Provenance of supplied intervals and any transport from a continuous target. |
| Which arguments are formal? | Read the [proof map](specification/proof-map.md) and reproduce declaration and axiom checks. | Translation from definitions to code, unmodeled dependencies and applicability. |
| Do empirical claims generalize? | Freeze the evaluation protocol, isolate held-out data and report failures, refusal rates and uncertainty alongside successes. | An independent reviewer must assess new data, calibration and scope. |

## Worked check of a numerical statement

Use the [one-emitter example](API.md#empty-scan-example) and enumerate the three positive outcomes for a single observed mark. The complete posterior has probabilities 1/2, 1/8 and 3/8. With a single retained trajectory, the approximation places mass one on the first. Its total variation distance is half the sum of absolute differences, or 1/2. The reported joint bound equals that value. Its 1/8 association omission counts a subset of the same excluded paths.

This check supplies one exact finite comparison. The [three-epoch reference](../verification/dev61/BOUNDS.md) adds two clock scenarios, repeated marks and an observed empty list. Its independent enumerator produces 107 positive histories. Passing either exercise says nothing about whether those clock probabilities describe a real sensor.

## Preserve adverse outcomes

The [DEV59 benchmark](../verification/DEV59_PERFORMANCE.md) and [DEV60 paired campaign](../verification/dev60/performance/README.md) distinguish completion from precision and elapsed time.

- Five of twelve original polynomial requests exhausted their width budget. Their enclosures remained valid. The successor met all twelve targets, using a different amount of work per cell. A second 24-request study has its own tolerance and denominator.
- Two of 180 earlier dynamic requests timed out. The same procedure completed all 180 in a later run. A cache experiment on fixed requests therefore cannot establish that the cache alone removed those timeouts.
- Report the full trial count, number of completions and failed trials for each algorithm. A latency quantile conditional on completion omits timeouts. Separate proposal changes, sampling variance, resource limits and model changes before attributing a difference.

The [DEV62 repetition](../verification/dev62/results/README.md) retains the fixed requests for comparison. Read the cached and direct timings separately for each resource limit. Claim C49 in the [claims table](../verification/dev62/CLAIMS.md) preserves earlier failures under strong coupling, particle degeneracy, rejuvenation, temporal amplitude and bootstrap coverage. Those records do not supply a fresh effect estimate.

For every new analysis, keep the target, protocol, implementation, input partition, seed, machine and failure criteria. Report both the chosen method and its comparators, including cases with no improvement. The [reproduction guide](REPRODUCE.md) separates regeneration of a table from a fresh measurement.

## Studies still needed

| Original requirement | Minimum evidence for a new review |
|---|---|
| B044–B045 | Authorized raw JRDB scenes and separately held group labels, with an independent group-discovery evaluation. No estimate follows from a missing study. |
| B053 | Untouched licensed tracking scenes, isolated scoring and resource-matched baselines. |
| B054 | Independent memberships and lineage truth, prespecified split and merge scores, null models and calibration analysis. |
| B055 | Prospective mechanism-discrimination conditions, alternatives, power and abstention criteria. Preserve observationally indistinguishable cases. |
| B056 | Independent count and operator measurements with exposure, calibration and observation assumptions documented. |
| B058 | Resource, replay, fault and out-of-distribution trials on the intended host profile, including refusals and stale work. |

The [study preparation tools](../verification/dev60/science/README.md) include a useful counterexample. Two mechanisms with identical passive count distributions have total variation distance zero. A hypothetical independent probe raises their separation to 13/50. With full confounding it returns to zero. Reproduce the finite controls and inspect a proposed tracking protocol from the repository root.

```bash
python -I -B verification/dev60/science/opportunities.py
python -I -B verification/dev60/science/studies.py template B053
```

B057 calibration decisions remain contingent on the four independent campaigns. Read each [original exit condition](../runtime/records/programme.json) before planning a study. Freeze hypotheses, expected failure modes, sampling units and uncertainty methods before looking at held-out truth. Keep data acquisition, scoring, method selection and final evaluation roles distinct. Predictive performance alone cannot establish causal attribution.

## Record a decision

The original 68 build requirements and six final gates still require independent acceptance. Preserve all 370 subtasks and the distinction between an example, a control, a component record and an independent study. For each new decision retain the exact claim text, selected version, evidence identifiers, reviewer authority, scope, limitations and date. A missing result stays open. Consult [research status](../RESEARCH_STATUS.md) and the [release review](../release/README.md) before citing a broader conclusion.
