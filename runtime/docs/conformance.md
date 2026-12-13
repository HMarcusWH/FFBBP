# U08 synthetic interface conformance

The harness exercises five private adapter contracts on a 4 × 4 colour chart and two four-frame detection streams. **No vendor backend ran.** The current environment lacks the admitted model assets and worker environments. All five native qualification decisions remain open.

Run from the private build root.

```bash
PYTHONPATH=source python3 source/scripts/advance_conformance.py --verify
PYTHONPATH=source python3 -m unittest discover -s tests -p 'test_conformance*.py'
```

The receipt in `records/conformance.json` pins the canonical backlog and two R93 modules. For each task it records the five execution step IDs, the contract digest, required evidence and refusal. Native requests always fail until a separate reviewed implementation can admit the actual dependencies and permissions. Golden arrays check exact shapes, dtypes and finite values. Score and coordinate differences use an absolute tolerance of 10⁻¹² with zero relative tolerance. Discrete outputs must match exactly.

| Pending worker | Local checks | Outstanding native evidence |
|---|---|---|
| B036 MMDetection | Detector-shaped tile records, 2× inverse scaling, dense mask grid, class and empty input, candidate revision | Genuine DetDataSample, pipeline, operator compatibility, checkpoint and permissions |
| B037 FastReID | Unresized exclusive crop, BGR to RGB conversion, supplied two-vector normalization, stale parent refusal | Licensed checkpoint, model preprocessing and independently produced embeddings |
| B038 MMPose | Two synthetic corners or centres, visibility, inverse transform, no empty-input fallback, no inferred covariance | Native skeleton, model revisions, calibrated uncertainty and held-out comparisons |
| B041 BoT-SORT | Supplied synthetic affine matrix, reset and no-ReID trace, unavailable mode refusal | Genuine camera compensation, cost, rights and native parity for each declared mode |
| B042 OC-SORT | Fresh immutable float64 N × 5 frame arrays, two consecutive empty frames, all-empty scene, ordering and reset | Native update, aging, reappearance and output parity against the chosen version |

The local U08 parser and ByteTrack frame validator consume a synthetic public-format stream. The retained MOT serializer processes a fixed format control. No tracking predictions, actual image inputs, physical identities or posterior factors are generated. The wrapper transcript tests cover the call contract only. Native state changes, parameter equivalence, ABI, runtime costs and empirical quality need separate evidence.
