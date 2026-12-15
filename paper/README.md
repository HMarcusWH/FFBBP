# Reproduce the research behind FFBBP

Start with the [mathematical specification](../docs/specification/README.md). It fixes the target distribution, observation measures, numerical conventions and domain of each bound. The [claim register](../verification/dev62/CLAIMS.md) assigns a stable identifier and a limitation to each result. A reader can inspect those claims and repeat the public experiments without a manuscript or third-party observations.

## From a question to a calculation

| Question | Definitions | Evidence |
| --- | --- | --- |
| Which hidden histories can the measurements distinguish? | [Joint law and observation process](../docs/specification/model.md), [interpretation](../docs/specification/interpretation.md) | [Foundations](../mathematics/FOUNDATIONS.md) and [executable examples](../docs/specification/check.py) |
| What changes after a correction? | [Filtering and smoothing](../docs/specification/inference.md) | [Posterior replay](../verification/dev61/tests/test_posterior.py) |
| When do intervals enclose a probability? | [Evidence floors and bounds](../docs/specification/bounds.md) | [Count regression](../verification/dev61/tests/test_tails.py), [association tests](../verification/dev61/tests/test_bounds.py) |
| Which formal results carry over to the software? | [Proof correspondence](../docs/specification/proof-map.md) | [Rational examples](../verification/DEV59_CORRESPONDENCE.md), [joint calculation](../verification/DEV60_JOINT.md) |
| How does solver work affect the answer? | [Experimental protocol](../verification/diagnostics/dev59_benchmark_protocol.json) | [Recorded trials, including timeouts](../verification/dev62/results/trials.csv) and [timing comparisons](../verification/dev62/results/README.md) |

## Numerical exhibits

The table identifiers below distinguish historical observations from later comparisons. The [DEV59 input register](../verification/DEV60_PUBLICATION_INPUTS.md) records the first ten groups. F1 uses two views of the same trace. T6 and T7 each use two tables.

| Exhibits | Inputs and calculation |
| --- | --- |
| T1–T2 | [Formal inventory](../verification/evidence/DEV59_MATHEMATICS.json) and [correspondence](../verification/evidence/DEV59_CORRESPONDENCE.json). Count native constants separately from theorems. |
| T3–T4, F1–F2 | [Numerical receipt](../verification/evidence/DEV59_NUMERICAL.json). Keep exact rational endpoints, round displayed lower bounds down and upper bounds up. Retain all five exhausted numerical budgets. |
| T5–T7, F3–F4 | [Benchmark](../verification/evidence/DEV59_BENCHMARK.json). Separate cache reuse, particle comparisons and allocation. Keep unscored failures in the trial denominators. |
| T8 | [Python 3.12](../verification/evidence/DEV59_PORTABILITY.json) and [3.13](../verification/evidence/DEV59_PORTABILITY_PY313.json). Report the tested hosts and algorithms. |
| T9–T10 | [Historical regression](../verification/evidence/DEV59_REGRESSION.json), [campaigns](../verification/evidence/DEV59_CAMPAIGNS.json) and [distribution](../verification/evidence/DEV59_DISTRIBUTION.json). Preserve original-source counts. |
| T11 | [DEV60](../verification/dev60/performance/DEV60_PERFORMANCE.json) and [DEV62](../verification/dev62/results/DEV62_REPETITION.json). For each resource limit compute successful-route medians and maxima in milliseconds and strict cached wins on complete pairs. |
| T12 | [DEV61 grouped census](../verification/dev62/results/DEV61_CENSUS.json). Count each identity in one selected evidence group. Preserve the overlapping subsets separately. |

The [results generator](../verification/dev62/tools/results.py) reconstructs the new comparisons and programme status. The [earlier numerical](../verification/DEV59_NUMERICAL.md) and [benchmark](../verification/DEV59_PERFORMANCE.md) procedures explain the original experiments. The [reproduction guide](../docs/REPRODUCE.md) lists the supported environments.

## Interpretation and citation

An interval for a finite cell law does not establish accuracy on an arbitrary continuous space. Good synthetic agreement cannot replace externally administered studies. The [assessment](../RESEARCH_STATUS.md) lists unresolved requirements and [validation guide](../docs/SCIENTIFIC_VALIDATION.md) identifies missing evidence.

Cite the software using [CITATION.cff](../CITATION.cff) and include the revision and selected profile. The unpublished manuscript, its LaTeX source and nonpublic supporting records remain outside this tree under the [publication policy](../governance/PUBLICATION_SCOPE.md). No paper DOI or publication date has been assigned here.
