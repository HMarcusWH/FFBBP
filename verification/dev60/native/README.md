# DEV60 native worker evidence

This opt-in experiment connects the existing U08 MOT parser to three unmodified
OC-SORT core source files. A separate process calls the same OC-SORT revision
directly. The U08 evaluator then scores the wrapped predictions using the
retained TrackEval code. The inputs are synthetic rectangles. No worker owns
a posterior, labels a real scene or earns qualification in this experiment.

## Observations

The two runs on Linux x86_64 produced the same direct and wrapped traces,
the same prepared scoring bundle and the same complete metric digest.
[Recorded observations](native_observations.json) retain the input, source and
output hashes. Timing and stderr are separate in the private logs.

| CPython | NumPy | SciPy | Direct vs wrapped | TrackEval vs tiny oracle | Upstream component probes |
| --- | --- | --- | --- | --- | --- |
| 3.12.16 | 2.3.5 | 1.17.0 | 33/33 frames | 6/6 scenes | 4/4 |
| 3.13.5 | 2.2.4 | 1.15.3 | 33/33 frames | 6/6 scenes | 4/4 |

The same cases were repeated across profiles. These counts describe the
checked fixtures. They carry no population-level accuracy interpretation.
Both runs use the upstream SciPy assignment fallback with LAP absent.
The imported FilterPy source subset comes from tag 1.4.5, commit
`582885dd9e01c2784a5786b02fb527b46f090370`. This is a new bounded profile.
The historical dependency and default runtime admission checks remain intact.

The inherited suites also passed in a separate CPython 3.12.16 process.
The 75 U08 evaluation cases cover the original native metric oracles,
distractor handling, pooling and refusal paths. The 29 pipeline cases include
actual Stone Soup Kalman updates and TrackEval known answers. The 9
conformance tests still require refusal of unrestricted worker admission.
These 113 cases include unit controls. They do not represent 113 native runs.
The local pytest 8.4.2, pluggy 1.6.0 and iniconfig 2.1.0 runner used upstream
source checkouts with tag-derived version modules. It was outside the
original wheel profile. The private evidence includes JUnit and runner IDs.
No historical observed-pass totals have been incremented here.

## B042 and B043 semantics

The parser accepts the public detection role only. It converts one-origin
left/top/width/height into zero-origin half-open corners. The adapter scales
the coordinates to the detector grid and supplies a fresh, writable copy to
upstream, which divides its input in place. The original arrays must own their
memory, remain read-only and preserve their hashes. The fixture accepts
finite scores in [0, 1], up to 64 frames, 16 rows per frame and 256 total.
Scores are detector inputs without probability calibration.

Each scene starts a new tracker. OC-SORT uses a class-level identity counter,
so this experiment runs sequences serially. The native `None` branch leaves
the frame clock unchanged. Every declared opportunity therefore receives an
array, including `float64[0,5]` on empty frames. Two misses age a retained
track. A third miss expires it under the frozen maximum age of two.
The tests also cover an all-empty sequence, the strict score threshold,
irregular observation gaps on the declared frame grid and two simultaneous
boxes. No interpolation or arbitrary time-step model is claimed.

Only after the comparator processes exit does the evaluator create the
synthetic truth tables. The sequence names are placeholders required by the
MOT format. Original input roles, one-based output translation and the U08
worker process are preserved. For all six sequences the existing brute-force
oracle checks IDTP, IDFP, IDFN, IDF1 and all 19 thresholds of HOTA, DetA and
AssA at absolute tolerance `1e-12` with zero relative tolerance.
CLEAR is recorded in the complete metric digest. The oracle covers
unambiguous matching only. The scorer works under the same administrator.
Process sequencing does not establish independent label custody or a sandbox.

## What was recovered

[Archive pins](archive_pins.json) cover 12 source ZIPs, 282,901,628 bytes and
9,610 non-directory members. Each map digest hashes the UTF-8 compact sorted
JSON object from exact ZIP member name to SHA-256. Commit strings come from
the ZIP comments. No upstream signature check is implied. License labels
describe the root files only. MMPose has additional algorithm-specific terms,
BoT-SORT bundles third-party components, and the JRDB-Social snapshot has
no root license in this inventory. No source ZIP, checkpoint, original scene
or label is redistributed here.

A byte comparison of locked members against the source archives found
exact matches for all 661 PyG package members, 156 ByteTrack members,
86 TrackEval members and 543 Stone Soup Python files. Of the 182 R02
wheel members, only 103 matched the archived RF-DETR develop tree under
`src/`. A further 58 had the same path but changed bytes, and 21 paths
were absent from that source layout, including wheel metadata. The
develop ZIP cannot replace the R02 wheel.

A private reconciliation read 25 historical files including 115 ZIP members.
Its evidence index SHA-256 is
`dde81bb3a4f43ee8abf69cf6af636d2724cf48d3d5255e464d558fc149134e94`.
The findings below keep historical executions separate from the new probes.

| Requirement or worker | Source or receipt finding | Remaining evidence |
| --- | --- | --- |
| B035 RF-DETR | The R02 vendor artifact, checkpoint and four matched development comparisons agree with the recorded lock. The archived develop ZIP reports `eca736a`, distinct from the admitted CI source `32f70fa`. R64C retains three failed stages before the R4 pass. | No fresh model execution here. Confirm checkpoint rights, training exposure, taxonomy, deployed interface and independent preprocessing parity. |
| B036 MMDetection | Native `bbox_overlaps` passed half-open IoU, IoF and empty shapes. Source requires MMCV in [2.0.0rc4, 2.2.0) and MMEngine in [0.7.1, 1.0.0). | Install the exact ABI and verify a licensed detector, rescaling, masks and taxonomy. |
| B037 FastReID | The original Python rank function excluded a same-camera match and returned the expected CMC, AP and INP. The model's preprocessing normalizes its input in place. | Verify actual RGB crops on owned buffers, checkpoint, embedding parity and detector dependence. The Cython rank extension was absent. |
| B038 MMPose | Native keypoint flipping passed visibility permutation, involution and empty shapes. The top-down API falls back to a full-image box for empty input. | A detector-dependent worker must short-circuit missing parents. Pin the skeleton, checkpoint and visibility model, then evaluate calibration separately. |
| GPyTorch | R16, R17 and R30 contain reference or preflight evidence only. The DEV54 CPU environment supplies a separate native comparison. | No fresh PyTorch installation here. Keep the historical profile and later installed profile distinct. |
| PyG | The U08B archive and xxhash identity agree with the original lock. U08B exercised 74 support terms with an untrained network. R15 rejected the trained proposal on its primary metric. | Retain that negative result. Do not promote the trained model from the untrained replay. |
| B040 ByteTrack | The U08C dependency record equals the retained lock. Historical seven-sequence parity spans 5,316 frames. R53 recorded a combined timeout before separate component passes. R54/R55 retain 24 metric records. The R55 rebuilt Cython binary differed in bytes. | Reinstall the exact Torch and native extension profile, independently check immutable detector inputs and cross-platform resets. |
| B041 BoT-SORT | Unchanged Kalman code passed the constant-velocity mean check, positive covariance and batch vs scalar parity. | The camera compensation, assignment extensions and optional ReID pipeline still require native end-to-end testing. |
| B042 OC-SORT | The new direct and wrapped paths agree on boxes, local IDs, frame times and track ages. | Independently replay the exact comparator and qualify upstream B035 and B008. |
| B043 TrackEval | The archived source exactly matches the existing lock. The historical 21 views cover seven physical sequences. The new synthetic evaluator reproduced the tiny oracle. | Independent administration, protected scoring, B040–B042 integration and admitted scenes remain open. |

The four component checks load individual upstream files by hash. They
exclude the frameworks' package initialization, trained models and unrelated
optional extensions. The archived TrackEval import reported missing
`pycocotools` for the unused BURST dataset. Upstream OC-SORT and FilterPy
also emit string-escape warnings. Full dependency closure and GPU behavior
remain unverified in this profile.

## Reproduction

From the repository root, run the 13 public controls using NumPy and SciPy.

```bash
python -I -B verification/dev60/native/test_native_dev60.py -v
```

For a fresh native replay, independently obtain the exact 12 source archives
listed above and a checkout of [FilterPy 1.4.5](https://github.com/rlabbe/filterpy/tree/582885dd9e01c2784a5786b02fb527b46f090370).
Set the three shell variables below to the directory of ZIPs, the FilterPy
checkout root and a new external output path. Use either observed interpreter
profile with LAP absent. The runner imports the pinned source code in
temporary workers. Execute it in an environment appropriate for third-party
research code. Each worker has a 45-second timeout. The source archives,
FilterPy and their dependencies remain external to the runtime distribution.

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -I -B \
  verification/dev60/native/native_replay.py \
  --archives "$ARCHIVE_DIR" --filterpy "$FILTERPY_DIR" --out "$FRESH_OUT"
```

The generated `receipt.json` reports one environment. The committed summary
combines the two runs only after every field other than environment agrees.
Public controls check the receipt and source bindings. Only the private-input
command re-executes the native code.
