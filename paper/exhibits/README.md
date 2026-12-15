# Reproduce the paper’s tables and figures

Start with a [checkout](../../docs/INSTALL.md) and CPython 3.12.16. Run these commands from the **repository root**. The reductions use the Python standard library and local evidence files. They need no package installation, network access or private inputs.

```bash
python -I -B paper/exhibits/reproduce.py --check
```

Expect `Verified 14 tables and 5 figure datasets from public records.` This checks the recorded inputs and recalculates the display values. To inspect the numbers and draw the graphs, choose fresh output directories.

```bash
out=$(mktemp -d)
python -I -B paper/exhibits/reproduce.py --out "$out/exhibits"
python -I -B paper/exhibits/plot.py --out "$out/plots"
cat "$out/exhibits/t03_polynomial.csv"
printf 'Open the SVG files in %s/plots\n' "$out"
```

The CSVs preserve the row order of the printed tables. Open the five SVGs in a browser. They use the same observations as the paper with a separate rendering for the web. Both commands recheck the inputs and require a new destination. The [checksums](checksums.json) cover 13 input files and 19 CSVs, encoded in UTF-8 with LF line endings.

## Read one result from start to finish

In T3, the first row is the uniform policy for the affine model. Its [numerical record](../../verification/evidence/DEV59_NUMERICAL.json) is `polynomial_cases[0]`. The prior is uniform on the unit interval. The likelihood is $1+2x$ and the observable is $x$. Integration gives the exact posterior mean $(1/2+2/3)/2=7/12$.

1. Find the posterior endpoints in `report.results[0].posterior`. The two exact fractions are 1201804015/2147483648 and 1303405731/2147483648. They contain 7/12.
2. Round the lower endpoint down and the upper one up to get **[0.559633, 0.606946]**. Compute the width from the fractions before rounding. Its nearest six-decimal display is 0.047312, below the requested 0.05.
3. Find the last uniform affine point in `f01_polynomial_width.csv`. The same width appears as 25400429/536870912 at 59 complete cell evaluations. Compare the next row of T3 for the other refinement policy.

Five of the twelve reported intervals exceed the width target. All twelve contain the corresponding exact value. The [reducer](reproduce.py) keeps these two checks separate. For widths and summary statistics it rounds ties to even. For each enclosure it uses integer floor and ceiling operations, including for negative endpoints.

## Find an exhibit

| Paper | CSV stem | Source and calculation |
|---|---|---|
| T1–T2 | `t01_formal`, `t02_correspondence` | [DEV59 native declarations](../../verification/evidence/DEV59_MATHEMATICS.json) and [finite witnesses](../../verification/evidence/DEV59_CORRESPONDENCE.json). Named theorems form a subset of declarations. |
| T3, F1a–b | `t03_polynomial`, `f01_polynomial_width`, `f01_polynomial_precision` | [Polynomial cases](../../verification/evidence/DEV59_NUMERICAL.json). F1b includes all 352 refinement steps. F1a omits six early steps with unresolved evidence or nonnegativity and no width. |
| T4, F2 | `t04_finite_history`, `f02_continuous_cell_tv` | The same numerical record contains two experiments. T4 uses `finite_histories`. F2 uses `continuous_cell_histories` and compares distributions on cell labels at each epoch. |
| T5 | `t05_cache` | [DEV59 benchmark](../../verification/evidence/DEV59_BENCHMARK.json), cache section. Divide total direct time by total cached time, including the first miss. |
| T6a–b, F3 | `t06_resource`, `t06_slice`, `f03_resource_tradeoffs` | Dynamic trials in that benchmark. T6b selects 1,024 evaluations. F3 pools ceilings within each resource axis. Indices 42 and 45 timed out, so the CSV leaves their solve time and error blank. The SVG shows 178 points and counts completions per algorithm. |
| T7a–b, F4 | `t07_allocation`, `t07_polynomial`, `f04_allocation` | Portfolio and polynomial trials. Recompute widths from exact endpoints. F4 contains six portfolio seeds and their median per budget, for both policies. |
| T8 | `t08_environments` | The [3.12](../../verification/evidence/DEV59_PORTABILITY.json) and [3.13](../../verification/evidence/DEV59_PORTABILITY_PY313.json) profiles preserve unexecuted tests. |
| T9 | `t09_regression` | The [historical union](../../verification/evidence/DEV59_REGRESSION.json) and [DEV59 campaign](../../verification/evidence/DEV59_CAMPAIGNS.json) count distinct original identities in different contexts. |
| T10 | `t10_distribution` | [DEV59 distribution](../../verification/evidence/DEV59_DISTRIBUTION.json) and [programme summary](../../verification/register/DEV59_PROGRAMME_ASSESSMENT.json). See the revision check below. |
| T11 | `t11_joint` | Match all 180 fixed requests in each of [DEV60](../../verification/dev60/performance/DEV60_PERFORMANCE.json) and [DEV62](../../verification/dev62/results/DEV62_REPETITION.json) to DEV59. Check results, work and errors before comparing timings. |
| T12 | `t12_review` | [Grouped census](../../verification/dev62/results/DEV61_CENSUS.json). Count each identity in one evidence group. The 422 flagged identities are already included in the 8,028. |

## Check versions and limits

T10 cites the [original DEV59 programme assessment](https://github.com/HMarcusWH/FFBBP/blob/bae2c013f303cb0b878d866eca26b671da7340c4/verification/register/DEV59_PROGRAMME_ASSESSMENT.json). The checkout preserves its summary but has revised builder and package metadata. The two file digests therefore differ. With full Git history, compare the complete summary objects and both file digests locally.

```bash
python -I -B paper/exhibits/reproduce.py --check --historical
python -I -B paper/exhibits/test_reproduce.py -v
```

The checks reproduce the displayed values from public records. Repeating a timing run, checking theorem premises, and replaying source-level experiments require their own procedures. Begin with the [reproduction guide](../../docs/REPRODUCE.md), [results](../../verification/dev62/results/README.md) or [paper companion](../README.md). The public aggregate cannot recover restricted per-test inputs.
