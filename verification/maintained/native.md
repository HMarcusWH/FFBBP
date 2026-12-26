# Native checks and their prerequisites

[The validation controls](native_cases.py) exercise the production validators before any third-party implementation loads. They use the full filename sets in the public manifests and distinct inert bytes for each path. The temporary locks apply only to these validator tests. Each control first proves the valid input passes the relevant check, then requires the exact intended refusal. The original inference and evaluation fixtures stay separate.

| Public counterpart | Cases | Input and required behavior |
| --- | ---: | --- |
| ByteTrack archive | 5 | Stage all 182 files successfully. After recomputing the outer digest, reject extra and duplicate members, wrong content, unsafe paths and symbolic links. |
| R02 tree | 2 | Validate all 182 paths using the shared NumPy version. Reject substitution of the postprocessor or addition of an unexpected file. |
| TrackEval admission | 4 | Verify all 86 archive members. Require the dedicated process, detect changed bytes and missing membership, and reject a zero timeout. |
| Stone Soup source | 1 | Verify all 543 source paths. An absent package reaches the package check. A changed hash must stop at the manifest check. |

These 12 controls run alongside the existing portable cases. The [ByteTrack admission checks](owners.py) also require separate refusals for permission, process, thread and a missing LAP root.

## External environments

The [identity list](external.json) keeps these checks outside the public pass count. Each requires actual third-party inputs or a pinned execution profile.

| Group | Cases | Remaining prerequisite |
| --- | ---: | --- |
| ByteTrack runtime archive | 1 | Exact original 182-file ZIP, including native extensions |
| ByteTrack process profile | 38 | Dedicated sequential process with the locked Python and Torch versions and four vendor roots. Includes the three R01 bridge runs. |
| R02 and R03 | 9 | Locked RF-DETR runtime, trained checkpoint and image inputs. The two scene runs also require ByteTrack. |
| TrackEval archive | 11 | Original archive and evaluator worker. The work-budget control constructs the native dataset and metrics before comparing the work limit. |
| Stone Soup and TrackEval roots | 6 | Pinned Python trees for the genuine tracking and evaluation algorithms |
| U08B graph | 14 | Source-locked PyG 2.9.0 and xxhash 4.1.0 in the required Torch environment |

The [native profile guide](../dev61/native/README.md) records the historical worker setup. The public CPU backend job has a different graph dependency profile. Only runs against the corrected source and the actual required dependencies can supply current results for the external cases.
