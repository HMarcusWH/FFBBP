# Batch 12.50 · Statement review and mathematical changes

The [review tool](diagnostics/check_review50.py) reads the [two pinned histories](BATCH12_47_REPRODUCTION.md) from a full clone. Run it from the accepted checkout with Bash, Git and Python 3.10 or later. Each output file must be new. The tool preserves the originals and cannot promote an analytical statement, change a baseline or authorize a release.

## Find a theorem and inspect its assumptions

```bash
out="$(mktemp -d)"
review=verification/diagnostics/check_review50.py
python3 -I -B "$review" --index "$out/index.json"
python3 -I -B verification/diagnostics/test_review50.py -v
```

Search `views.strict.declarations` or `views.analytical.declarations` for the fully qualified name. Each entry gives the file, line, source header, kind, visibility and SHA-256 digests of the source span, body and preceding scope commands. Each view also gives whole-file hashes, counts and an axiom distribution. The index is generated on demand so the stored Git objects remain authoritative.

| Pinned view | Files | Explicit named declarations scanned | Named reports | Reports with empty axiom lists |
| --- | ---: | ---: | ---: | ---: |
| Strict | 51 | 1,678 | 1,102 | 1,102 |
| Analytical review | 20 | 235 | 144 | 3 |

An empty `reported_axioms` array means a named report recorded no dependencies on axioms. A JSON `null` means the index has no named axiom report for this declaration. Analytical reports remain under separate review even when the list is empty. Source headers can refer to section variables and imported definitions. Read the surrounding Lean source and the actual elaborated declaration to check the full hypotheses. The [native inventory](BATCH12_48_LIVE_VERIFICATION.md) also covers compiler-generated constants.

### Reading earlier indexes

The scanner at `cfbc8f1` ended nine theorem headers at a local `let` assignment. Regenerate the index and any candidate comparison before relying on a proof-only label from that version. The corrected split changes `source_header` and `body_sha256` for seven strict and two analytical declarations. The complete source hashes, axiom reports and pins are unchanged. If a local equation or match arm makes the split ambiguous, the scanner keeps the full declaration in the header for review.

## Compare a proposed change without replacing the accepted evidence

Use a separate branch or worktree for the proposed change. Return to the accepted checkout and read the complete candidate commit by its 40-character ID. The candidate must descend from the selected proof revision. The comparison reads Git blobs without checking out or running the candidate.

```bash
candidate="$(git rev-parse --verify 'refs/heads/my-candidate^{commit}')"
python3 -I -B "$review" --candidate "$candidate" --against strict --diff "$out/delta.json"
```

1. Check both pins and the candidate ID. For an analytical proposal use `--against analytical`. The strict proof pin predates the five reviewed metadata files. Historical record changes can therefore appear in `changed_inputs` even for an unchanged proof. The separate `review_metadata_drift` field checks those five files against their later review pin in strict comparisons. This field is null for the separate analytical history.
2. Review every changed input, including files with an empty `source_delta`. The comparison covers Lean sources, staged `.lean.in` candidates, compiled modules, dependency inputs, exact examples, mathematical expositions, extension files and the five reviewed records. Check the full Git diff for other changes, particularly CI and verification code.
3. Inspect the reported changes to headers, assumptions, proofs, definitions and scope commands. The scanner follows the top-level conventions in these sources. It masks nested comments and strings and recognizes common binder defaults. It cannot resolve notation, infer semantic equivalence, recompute axioms or follow transitive changes in imported modules. Moves can appear as a removal and an addition. A changed input always retains the file-level comparison even when no declaration name was recognized. Ambiguous duplicate names in one file stop comparison.
4. Compile the exact proposed sources separately. Gather fresh native types, dependencies, axiom reports, examples, failures and updated statement correspondences. Review changed hypotheses and all affected downstream statements. Preserve the previous hashes and evidence. Any new acceptance requires a separately reviewed change with new pins, retained records and corresponding tests. A successful comparison only records the observed differences.

## Complete the 51-statement review

A reviewer controls the host and performs the [independent replay](BATCH12_47_REPRODUCTION.md#independent-replay). Retain the output tree and the full session transcript. In the example below, `$out/build` is the output of that replay. Keep the form and evidence outside the public repository.

```bash
python3 -I -B "$review" --native "$out/build" --prepare "$out/reviewer.json"
```

This creates the 12.47 row layout with structured reviewer fields and 34 file digests. It recomputes the original comparison and reads the evidence before and after that check. Use this new form for submission. The original blank 12.47 sheet alone lacks the environment and digest bindings.

| Field | Reviewer action |
| --- | --- |
| `reviewer` | Give a reviewer identifier, a UTC timestamp such as `2026-12-12T12:00:00Z` and an explicit sign-off statement. |
| `independence` | Describe the relationship to the authors and control of the host. Both declarations must be true for this independent review form. Disclose conflicts separately. |
| `environment` | Describe OS, host administration, compiler and dependency acquisition, commands, flags and cache policy. Leave the observed tools unchanged. |
| `rows` | Check all 51 records in order. Examine hypotheses, quantifiers, consequences, exclusions and counterexamples. Set `hypotheses_checked` to true after inspection. Record the counterexamples examined or explain why none apply. Give a reason and select `MATCH_WITHIN_SCOPE`, `MISMATCH` or `UNRESOLVED` for each statement. |
| `scope`, `evidence_digests`, each `record` | Preserve these exact values. A changed build needs a new review form. |

```bash
python3 -I -B "$review" --native "$out/build" --review "$out/reviewer.json"
```

The command checks field completeness, exact statements, tool identities and evidence bytes. Its result includes disposition counts, the number requiring attention and a digest of the parsed form. A complete report can contain negative or unresolved findings. The sign-off is a reviewer declaration. Authentication, independence, host control, fresh compilation, mathematical judgment and any distribution decisions require separate evidence and human assessment.
