# DEV58 · Assembled mathematical review edition

DEV58 assembles a concrete **54-module review edition** from the frozen 51-module strict library, the ten previously reviewed sampling proof replacements, the finite extension candidate, the conditional partition candidate and the new [finite error-transport candidate](DEV58_LEAN.md). It builds in an isolated output directory. The accepted library, its default import root and its historical pin remain unchanged.

The assembly is reproducible with [check_dev58_math.py](diagnostics/check_dev58_math.py). Its static manifest names and hashes every candidate module. Static execution records `native=false`; only a completed pinned native execution writes a native result.

## Contents

| Component | Source and scope | Inventory |
| --- | --- | --- |
| Frozen strict library | Existing `5bc31d4` input set, including all declaration statements | 51 modules; 1,102 named reports; 2,435 existing kernel constants |
| Sampling replacement | Regenerated [12.51 candidate](BATCH12_51_OPTIMIZATION.md) in the isolated copy | Ten proof bodies; all 13 public headers and the private helper unchanged |
| Finite extensions | Exact unchanged [extension source](extensions/Extensions.lean.in) | 20 theorem reports plus six definitions/abbreviations |
| Conditional partitions | Exact unchanged [DEV56 candidate](diagnostics/Dev56Partition.lean.in) | 14 theorems and ten definitions; 24 named reports |
| Finite transport | New [DEV58 source](diagnostics/Dev58Transport.lean.in) | 12 theorems and two definitions; 14 named reports |

The extra sources have **64 explicit declarations and 58 named reports**. A complete native inventory also enumerates their compiler-generated constants. Counts of named reports, source declarations and native constants are separate quantities.

## Observed native execution

The [preserved result](evidence/DEV58_MATHEMATICS.json) records an actual Lean **4.35.0**, compiler commit `eb6cafb7290e8bd5f2937522d8d804f58f02bafc`, execution on the staged candidate. All **54 modules elaborated successfully**. The baseline's **1,102 named reports** matched exactly. All **2,435 existing kernel types, owners, kinds, flags and axiom lists** matched the stock build.

The three added modules contribute **80 native constants**: 31 from the extensions, 28 from the partition candidate and 21 from DEV58 transport. All 80 have empty axiom lists, including their 16 generated constants. The full candidate has **2,515 native constants**: 2,500 with empty axiom lists and the same 15 existing generated records with conventional foundation dependencies. No extra axiom dependency appeared. The 58 extra named reports also matched exactly.

Direct proof dependencies changed for exactly the ten selected sampling theorem bodies. The result lists every addition and removal. The added dependencies are existing constructive arithmetic lemmas, the already present `squareSum`, the revised `firstStepCollect`, `Nat.mul_one` and reflexive equality. None changes the public statements or axiom sets.

The [deterministic evidence archive](evidence/DEV58_MATHEMATICS.zip) has 58 entries: the native result, the stock named report, both complete native inventories and all 54 module logs. It is 776,926 bytes, SHA-256 `f429499812d03551dc9996425233c20a524a2daeab9d190914425b3edc144807`. It contains no compiled object files. The source-map digest is `8842a849609552e2a305940129cac36dbfd2217227d9f8c1d06475dd9090311b`.

The [saved-evidence checker](diagnostics/check_dev58_math_receipt.py) pins the raw receipt, archive and native checker, then rechecks the actual compiler logs and native comparisons against current proof inputs. Its output explicitly records `fresh_native_execution=false`.

```bash
python3 -I -B verification/diagnostics/check_dev58_math_receipt.py
python3 -I -B verification/diagnostics/test_dev58_math_receipt.py -v
```

All seven saved-evidence control tests passed. They include rehashed mutations of a kernel type and an axiom report, a missing module log, duplicate JSON keys and Boolean/integer confusion in execution and admission fields. These controls are additional to the nine source/finite-arithmetic tests and do not count as additional native elaborations.

## What the native comparison checks

The checker first re-elaborates the stock root and requires exact equality with all 1,102 frozen named reports. It then inventories the stock kernel constants, including their owning modules, kinds, flags, types, axiom lists and direct proof-body dependencies.

The candidate search path excludes every stock FFBBP build directory. All 54 candidate modules are built from the staged, hash-identified source bytes. The one known `rareDenPositive` linter warning is compared against a fresh stock elaboration of the same frozen module; all other warnings are errors. No old `.olean` is copied into the candidate.

All 2,435 existing constants must retain identical kernel types, module ownership, kind, privacy/unsafe flags and axiom lists. Direct proof dependencies are compared separately. Changes are permitted only for the ten selected sampling theorem bodies, and the result lists their added and removed dependencies. This makes the proof refactoring reviewable instead of hiding it behind type equality.

Every explicit added source declaration must map to its owning native record. Generated constants are included in the native inventory and checked for trust requirements. The output source map must still match the exact bytes that were compiled. An unexpected source change, missing report, extra baseline constant, changed type, changed axiom set or dependency change outside the selected proofs refuses the result.

## Review disposition

The edition is a **review candidate**, with `admitted=false`. It makes the next adoption decision concrete without replacing the accepted baseline in this change. The ten sampling replacements retain the previously measured compilation benefit, but this edition comparison does not claim another timing benchmark or runtime acceleration.

The scope decisions in [DEV56_EDITION_REVIEW.md](DEV56_EDITION_REVIEW.md) remain applicable to the unchanged extension and partition sources. In particular:

- The four-phase process proves the stated finite/shift facts. The comparison with a separate independent fair-bit process remains outside that source.
- Chebyshev and sample-size implications are finite and use their supplied event and variance premises. A strong law, exponential-tail result or adaptive sampling guarantee is separate.
- Identifiability concerns attainable observations and the codomains stated in each theorem. No measurable extension is added.
- Partition bounds require actual local mass, evidence and moment enclosures. There is no assumed within-cell independence, and no theorem establishes upstream numerical provenance.
- The DEV58 transition theorem uses coefficient one. DEV54's Dobrushin improvement and perturbed-likelihood amplification formula are not newly formalized by this edition.

Adopting this edition as the strict default would require a separately reviewed change to the edition pin, root/import surface, expected inventory, statement crosswalk and reproduction records. Independent statement review and independent replay remain open. The assembled result carries no scientific or release acceptance.
