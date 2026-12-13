# Restoring the two proof histories

The [mathematics workflow](../.github/workflows/mathematics.yml) now runs on every push to main, on pull requests into main, on demand and weekly. Only superseded pull request runs are cancelled. Three independent comparisons matter.

1. The accepted library and the 20 analytical source files are elaborated in separate jobs. The analytical job reconstructs its tree from the pinned commit, checks the compiler and nine package revisions, compiles all 16 original files and four additions, and runs the pinned validators on fresh copies of the logs. The 144 analytical reports retain their review status.
2. The offline check restores two commit histories and six original Actions captures. Original ZIP identities come from the [reviewed inventory](evidence/BATCH12_47_REPRODUCTION.json). Rebuilding the library cannot substitute for a missing original.
3. [Independent review](BATCH12_50_REVIEW.md) requires separately administered compilation and statement assessment. Hosted workers use pinned dependencies, including the upstream Mathlib cache. Weekly jobs omit the cross-run download cache. Use the independent replay script to build from source without relying on these hosted results.

## Make a recovery copy

Use a trusted full clone with both proof histories and the six [original ZIPs](BATCH12_47_REPRODUCTION.md#recheck-the-retained-evidence). Run the following in Bash with Git and Python 3.10 or later. Choose a directory outside the clone. The commands will create fresh subdirectories.

```bash
work="$(mktemp -d)"
reviewed_commit="$(git rev-parse HEAD)"
python3 -I -B verification/diagnostics/archive49.py preserve "$work/record" --archives "$FFBBP_ARCHIVES"
python3 -I -B verification/diagnostics/archive49.py restore "$work/record" "$reviewed_commit" "$work/proofs"
```

Preserve the record directory and the full trusted commit ID separately. The bundle contains both named public tips and their full histories. When the selected revision includes the public runtime, the bundle includes it too. The recovery checks cover the mathematics. Use the [runtime guide](../runtime/README.md) to verify that part of the checkout separately.

The ZIP files are copied unchanged under `ci/`. Restoration uses `git init --initial-branch=restore-staging` so both bundle tips can be fetched even when the local default branch is `accepted` or `analytical`. It runs Git integrity checks, verifies both tips, checks for a standalone repository, executes the pinned example suites and rechecks the compiler evidence. It requires no network or Lean installation. The restored checkout is detached and has no remote. Run tests only for a trusted checkout and trusted commit selected independently of the payload.

Restoration recovers the committed verification program, so uncommitted changes are outside its scope. The inventory includes SHA-256 values for the bundle and the six files. Git pack compression may change the bundle hash even if the commits are identical. A trusted bundle checksum detects such changes in an archived copy.

## Hosted rotation

The `--github` option requests public mathematical artifacts using the GitHub CLI with read-only Actions permission. It first looks for a recent main-branch copy of the exact six inputs and then tries original IDs if necessary. Each ZIP must match the pinned byte count and SHA-256. A damaged or missing set fails the check. No local recovery command requires a token.

After successful restoration, main retains the original public ZIPs in `original-mathematics-captures` and the bundle and inventory separately in `public-mathematics-histories`. To restore these artifacts, unpack the latter into a new directory and the former into its `ci/` subdirectory. Verify against the expected main commit. Rotation requests 90 days of retention per copy, subject to repository settings. Keep an offline copy because schedules and artifact availability can lapse.

## Changing the mathematics

1. Preserve this history. Inspect the [generated declaration comparison](BATCH12_50_REVIEW.md) and review any difference in assumptions, source, imports, proofs or distributions.
2. Stage new statements independently, with explicit identities, exact examples and a separate Lean report. The [extensions](extensions/README.md) and [sampling comparison](BATCH12_51_OPTIMIZATION.md) do not modify accepted sources.
3. Any new accepted revision requires fresh records, review and a distinct explicit change to the pins. Keep the historical verifier and RC1 identity reproducible. These tools never approve a new baseline or edition.
