# DEV59 — Windows CLI filesystem-identity diagnostic repair

Date: 2026-12-14. This is a successor diagnostic repair to the DEV59 research integration candidate, not an amendment to a historical execution record or a change to the runtime.

## Original hosted observation

- Original PR head: `bae2c013f303cb0b878d866eca26b671da7340c4`.
- Test merge commit: `7474224645ad432f995b70a2a558332e7e3211ee`.
- [Windows Server 2025, Python 3.11.9 job](https://github.com/HMarcusWH/FFBBP/actions/runs/49376555578/job/151963399789), run 49376555578, job 151963399789.
- Dependency installation succeeded; 39/39 DEV59 certified-inference tests and 14/14 DEV59 budget tests passed.
- Required portability profiles were executed successfully. The [original portability artifact](https://github.com/HMarcusWH/FFBBP/actions/runs/49376555578/artifacts/16810000561) was uploaded, with archive SHA256 `ef0fb5d02f17750a914aac3afd5b8b9201dca076a4e0ef95768eb308ac7958d6`.
- The CLI suite ran 12 tests, with 10 passes and two failures. Both failures were path-object equality assertions comparing the abbreviated Windows path component `RUNNER~1` with `runneradmin`. The two affected methods were `test_demo_and_infer_preserve_working_directory` (line 77) and `test_absolute_cwd_publication_preserves_competing_file_and_rolls_back` (line 103).
- The original job remains failed; the subsequent epoch suite and public manifest check did not run in that job. Its numerical-profile artifact does not establish a successful complete CLI job.

## Repair

Only the current diagnostic `verification/diagnostics/test_cli_outputs.py` is modified. Use `Path.cwd().samefile(target)` to check filesystem identity independently of path spelling. Retain the original pre/post directory stat comparison and add one after refusal; capture and check original directory identity in the absolute-path rollback test as well. Add one positive alias and negative distinct-directory control. Every original output, refusal, rollback, competing-file, cleanup, and commit-order assertion is retained.

Original test Git blob: `0ae32c8e1f7d59867c90bad086007390f2883bf9`. Repaired test Git blob: `c6ecc80c6827dccf11f42e154951e063e36a267f`.

The underlying CLI already uses filesystem identity for current-directory publication and link rollback. Its source is unchanged (`6098566b0ed1f72611d0b8d527afdc622e1687a3` Git blob).

## Focused local execution

The historical DEV58 post-merge distribution artifact 16779322533 was recovered with SHA256 `9e4d757c59c52e03bb92bdc54b9596f2266024d83e8207785a1ae9c37100e1de`. All 334 recovered ffbbp package files were checked against the immutable 1,691-member DEV58 source inventory (`3da3d28e34d8c3c9b80915146608d7e7487033fa7ab7e7fbbf7ffba037ba8851`). The original diagnostic, unchanged epoch diagnostic, CLI and both example JSON files matched their DEV59 Git blobs. The two optional DEV59 runtime modules are not needed for this legacy CLI reproduction. This is a recovered subset and focused Linux run, not a complete DEV59 checkout or hosted Windows observation.

Local CPython 3.13.5, Linux, OPENBLAS_NUM_THREADS=1, isolated Python invocations with `-I -B`:

| Suite | Outcome |
| --- | --- |
| Original CLI suite before repair | 12/12 pass |
| Repaired CLI suite | 13/13 pass (12 original methods and one added control) |
| Unchanged epoch publication suite | 6/6 pass |

The new control rejects genuinely different directories. All test names and historical source receipts remain unchanged except for the explicitly new diagnostic test. The additional diagnostic is not an original member of the 8,028-identity census.

## Required hosted follow-up

Re-execute all three platform matrix entries, all mathematics, runtime, engineering and host jobs on the successor head. Inspect the original 18 guest identities, 11 host identities and two GP profile observations separately. The complete source-accounting gate must still retain historical incomplete dispositions. Do not mark the Windows repair hosted-qualified until both Windows jobs and their subsequent epoch/package steps pass.

This diagnostic repair leaves all runtime source, public runtime manifest, mathematical declarations, thresholds, frozen benchmark results, original programme exits, and independent qualification decisions unchanged. Existing first-run evidence remains dated. No default edition admission, independent acceptance, or full-release authority is granted.
