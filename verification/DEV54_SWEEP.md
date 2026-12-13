# DEV54 · Complete public-source sweep and remaining obligations

The final public sweep retains **all 8,028 historical R8 identities** and records **7,413 current-source passes**. It attempted all **244 available source test modules** against one frozen, unchanged source snapshot. It does **not** establish an 8,028-case pass: 227 failures, 191 setup/errors, 22 skips, 26 unobserved U01 identities and 149 historical overlay identities remain explicitly recorded in that receipt. The runner correctly returned exit code 2 because collection was incomplete.

A separate run subsequently executed the available **40 original R93 custody cases: 40 passed, zero failures, errors or skips**, against the same final source. That separate receipt does not change the broad sweep's 149-overlay count. The other 109 inherited overlay obligations still lack original runner inputs.

## Exact outcomes and scope

| Historical R8 outcome in the broad sweep | Identities |
| --- | ---: |
| Passed on the current source | 7,413 |
| Failed assertion or execution | 227 |
| Setup/error | 191 |
| Skipped by the original test | 22 |
| Unobserved because U01 failed collection | 26 |
| Historical overlays outside the source-test selection | 149 |
| **Total preserved historical identities** | **8,028** |

The raw run collected 7,888 actual cases: 7,853 inherited source identities plus 35 new DEV54 native-backend cases. Those new cases contributed 13 passes and 22 skips because torch was absent from this public profile; they do not fill any historical slot. JUnit additionally contains one U01 collection-error pseudo-case. It is not counted as an executed historical test. The complete [identity CSV](evidence/DEV54_SWEEP_IDENTITIES.csv) preserves the raw observed outcome, qualified current outcome, exact historical identity digest, reason and JUnit binding for every R8 identity.

A valid module receipt requires complete collection-to-JUnit identity equality, a consistent process result, no timeout and unchanged source bytes. **243 module receipts met that integrity requirement**; 196 had only passing cases and 47 had failures/errors/skips. U01 was the sole invalid collection receipt. All 244 module copies remained unchanged, and no module timed out. Validity of a receipt establishes that its recorded result is complete; it does not turn a failure or skip into a pass.

The [machine-readable classification](evidence/DEV54_SWEEP_CLASSIFICATION.json) explains every nonpassing module and historical overlay group. Classification is a review of the **first observed blocking cause**. Restoring a missing input may expose another failure; no later assertion is assumed to pass.

## Evidence binding and verification

The [deterministic raw archive](evidence/DEV54_SOURCE_SWEEP.zip) contains all 735 original final-sweep files: the report, selection plan, source manifest and 732 per-module log/JUnit/collection files. Every archive member was compared byte for byte with the final output, all 732 recorded artifact hashes were checked, JUnit and collection were reparsed, and exact R8/ci18 identity reconciliation was recomputed from their pinned inputs. Initial diagnostic logs are excluded.

| Binding | SHA-256 |
| --- | --- |
| Final source manifest, 1,690 files | `f5588a1f23e77f02dc4f63edf3e12bae2b250401db161346d5f316e755595c0c` |
| Executed source-sweep runner | `c8d54c327fcc5ffb8d1136052391b735219410da0e477a531155a1f587ac896b` |
| Raw `report.json` | `906f7316ec0f47673e9deddd60e3a648c0bf692e5443ddf2506918242581781c` |
| Raw `plan.json` | `4cb69ae8cfa6a04763a51d9ab78c68f64ad413266ead41d9836e27bd18f7d484` |
| Complete raw archive | `0b7e3c59ae109d76d0e72beb33b6f4bf8321794939dcdd3afdfec1ec273ea4e5` |
| 8,028-row identity CSV | `016a17a390f8e492ac3dfc02740ab8a2124d020eb076a4823f43d14471995f18` |

The effective public environment was CPython 3.12.16 on Linux x86-64 / glibc 2.41, NumPy 2.3.5, SciPy 1.17.0, Haswell for both OpenBLAS libraries, and AVX2 for NumPy float64 exp/log. The receipt contains all installed package versions and the explicit numerical selectors. Each worker inherited only the inspected execution/fixture environment. The executing agent confirmed three module workers, a 1,200-second timeout per module, and the default warnings-as-errors mode. Those launch options are identified as separately confirmed information because the raw plan/report format does not serialize them.

## Classification of the 615 nonpassing historical slots

| First observed cause or separate context | Slots | Raw dispositions retained |
| --- | ---: | --- |
| Missing original evidence, manifests, archives, native roots or journal | 458 | 161 failed, 150 error, 12 skipped, 26 unobserved, 109 historical overlays |
| Historical source-owner mismatch | 34 | 8 failed, 26 error |
| Dependency/runtime/host profile | 65 | 40 failed, 15 error, 10 skipped |
| Required strict numerical guest scope | 18 | 18 failed in the public profile |
| R93 overlay executed in a separate current-source receipt | 40 | Broad sweep retains 40 historical overlays; separate receipt has 40 passes |
| **Total** | **615** | **No raw outcome is rewritten** |

No additional fixable implementation defect was identified among these first observed blockers. This is not a claim that the blocked native or scientific paths are defect free. All original assertions, error expectations, numerical tolerances, source-owner pins and frozen artifacts remain intact.

### Original evidence and owner identities

The largest repeated missing prerequisite is `evidence/n29/N29_OBSERVATIONS_ONLY.json`, which blocks 112 identities across N30, N31, N33, N34 and P1 integration. N33 public anchors block another 25. N24 needs the original independently sealed N21 D4/Q2 archive for 26 setup cases. The U01 module imports its original R84 and C4B source maps and branch disposition before collection; its 26 historical identities remain unobserved. Its original assertions include 2,724 unchanged mathematical paths and 62 product additions, so supplying a new manifest would not prove the old owner assertions.

Other missing records are named exactly in the classification catalog: the N21 replay/indexed archive; D24AU parent certificates; D24AZ/BA/BD witnesses; D24BP/BQ gates; D7, D14, D20, D24I/J/K inputs; E3G and S2/S7D/S8 study records; N32 public authority evidence; and the original N33 posterior-witness journal. Missing detector inputs, native roots and archives are recorded separately by reason key. These are concrete provenance obligations, not permission to regenerate frozen evidence under its old name.

For **34 numerical-owner failures/errors**, the original certificate requires `ffbbp/common.py` hash `743bb3c251324041042b3d057fade5d1685fd98066322a988e3b8401829fda84`; the current file has hash `41ab8395e307f9fc8516688d7aec99e1bf6408ba168b0f1656c43d08780988f3`. The original checks correctly refuse the changed owner. One additional N17 error comes from its exact Python 3.13.5 ABI requirement. The [separate historical numerical replay](DEV54_HISTORICAL_REPLAY.md) passed 175 original cases on their exact older Git tree and arithmetic environment. Those historical passes are preserved separately and do not replace the current-source refusals.

The 109 inherited unittest bodies remain in the public fixtures, but their retained runner is missing `runtime/records/programme_r93.json`, `runtime/regression/legacy/inputs.sha256` and `runtime/regression/legacy/identities109.txt`. Its original contract checks the complete 2,918-file historical owner. Do not construct replacement inputs from the current source and call that an original replay.

### Eighteen strict numerical cases

The exact 18 identity hashes from the pinned ci18 plan were checked, not inferred from broad suite labels:

| Strict group | Cases | Public-profile observation |
| --- | ---: | --- |
| D18 independent quadrature receipt | 1 | Fourth-order binary64 result differs at the last bit: `1.1238521208824458e-06` versus frozen `1.1238521208824456e-06` |
| S8E frozen study replay | 1 | `FROZEN_REPLAY_MISMATCH:SEALED_INFERENCE.json` |
| R83 original provenance and tilted moments | 16 | Eight component-provenance digests differ; the eight moment-comparison tests stop at the same provenance preflight |

These observations require the unchanged [ci18 guest qualification](../ci18/README.md) for the candidate. A public-profile pass elsewhere, older guest result, regenerated frozen receipt or relaxed tolerance cannot replace that qualification. This report does not state that the new candidate's 18 guest cases have passed.

### Native and host profiles

The 65 profile-dependent observations comprise 38 ByteTrack/detection-bridge dedicated-process refusals, 16 torch-dependent GP/graph cases, one original N17 ABI mismatch, and 10 explicit Linux host qualification skips. The public sweep did not admit a dedicated native ByteTrack process or install torch. Several later expected-error assertions therefore stop at the earlier process guard; they remain failures in the raw receipt.

Missing genuine native inputs are counted among the 458 input obligations: 11 detector/scene cases need `R02_NATIVE_ROOT`, `R02_CHECKPOINT` and `R02_IMAGE_ROOT`; 15 evaluator cases need the pinned TrackEval archive; seven pipeline cases need original Stone Soup/TrackEval roots; six ByteTrack archive controls need `U08C_RUNTIME_ARCHIVE`. The reason catalog binds each module to its actual first failure. No native input or model is replaced with a simulated implementation.

## Separate 40-case custody execution

The [custody receipt](evidence/dev54_custody40/report.json), [JUnit](evidence/dev54_custody40/tests.xml), [collection](evidence/dev54_custody40/collection.json), [identities](evidence/dev54_custody40/identities.json) and [log](evidence/dev54_custody40/pytest.log) bind all 40 exact `r93_overlay.tests.test_r93_custody` identities to the same final source. The original test-body hash is `ddf3b467f375239523d66f3ad3ba79dd8a6991cf38d113c4d12018571dad434d`. The two original R83/R88 fixture hashes, interpreter/dependency versions and exact invocation are recorded. The [captured invocation script](evidence/dev54_custody40/invocation.py) is evidence of this execution, including the temporary paths used; it is not the general source-sweep harness.

This run used warnings as errors, a fresh isolated source copy and an explicit pytest base directory inside the disposable test tree. Source, test and fixtures were unchanged after execution. Temporary journals and in-memory signing keys were not published; the disposable tree was removed. Its receipt is a current-source software check, not external custody acceptance, host qualification, a strict numerical guest receipt or release authorization. No total in the broad source sweep is amended by this separate run.

The portable [custody replay command](diagnostics/dev54_custody.py) derives the
repository root from its own location, uses the current interpreter, pins the
original test and fixture bytes, and verifies exact collection/JUnit membership
against the frozen R8 ledger. A fresh execution of that portable command also
passed the same 40 identities on the same source, recorded in its own
[receipt](evidence/dev54_custody40_portable/report.json). This second run verifies
the reusable command; it adds no new distinct historical identities.

```bash
python -I -B verification/diagnostics/dev54_custody.py \
  --out /absolute/new/custody-evidence
```

Use the public dependency/arithmetic environment for this current-source check.
The destination must be new and outside the repository. The command records its
own and the shared collection helper's hashes, captures the observed environment,
keeps pytest temporary state inside its disposable tree, and publishes only
source/fixture bindings, collection, identities, log and JUnit results.

## Complete list of nonpassing source modules

The table lists every source module with a nonpassing historical identity. Counts exclude passing identities, and reason keys resolve to exact missing paths, observed first causes and next actions in the JSON catalog. The additional DEV54 native-backend module's 22 torch skips are outside the 8,028 historical identities and were described above.

| Original source test module | Nonpassing historical outcomes | Reason keys |
| --- | --- | --- |
| [test_b017_n23_issued_ideal.py](../runtime/source/tests/test_b017_n23_issued_ideal.py) | 2 failed | `ORIGINAL_COMMON_OWNER` (2) |
| [test_b017_n24_count_composition.py](../runtime/source/tests/test_b017_n24_count_composition.py) | 26 error | `N24_ARCHIVE` (26) |
| [test_b017_native_beta_gamma_n17.py](../runtime/source/tests/test_b017_native_beta_gamma_n17.py) | 5 error | `N17_ORIGINAL_ABI` (1), `ORIGINAL_COMMON_OWNER` (4) |
| [test_b017_native_beta_n16.py](../runtime/source/tests/test_b017_native_beta_n16.py) | 4 error | `ORIGINAL_COMMON_OWNER` (4) |
| [test_b017_native_d4_n21.py](../runtime/source/tests/test_b017_native_d4_n21.py) | 8 failed | `N21_ARCHIVE_AND_REPLAY` (8) |
| [test_b017_native_d4_n22.py](../runtime/source/tests/test_b017_native_d4_n22.py) | 7 failed | `N22_INHERITED_REPLAY` (7) |
| [test_b017_native_emission_n20.py](../runtime/source/tests/test_b017_native_emission_n20.py) | 8 error | `ORIGINAL_COMMON_OWNER` (8) |
| [test_b017_native_exp15.py](../runtime/source/tests/test_b017_native_exp15.py) | 4 error, 1 failed | `ORIGINAL_COMMON_OWNER` (5) |
| [test_b017_native_population_n18.py](../runtime/source/tests/test_b017_native_population_n18.py) | 6 error, 2 failed | `ORIGINAL_COMMON_OWNER` (8) |
| [test_b017_native_transition_n19.py](../runtime/source/tests/test_b017_native_transition_n19.py) | 3 failed | `ORIGINAL_COMMON_OWNER` (3) |
| [test_d24av_parent_quarter.py](../runtime/source/tests/test_d24av_parent_quarter.py) | 2 failed | `D24AV_PARENT_CERT` (2) |
| [test_d24az_independent_reviewer.py](../runtime/source/tests/test_d24az_independent_reviewer.py) | 19 failed | `D24AZ_WITNESS` (19) |
| [test_d24ba_independent_witness.py](../runtime/source/tests/test_d24ba_independent_witness.py) | 14 error, 1 failed | `D24BA_WITNESS` (15) |
| [test_d24bd_witness.py](../runtime/source/tests/test_d24bd_witness.py) | 1 failed | `D24BD_WITNESS` (1) |
| [test_d24bp_controlled_beta.py](../runtime/source/tests/test_d24bp_controlled_beta.py) | 2 failed | `D24BP_GATE` (2) |
| [test_d24bq_sixteenth_whole_history.py](../runtime/source/tests/test_d24bq_sixteenth_whole_history.py) | 4 error | `D24BQ_GATE` (4) |
| [test_e7_e3g_c_count_error.py](../runtime/source/tests/test_e7_e3g_c_count_error.py) | 1 failed | `E3G_COUNT_PROTOCOL` (1) |
| [test_e7_e3g_d18_initial_pair_extinct.py](../runtime/source/tests/test_e7_e3g_d18_initial_pair_extinct.py) | 1 failed | `STRICT_D18` (1) |
| [test_e7_e3g_d20_initial_pair_both_survive.py](../runtime/source/tests/test_e7_e3g_d20_initial_pair_both_survive.py) | 9 failed | `D20_FROZEN_STAGES` (9) |
| [test_e7_e3g_d21_complete_mixed_births.py](../runtime/source/tests/test_e7_e3g_d21_complete_mixed_births.py) | 2 failed | `D21_D14_INPUTS` (2) |
| [test_e7_e3g_d24i_source_bound.py](../runtime/source/tests/test_e7_e3g_d24i_source_bound.py) | 1 failed | `D24I_PARENT_LOCK` (1) |
| [test_e7_e3g_d24j_source_bound.py](../runtime/source/tests/test_e7_e3g_d24j_source_bound.py) | 1 failed | `D24J_PARENT_LOCK` (1) |
| [test_e7_e3g_d24k_source_bound.py](../runtime/source/tests/test_e7_e3g_d24k_source_bound.py) | 1 skipped | `D24K_PRIOR_SOURCE` (1) |
| [test_e7_e3g_d7_second_epoch_factors.py](../runtime/source/tests/test_e7_e3g_d7_second_epoch_factors.py) | 5 error, 5 failed | `D7_FROZEN_INPUTS` (10) |
| [test_e7_e3g_population_quadrature.py](../runtime/source/tests/test_e7_e3g_population_quadrature.py) | 1 failed | `E3G_POPULATION_STUDY` (1) |
| [test_e7_e3g_selected_gaussian.py](../runtime/source/tests/test_e7_e3g_selected_gaussian.py) | 1 failed | `E3G_SELECTED_STUDY` (1) |
| [test_e7_s2_physical_probe.py](../runtime/source/tests/test_e7_s2_physical_probe.py) | 3 failed | `S2_FROZEN_INPUTS` (3) |
| [test_e7_s7_d_frozen_study.py](../runtime/source/tests/test_e7_s7_d_frozen_study.py) | 11 failed | `S7D_FROZEN_INPUTS` (11) |
| [test_e7_s8_e_frozen_study.py](../runtime/source/tests/test_e7_s8_e_frozen_study.py) | 1 failed | `STRICT_S8E` (1) |
| [test_e7_s8_frozen_study.py](../runtime/source/tests/test_e7_s8_frozen_study.py) | 9 failed | `S8_FROZEN_INPUTS` (9) |
| [test_n30_durable_replay.py](../runtime/source/tests/test_n30_durable_replay.py) | 34 error | `N29_OBSERVATIONS` (34) |
| [test_n31_governed_worker.py](../runtime/source/tests/test_n31_governed_worker.py) | 34 error, 1 failed | `N29_OBSERVATIONS` (35) |
| [test_n32_local_boundary.py](../runtime/source/tests/test_n32_local_boundary.py) | 2 failed, 6 skipped | `HOST_QUALIFICATION` (6), `N32_PUBLIC_CAMPAIGN` (2) |
| [test_n33_namespace_broker.py](../runtime/source/tests/test_n33_namespace_broker.py) | 27 failed, 2 skipped | `HOST_QUALIFICATION` (2), `N29_OBSERVATIONS` (2), `N33_PUBLIC_ANCHORS` (25) |
| [test_n34_atomic_commit.py](../runtime/source/tests/test_n34_atomic_commit.py) | 9 error, 12 failed, 1 skipped | `HOST_QUALIFICATION` (1), `N29_OBSERVATIONS` (21) |
| [test_p0_posterior_witness.py](../runtime/source/tests/test_p0_posterior_witness.py) | 11 skipped | `N33_FROZEN_JOURNAL` (11) |
| [test_p1_n29_owner_integration.py](../runtime/source/tests/test_p1_n29_owner_integration.py) | 20 failed, 1 skipped | `HOST_QUALIFICATION` (1), `N29_OBSERVATIONS` (20) |
| [test_p1p2_r83_scalar_interval.py](../runtime/source/tests/test_p1p2_r83_scalar_interval.py) | 16 failed | `STRICT_R83` (16) |
| [test_r01_mot_intake_bridge.py](../runtime/source/tests/test_r01_mot_intake_bridge.py) | 3 failed | `BYTETRACK_PROCESS_PROFILE` (3) |
| [test_r02_detector_core.py](../runtime/source/tests/test_r02_detector_core.py) | 7 error, 2 failed | `R02_NATIVE_INPUTS` (9) |
| [test_r03_scene_pipeline.py](../runtime/source/tests/test_r03_scene_pipeline.py) | 2 error | `R02_NATIVE_INPUTS` (2) |
| [test_u01_branch_integration.py](../runtime/source/tests/test_u01_branch_integration.py) | 26 unobserved | `U01_ORIGINAL_SOURCE_MAPS` (26) |
| [test_u06_gp_graph_contract.py](../runtime/source/tests/test_u06_gp_graph_contract.py) | 2 failed | `TORCH_PROFILE` (2) |
| [test_u08_native_evaluation.py](../runtime/source/tests/test_u08_native_evaluation.py) | 15 error | `TRACKEVAL_ARCHIVE` (15) |
| [test_u08_native_pipeline.py](../runtime/source/tests/test_u08_native_pipeline.py) | 7 failed | `U08_NATIVE_ROOTS` (7) |
| [test_u08b_native_graph.py](../runtime/source/tests/test_u08b_native_graph.py) | 14 error | `TORCH_PROFILE` (14) |
| [test_u08c_bytetrack.py](../runtime/source/tests/test_u08c_bytetrack.py) | 41 failed | `BYTETRACK_ARCHIVE` (6), `BYTETRACK_PROCESS_PROFILE` (35) |

## Closing the remaining obligations

Recover original missing records from preserved upstream archives or immutable Git trees, verify their original recorded hashes and ownership, and stage them outside the current source while establishing provenance. A newly generated synthetic record may support a new development experiment, but it does not establish historical freeze order or replace an absent sealed record. Keep the historical/current-owner distinction when replaying U01 and the legacy overlays.

Execute the native branches only with their genuine pinned dependencies, roots, checkpoints and inputs. Run host-dependent assertions on the required qualified host. Review the current candidate's ci18 guest receipts separately. Until those obligations and independent scientific acceptance are satisfied, this census supports a scoped engineering assessment and **no full-build, scientific, deployment or release approval**.
