# Batch 12.27 R1 — initial-level normalization repair

Date: 2026-12-08. Pinned failed candidate `ad58fff3a08a46724c5eada88fe503096955589e`; tested merge preview `f5ccaffbc8af9dfd0061b15c1520fb21ea3f6e26`. Parent main `f6bd525dfb7c477fdbd7cd40738c2e1e48c86792`. [Failed PR run 47958519443](https://github.com/HMarcusWH/FFBBP/actions/runs/47958519443), Lean job 147114548858, Python job 147114549250. Both jobs checked out the exact preview; candidate-to-preview comparison was empty.

The full Python regression passed 126 methods in 1.646 seconds. Dependency resolution and the separate 68-name primitive diagnostic passed. Compilation of the new fixed-fixture module failed at line 129, reporting the same maximum-recursion-depth error twice on g99InitialLevel. The 1,075-name strict audit was skipped; no new named axiom result is asserted. The 65 inherited lint warning entries remain, with no new-module warnings in this failed run. No mathematical counterexample, statement change or demonstrated axiom failure is implicated by the reported diagnostic.

## Retained failed evidence

[Artifact 16122447555](https://github.com/HMarcusWH/FFBBP/actions/runs/47958519443/artifacts/16122447555) was downloaded and inspected locally. Archive size 3,692 bytes; SHA-256 `f4fe29ff2a1f6189997748099fbb5fd25417115125432c0cc828732601e47906`; ZIP CRC verification passed.

| Member | Bytes | SHA-256 | Git blob |
| --- | ---: | --- | --- |
| lake-manifest.json | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a | d0d5afd6f802f8159255011089485e0806a64fc1 |
| lean-build.log | 18392 | 74e9501785c2b53a25d05edc8b2fb2d6b5847205da61339d3bd2ad912f6ce9b2 | bea897d29fec685e1c13dd57d3fe41530e55200b |
| int-primitive-audit.log | 3242 | bb022bb198fffb626bb4914c0c38eed062a51e377bb1d80e3754a2266bb3d0ba | c7b23a11d46b37389d503144da50a1644d18bba3 |

The full 303-line archived build log was reconstructed from the hosted job's build output and checked by exact Git blob identity against the locally inspected ZIP member. It is permanently retained in [the failed build record](evidence/BATCH12_27_INITIAL_FAILED_BUILD.log). The manifest matches the accepted dependency manifest and the primitive diagnostic matches the already permanent [primitive record](evidence/BATCH12_25_R1_INT_PRIMITIVE_AUDIT.txt), 19 empty and 49 propext-dependent reports. No lean-smoke.log was generated. The failed source remains available at its pinned commit, blob `206c6cd2979f2ac36496f69e433c2e336540541b`.

## R1 proof-only replacement

Replace the implicit reflexivity proof of g99InitialLevel with an explicit cross-multiplied arithmetic equality:

```lean
theorem g99InitialLevel (e : Expert) (x : Atom) :
    RatioEq (levelValue e .initial x) oneRatio := by
  change levelDen * 1 = 1 * levelDen
  exact (Nat.mul_one levelDen).trans
    (Nat.one_mul levelDen).symm
```

The two arithmetic lemmas occur in the accepted empty-axiom FiniteLaw.probabilityComplement proof. This supplies a grounded candidate proof route, not a native verification result. Reversing this single replacement restores the exact failed source. All 35 new statements, 1,040 prior names, 126 regression methods, definitions, workflow, lock, strict audit policy and prior proof bodies are preserved. No recursion-limit adjustment, global option change, new assumption or tactic bypass is introduced. If the error persists, inspect the precise reduction path before considering any narrowly scoped elaboration-limit adjustment; do not weaken the mathematical gate.

No local Lean or Lake executable is available. The next hosted run must compile the library, pass every one of the 1,075 named exact empty-axiom reports, and pass all 126 regression methods. Additional observed failures must be retained and repaired individually. Merge, main replay, permanent acceptance, independent review/reproduction and broader analytical obligations remain separate. Main is unchanged.
