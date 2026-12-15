# Reproducing the revised paper

[Paper](FFBBP.pdf) · [LaTeX source](FFBBP.tex) · [User manual](../../USER_MANUAL.md) · [Mathematical audit](../../docs/audit/README.md) · [Research candidate](../../release/current/README.md)

**What can shared observations tell us about a group?** The first half asks whether an observation distinguishes two physical explanations. The second asks how accurately we compute a probability once we have chosen an explanation. The distinction matters in practice. A highly accurate calculation can still leave the physical cause unidentified.

## Reproduce the results

Use a complete checkout. Follow [Installation](../../USER_MANUAL.md#installation) and leave that environment active. From the repository root run

```bash
python -I -B paper/current/reproduce.py
python -I -B docs/manual/guide_walkthrough.py
```

The first command checks the installed version and corrected modules, runs six scripts in a temporary directory, compares 287 data rows with the saved tables and verifies the coordinates for four figures. The second works through the observation model and two-camera example. Compare its output with the [transcript](../../docs/manual/guide_walkthrough.txt). Both commands leave the supplied tables unchanged.

## From a claim to the calculation

| Paper | Calculation and inputs | What to inspect |
|---|---|---|
| Section 3, two explanations | [Probe enumeration](paper_probe_check.py) · [16 masks](paper_probe_check.tsv) | Compare `1100` with `1111` in the order Y₁ Y₂ Z₁ Z₂. The ordinary reports have identical laws. With both probes, total variation (TV) is 3/16 and the minimum equal-prior decision error is 13/32. |
| Section 4, forecasting | [Exact forecast comparison](paper_forecast_check.py) · [82 rows](paper_forecast_check.tsv) | This is a separate model. Matching the event rate captures 81.26% of the Brier score improvement over independence. Including availability raises the cumulative fraction to 97.73%. Examine the residual gain before crediting the marks. |
| Section 5, conditioning | [Two witnesses](paper_conditioning_check.py) · [6 rows](paper_conditioning_check.tsv) | Read the same case at three likelihood scales. A prior TV discrepancy of 1/1000 can become 1/2. Rescaling the likelihood changes the evidence while leaving the normalized posterior unchanged. |
| Section 6, shared amplitude | [Two integration methods](paper_bridge_check.py) · [24 rows](paper_bridge_check.tsv) | At horizon 32, four paths lose TV 0.312500. Four count classes lose 0.012346 after decoding and stand for 5,489 paths. This comparison fixes the number of entries. Their costs differ. |
| Section 7, clocks and origins | [Protocol](paper_clock_protocol.json) · [Replay](paper_clock_check.py) · [135 cells](paper_clock_check.tsv) | At detection 1/4, low clutter and origin cap 16, widening the beam from 5 to 16 reduces joint TV from 0.695873 to 0.437159. The signed error for the terminal pair moves from −0.087916 to −0.106262. |
| Section 7 and appendix, prior uncertainty | [Intervals](paper_interval_check.py) · [24 rows](paper_interval_check.tsv) | Compare the independent box and the calculation that keeps the two prior weights complementary. Four box calculations refuse when the lower evidence reaches zero. The endpoint argument uses additional structure. |

The clock experiment has an exhaustive reference. The reported discarded mass is a retrospective measurement. Computing it for a larger model would require a reference or a separate bound on the omitted evidence. Likewise the amplitude example uses one bounded scalar and exchangeable marks. Arbitrary multi-object histories need not admit the count representation.

## Build the PDF

The tables feed [figures.py](figures.py), which writes the plot coordinates used by pdfLaTeX. Use a TeX installation with Latin Modern, PGFPlots, TikZ and the LaTeX extra packages. The bibliography is part of the source. From the repository root run

```bash
set -eu
build=$(mktemp -d)
python -I -B paper/current/figures.py > "$build/coordinates.tex"
cmp paper/current/coordinates.tex "$build/coordinates.tex"
cp paper/current/FFBBP.tex "$build/"
(
  cd "$build"
  for pass in 1 2 3
  do
    pdflatex -no-shell-escape -halt-on-error -interaction=nonstopmode FFBBP.tex
  done
)
printf '%s\n' "$build/FFBBP.pdf"
```

Check for unresolved references in the final log and compare the four figures and table entries. Font, engine and metadata differences can change the PDF digest. The [edition record](../../release/current/edition.json) identifies the supplied copy.

## What was checked in software

The [audit](../../docs/audit/README.md) connects statements to the implementation. The [proof map](../../docs/specification/proof-map.md) records the scope of the Lean results. The executable comparisons above exercise specific finite models. They supply no formal refinement of the Python runtime or guarantee for a deployment population.

The [corrected-source census](census.json) records aggregate observations for the [maintenance build](../../verification/maintenance/README.md). It uses saved historical test identities, including cases tied to earlier directory layouts and environments. It is separate from the [original preprint and its benchmark runs](../README.md#read-the-test-counts).

| Observation profile | Pass | Fail | Error | Skip | Unobserved |
|---|---:|---:|---:|---:|---:|
| Primary profiles combined, 8,028 identities | 7,128 | 523 | 328 | 23 | 26 |
| Restored environment, 970 overlapping identities | 906 | 43 | 11 | 10 | 0 |

All 26 missing primary observations appear in the overlapping run, with 21 passes and five failures. The same run turns 141 errors and 131 failures into passes. It also introduces losses. Adding its passes to the primary row would count many identities twice. No passes were transferred. These are historical test outcomes on a recorded source, not a count of distinct numerical defects. The [74 requirements](../../verification/dev62/REQUIREMENTS.md) retain their separate independent review status.

### What happened to the remaining cases?

Of the 900 primary outcomes outside the pass column, **294 passed in the restored profile**. This includes one previously skipped case in addition to the 293 cases described above. The other 606 divide into the following investigation groups. Separate checks with different inputs, versions or hosts do not replace the strict observations.

| Group | Cases | Follow-up and residual uncertainty |
|---|---:|---|
| History checks | 394 | One file digest changed despite 11 unchanged function bodies. The other 393 fail preserved digests. A separate replay of 1,314 tests using archived evidence passed. This leaves source identity and native rounding assumptions to check. |
| Native inputs | 69 | Required assets or dependencies were absent in the general profile. The native profile passed 272 cases in each mode. |
| Certificate ownership | 35 | Seven separately matched producer and reviewer pairs reproduced their arithmetic. The historical bindings remain specific to their own inputs. |
| Reporting and dispatch | 33 | Two malformed joint laws reach normalization refusal before the old diagnostic. Separate controls preserve mass to reach the intended check. |
| Journals and anchors | 22 | Two posteriors with 26,800 coordinates agreed exactly. Prior journals retain their source bindings. |
| Scalar sensitivity | 17 | Sixteen digest checks depend on the CPU profile. One fourth-order value changes by a binary64 step within its enclosure. |
| Synthetic studies | 11 | Compare frozen observations with regenerated observations below. |
| Earlier source revisions | 11 | Four disputed cases pass with the original producer. Their provenance differs in the comparison build. |
| Host requirements | 10 | Process isolation and resource accounting still need the corresponding host conditions. |
| Physical probes | 2 | Four configurations matched outputs on 896 synthetic worlds of 20 epochs. A historical source mismatch remains. |
| Optional backend | 2 | Separate CPU installation exercised the Gaussian examples. |

These aggregates describe the earlier build review. Reconstructing the historical environments requires inputs beyond the synthetic article checkout. The six article scripts reproduce the new paper experiments independently of those archives.

### Hold the observations fixed before comparing implementations

Some synthetic studies use source identity when deriving a random seed. A code change can therefore alter both the observations and the inference. The [paired analysis](paired.json) holds the observations fixed and keeps scoring truth out of the inference input.

| Study | Cases | Changed prediction records | Largest absolute field difference, rounded up | Changed decisions |
|---|---:|---:|---:|---:|
| Horizon | 224 | 29 | 6.89 × 10⁻¹⁵ | 0 |
| Calibration | 112 | 91 | 2.45 × 10⁻¹⁵ | 0 |

With [regenerated inputs](regenerated.json), the horizon study passed 10 of 11 checks and calibration passed 9 of 10. Each missed one earlier score. These two misses cannot be attributed to inference alone. A separate selection study passed five checks and reported the same 56 abstentions even though four prediction records differed across editions.

## Finding a result from the original preprint

The [50 original claim families](../../verification/dev62/CLAIMS.md) retain their original evidence and limits. Use the identifiers below to find the corresponding treatment. A topic listed in the companion can include a historical implementation, a proposal or a result limited to one configuration.

| Original families | Where to look now |
|---|---|
| C01–C02, C05–C06, C08–C10, C26–C27, C50 | Sections 2–4 and Appendix C cover observation laws, competing mechanisms and selected kernels. The [mathematical specification](../../docs/specification/README.md) and [audit](../../docs/audit/README.md) cover other model families and scope limits. |
| C03–C04, C07, C11, C34, C42, C44, C48 | Use the [manual](../../USER_MANUAL.md) for measurements and replay, the [API](../../docs/API.md) for count tails and the [reproduction guide](../../docs/REPRODUCE.md) for environment-specific checks. |
| C12–C18, C24–C25, C38–C39, C43, C45 | Sections 5–7 and Appendix B cover error transport, history selection and the scalar example. The [original exhibits](../exhibits/README.md) preserve the earlier numerical studies. |
| C19–C20, C28–C33, C41 | The [historical comparisons](../../verification/dev62/results/README.md) retain the solver, resource and timing tables. The order of maximum latencies reverses across runs. These measurements do not support a universal speed claim. |
| C21–C23, C40 | The [proof map](../../docs/specification/proof-map.md) and [declaration index](../../docs/audit/declarations.tsv) identify the formal statements and their editions. |
| C35–C37, C46–C47, C49 | Compare the profile counts above with the [original census](../README.md#read-the-test-counts), [qualification register](../../verification/dev62/REQUIREMENTS.md) and [programme crosswalk](../../docs/audit/programme.tsv). |
