# DEV58 — explicit native research profile

`FFBBP_DEV58_NATIVE_RESEARCH_V1` admits the previously measured compatibility
derivation for an **explicitly selected synthetic research replay**. The
[runner](diagnostics/dev58_native.py) requires this exact profile identifier,
checks the complete source and asset inventories, then creates a separate
runtime owner with two versioned compatibility locks. It leaves the repository's
default locks and every historical runtime source file unchanged.

This is a narrower admission than making the profile the default for deployed
inference. `default_runtime_admission`, `host_qualified`,
`independent_acceptance`, `universal_input_equivalence` and
`release_authorized` remain false in the [receipt](evidence/DEV58_NATIVE.json).

## Derivation and provenance

The exact DEV57 changes remain the entire vendor delta: THOP uses the pinned
packaging version comparator, and RF-DETR diagnoses its missing optional
platform extension when the unavailable API is requested instead of emitting
an import-time warning. No global warning filter is installed. All five
optional platform exports still fail on access and their download registry
stays empty. The historical tracker file lock, tracker archive lock and
detector file lock still reject the derived inputs.

The explicit DEV58 locks add their profile name, admitted use and parent-lock
digest to those same measured dependency identities. The graph code, tracking
algorithm, compiled extensions, detector inference, checkpoint and retained
development images keep their original bytes. Complete before/after source
and asset inventories are checked. Python 3.13.5, Torch 2.10.0+cpu, NumPy
2.3.5, packaging 26.4 and every other installed distribution must match the
recorded environment; this is not an ABI portability claim.

## Actual campaigns

| Complete module | Original dependencies, ordinary warnings | Explicit research profile, warnings as errors |
| --- | ---: | ---: |
| Native graph | 19 passed | 19 passed |
| ByteTrack | 87 passed | 87 passed |
| Intake | 37 passed | 37 passed |
| Detector | 61 passed | 61 passed |
| Scene pipeline | 68 passed | 68 passed |
| **Total** | **272 passed** | **272 passed** |

The two campaigns execute the same 272 identities under different profiles;
they do not constitute 544 distinct historical tests. Fresh paired numerical
probes compare nine synthetic tracking sequences and four retained images.
Tracker output rows and frame traces, detector state, preprocessing, logits,
boxes and detections must match exactly. Equality is established on those
measured inputs, with no numerical tolerance introduced by this probe.

The original asset cache is rehashed before use. It supplies bytes, not fresh
execution evidence: the DEV58 runner actually repeats both campaigns and
paired probes. Raw logs and restricted assets remain external; the public
receipt records exact identity sets, outcomes, process return codes and raw
artifact digests. The saved-receipt checker does not pretend to run inference.

## Reproduction

First reproduce the separate DEV57 asset cache at its recorded source commit,
as described in [DEV57_NATIVE.md](DEV57_NATIVE.md). Then, in the unchanged
native dependency environment and a DEV58 checkout:

```bash
"$NATIVE_PYTHON" -I -B verification/diagnostics/dev58_native.py \
  --profile FFBBP_DEV58_NATIVE_RESEARCH_V1 \
  --cache "$VERIFIED_DEV57_CACHE" --out "$NEW_PRIVATE_OUTPUT"
```

An omitted, default or unrecognized profile is refused before staging.
The ordinary public evidence checks need only standard-library Python:

```bash
python3 -I -B verification/diagnostics/dev58_native.py --check
python3 -I -B verification/diagnostics/test_dev58_native.py -v
```

The public profile record does not redistribute checkpoints or vendor assets,
settle their rights, establish real-motion accuracy, or replace independently
administered host and scientific qualification.
