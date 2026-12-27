# Evidence for the FFBBP research edition

To check a number, start at the [results and comparison tables](results/README.md). To assess a conclusion, start at the [50 claim families](CLAIMS.md) and read the limit in the same row. To decide whether a programme objective has been met, use the [74 original decisions](REQUIREMENTS.md) and inspect the exit criterion in the [machine-readable review](requirements.json).

The baseline is [DEV61 at b0f2ea6](https://github.com/HMarcusWH/FFBBP/tree/b0f2ea6ef1a1fb8aa620b7c1acfbac518e42a433). The [inventory](INVENTORY.md) identifies which files the research edition preserves. The JSON field `source_revision` names this runtime baseline. Evidence under `verification/dev62/` belongs to the research edition and has its own digests. The [mathematical specification](../../docs/specification/README.md) defines the targets and the [research status](../../RESEARCH_STATUS.md) summarizes current limits.

For current installed behavior, see the [offline end-to-end suite](end_to_end/README.md), [command coverage](end_to_end/receipts/commands.csv) and [repeatability comparison](end_to_end/receipts/comparison.json). These synthetic runs have their own measured revision. They do not change the original decisions or transfer historical passes.

## How to read an evidence row

Consider **C45**. Its [finite clock model](../dev61/BOUNDS.md) allows a correlated set of acquisition times. It assumes the joint clock law is independent of the physical path. The [smoothing tests](../dev61/tests/test_bounds.py) include a separate enumerator and distinguish missed opportunities from recorded empty scans. This supplies examples for B009, B015 and B020. In a field study, a detector that reports later when the scene is crowded could violate the independence assumption. Using this result there would require modelling the delay or supplying evidence that the independence assumption holds.

Each claim in [claims.json](claims.json) binds a statement to its limitations, related requirements and the SHA-256 digests of the public sources. Group IDs by evidence type when reviewing the paper or a benchmark.

| Label | What to check |
|---|---|
| Contract or Design | The documented interface, model assumption or intended method. A design still needs implementation and evaluation. |
| Derivation | The mathematical steps and the assumptions needed to apply them. |
| Lean | The named formal result, reviewed edition and axiom record. The correspondence to the software requires its own argument. |
| Control | The specific input and expected behavior, including the reason for a refusal. |
| Record | An observation in the cited edition. Keep its original environment, denominator and adverse cases. |
| Aggregate | A summary of multiple observations. Some underlying executions require restricted inputs. |

C01–C12 cover model assumptions and earlier limits. C13–C38 cover the DEV59 theory, implementation and observations. C39–C41 cover the DEV60 joint extension and successor experiments, including the DEV62 timing repetition. C42–C48 cover DEV61 engineering and its evidence. C49 preserves adverse historical observations. C50 states the conditional finite population argument.

## What was checked against the original programme

The [DEV61 audit](../dev61/audit.py) reconstructs the original decisions and compares 258 dated references with the staged edition. It finds 192 matches, 33 changed files and 33 paths absent at their old locations. Missing paths remain visible even if a later record covers related work. The research edition adds a separate [assessment](review.tsv) with the following distribution.

| DEV61 evidence | Requirements | Interpretation |
|---|---:|---|
| Scoped behavior | 42 | Part of the requested behavior was observed in a named example or campaign. |
| Control | 19 | A precondition, integrity test, refusal or study design was exercised. |
| Component record | 6 | A dated component observation was checked. Native end-to-end evaluation remains separate. |
| No matching execution | 2 | B044 and B045 still need authorized JRDB scenes and an independent group study. |
| Publication work | 5 | B062–B066 were allocated to DEV62. Review the current [paper companion](../../paper/README.md), claims and results against those exits. |

All 68 build requirements and six final decisions remain **open for independent acceptance**. The categories describe the baseline and give no percentage of scientific completion. The [original programme](../../runtime/records/programme.json) retains ten evidence gates, fourteen mathematical obligations and thirteen profile decisions. A passing example may support more than one requirement. It supplies no automatic verdict on any of the 370 subtasks.

The original B068 dependency chain reaches only 53 of the other 67 build requirements. The missing fourteen are B009, B012, B013, B014, B015, B020, B022, B024, B028, B029, B032, B033, B039 and B060. The checker recomputes this list, then verifies that the complete graph reaches all 73 other decisions. F005 requires a disposition for every build requirement, including a reviewed choice for optional profiles. [Candidate verification](../../release/README.md) retains the pending decisions.

## Run the checks

Use the [pinned research environment](../../docs/INSTALL.md) from the checkout root on Linux x86-64 with CPython 3.12.16 and the [reference numerical settings](../../.github/workflows/dev61.yml). Run in a private work directory with file mask 022. The replay uses temporary copies, synthetic records and local worker processes. No scene archives or downloaded model weights are required.

```bash
umask 022
python -I -B verification/dev62/register.py --check
python -I -B verification/dev62/test_register.py -v
python -I -B verification/dev62/replay.py
python -I -B verification/dev62/tools/results.py --check
```

- [Register verification](register.py) rebuilds the DEV61 audit, validates test declarations, checks both graphs and compares all five generated files byte for byte. [Register tests](test_register.py) reject missing evidence and unsupported changes in status. They also recompute selected claim values, including width decisions, declaration totals, outward rounding, timeouts and ties, from the cited records.
- [Public replay](replay.py) stages the verified runtime and runs 109 distinct selected test functions in isolated module processes. Two parameterized functions expand the selection to **113 cases**. The runner requires each selected case to pass setup, execution and teardown. It checks the source inventory again afterwards.
- Nine separate procedures have names beginning with `@` in the assessment. These point to the source audit, package, journals, Linux environments, numerical certificates, GP suite, optional CPU checks, restricted native campaigns and the census. The 113 cases exclude these procedures. See [engineering reproduction](../DEV61_ENGINEERING.md) and the [historical census](results/DEV61_CENSUS.json) for their distinct contexts.
- [Result verification](tools/results.py) checks the public comparisons against the selected records. A successful readback cannot establish the authenticity of unavailable data or replace an independent study.

## Inspect or revise a decision

[requirements.json](requirements.json) preserves the exits, dependencies, references to all five actions per row and test selectors. Each subtask has a JSON Pointer into the public programme and a SHA-256 hash of the UTF-8 action text. To display the original B015 actions alongside the engineering judgment, run this from the checkout root.

```bash
python -I -B - <<'PY'
import json
from pathlib import Path
review = json.loads(Path("verification/dev62/requirements.json").read_bytes())
law = json.loads(Path(review["programme"]).read_bytes())
row = next(r for r in review["requirements"] if r["id"] == "B015")
print(row["original_exit"])
for ref in row["subtasks"]:
    action = law
    for part in ref["pointer"].split("/")[1:]:
        action = action[int(part)] if isinstance(action, list) else action[part]
    print(action["id"], action["action"])
print(row["observation"], row["remaining"])
PY
```

To propose an editorial change, edit [families.tsv](families.tsv) or [review.tsv](review.tsv), run `python -I -B verification/dev62/register.py --write`, inspect both Markdown tables and the three JSON outputs including [summary.json](summary.json), then rerun the checks. Preserve the baseline classification. A change to the original law, model scope or acceptance requires a new review. The checker verifies structure and evidence identity. Human review must determine whether the cited result supports the stated claim.
