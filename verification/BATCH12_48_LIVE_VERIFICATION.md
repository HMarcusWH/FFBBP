# Batch 12.48 · Verify the checkout and the retained records

12 December 2026

A theorem name and an axiom list do not determine the theorem's type. A source comparison catches changes to that type, its proof and supporting definitions even if a retained log still lists the expected names. The same issue arises for provenance. Two runs can use identical inputs while having different job or artifact identities.

## Run the checks

Use a full Git clone containing main and `review/analytical-evidence`, Bash and Python 3.10 or later. Run these commands from the repository root.

```bash
bash verification/diagnostics/verify_mathematics.sh
FFBBP_ARCHIVES=/path/to/original-zips bash verification/diagnostics/verify_mathematics.sh
```

The first command runs all 145 exact example checks and 32 verifier tests. It skips one test that requires the original archives. The second runs all 33 verifier tests and verifies the six captures. Both commands check the live checkout first. A passing result includes `live_inputs_match` and the review commit. These commands do not start a new Lean build. The [12.47 reproduction guide](BATCH12_47_REPRODUCTION.md) covers the separate native build, archive names and reviewer instructions.

## What is compared

| Input | Baseline | Comparison |
|---|---|---|
| 56 Lean files including diagnostics, three example files, three build inputs and two mathematical expositions | [Strict commit 5bc31d4](https://github.com/HMarcusWH/FFBBP/tree/5bc31d47b95be6350804ead655ca6bb9ccb3dc5f) | Check file membership and exact bytes. Detect changed Git commits or index entries even if the working file was restored. Reject redirected files, additional Lean sources and stray compiled modules outside the generated directories. |
| Three correspondence and declaration registers, the reconciliation ledger and the reproduction inventory | [PR #53 merge 50e1477](https://github.com/HMarcusWH/FFBBP/tree/50e147745d674a4ba5f95a2a1259ed15ccfc836d) | Check every byte, including both revision pins, qualifications, residuals, statuses, all six archive identities and all 13 source license observations. |
| Analytical source and proof reports | [Analytical review commit 266e63f](https://github.com/HMarcusWH/FFBBP/tree/266e63fba4c32ea33d66b65f38299153a802cd54) | Preserve the historical tree, verify the existing crosswalk and keep all 144 project reports under separate review. |

The [verifier](diagnostics/check_batch12_47.py) reads metadata from the fixed Git revision before using any recorded heads. It checks equivalent source inputs for the older C and D jobs in addition to the complete capture identity. It checks each Lake package against the retained dependency inventory. This detects drift in the recorded license observations. A redistribution decision still requires rights review.

The two current standalone native log validators also check the 51 integrated Lean modules without requiring Git. The reference digest is SHA-256 over compact sorted JSON mapping relative file paths to SHA-256 digests of the original bytes. The original 12.36 path without an extension report keeps its historical scope. A historical replay uses the actual scripts at its pinned revision. The current [negative tests](diagnostics/test_batch12_47.py) exercise changed and missing sources, changed review fields, mismatched capture identities, altered license observations, an ignored shadow module and discrepancies between the checkout, index and committed tree.

## Change control

For a deliberate mathematical change, preserve the old snapshots and identify the new proof sources, build inputs, assumptions, declaration reports and review records in a separate reviewed update. A new accepted baseline requires evidence from that revision. Do not refresh hashes based only on the current checkout. The verifier can establish agreement with the chosen snapshots. Independent compilation, statement review, approval of future changes and archive retention remain separate responsibilities.
