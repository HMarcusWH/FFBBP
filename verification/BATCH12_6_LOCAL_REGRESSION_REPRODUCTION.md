# Batch 12.6 — bounded local reproduction of textbook arithmetic regressions

Date: 2026-12-03. Pinned source commit `f3ddd506e415a0a839087aa713752304c672a238`. Scope: re-execution of selected existing elementary abstract mathematical examples. No new proof, algorithm, application, or operational functionality is introduced.

## Method and observed execution

The GitHub connector supplied the existing [Python regression source](https://github.com/HMarcusWH/FFBBP/blob/f3ddd506e415a0a839087aa713752304c672a238/examples/abstract_counterexamples.py), with reported full-file Git blob `e3d5d7528b51cf224d5511f4cfab49aeec50c0f8`. The full file contains 111 named test methods. Six selected ASCII line ranges, including existing imports, class declaration, and required helpers, were transcribed into the local working environment. Each range's byte length and FNV-1a 64-bit checksum matched the connector-side calculation. This is a transcription consistency check, not a cryptographic verification of a full-file checkout. The six excerpts were concatenated without changing their contents and compiled and executed locally using Python 3.13.5 and unittest.

| Source lines (inclusive) | Bytes | Matching FNV-1a 64 |
| --- | ---: | --- |
| 8–72 | 2950 | 75cab479b3f635d3 |
| 146–166 | 1033 | 1cc6a0bbb64d04f1 |
| 223–239 | 780 | 201c110b64ac4fc5 |
| 1181–1192 | 364 | 748968ba8d6b4515 |
| 2031–2116 | 3775 | fbdab2583b43ae9c |
| 2229–2248 | 1027 | a393f7bac0b220f4 |

Assembled local subset SHA-256: `96d8af3e151120a9b0ea5d13db0205d87d7a8b2a57a958e7746447fd6c3a190f`.

The fresh local execution observed 15 tests, 0 failures, 0 errors, 0 skipped, and OK; unittest reported 0.013 seconds. All 15 methods passed:

- `test_b11d1_equal_mean_actual_laws`
- `test_b11d1_overlapping_die_actual_law`
- `test_b11d2_coin_product_parity`
- `test_b11d2_fixed_face_parity`
- `test_b11d5_three_element_rational_example`
- `test_m02_finite_horizon_agreement`
- `test_m04_present_statistic_is_not_future_law`
- `test_m05_equal_means_do_not_imply_equal_laws`
- `test_m08_intersection_bounds`
- `test_m08_overlapping_events`
- `test_m10_midpoint_sharpness`
- `test_m13_endpoint_identified_set`
- `test_m13_parity_identified_grid`
- `test_m14_parity_erases_distinguishability`
- `test_m16_equal_aggregate_distinct_components`

A separate machine-readable conversation attachment, FFBBP_Batch12_6_local_regression_receipt.json (4974 bytes), contains the source range checksums, local SHA-256 values, test names, environment and complete execution log. Its SHA-256 is `6c22a6244777e2cd03c992f6cc171dea0ec1c64b5dac101e72281d0eeba886dd`. The attachment is not a permanent repository-hosted file.

## Retained evidence and reproduction boundary

The retained 12.4 ZIP was also opened locally and its outer SHA-256 matched the earlier receipt. All five nested archive digests and sizes matched the recorded values, and all six ZIP CRC checks passed. No new Lean/Lake/Elan installation or compiler replay was possible: these commands remain absent and GitHub hostname resolution remains unavailable in the local container.

This is fresh local execution of 15 selected existing Python methods, **not** a replay of the full 111-method suite, a native Lean replay, or independent third-party mathematical review. No new test methods or proof declarations were added to the repository. The historical [accepted native replay](https://github.com/HMarcusWH/FFBBP/actions/runs/46958713560) remains controlling for 794 empty-axiom reports, 111 passed test methods and 196 build jobs. The existing strict acceptance policy, explicit hypotheses and residual scope limitations remain unchanged. The alternate foundations category remains documentary only.

**Disposition: bounded local arithmetic re-execution PASS (15/15); full local regression and independent native reproduction not performed.** A suitably provisioned independently controlled environment remains necessary for the native reproduction gate.
