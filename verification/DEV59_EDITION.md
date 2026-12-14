# DEV59 — Assembled mathematical review edition

The DEV59 candidate contains **58 modules**: the complete 54-module DEV58 review edition and four new modules for constructive arithmetic, Dobrushin contraction, likelihood normalization and finite operation composition. Assembly and native checking are implemented in [dev59_mathematics.py](diagnostics/dev59_mathematics.py). The default 51-module strict library and its edition pin are unchanged.

## Inventory

| Layer | Modules | Explicit new declarations | Named reports |
| --- | ---: | ---: | ---: |
| Accepted strict baseline | 51 | Existing library | 1,102 preserved |
| Inherited DEV58 extensions, partition and transport | 3 | 64 preserved | 58 preserved |
| DEV59 arithmetic | 1 | 40 | 40 |
| DEV59 contraction | 1 | 17 | 17 |
| DEV59 normalization | 1 | 15 | 15 |
| DEV59 composition | 1 | 17 | 17 |
| Complete review candidate | 58 | 153 across the added candidate modules | 1,249 total |

DEV59 contributes **89 named declarations**, including 67 theorems, 19 definitions and three types. The complete native result additionally records every compiler-generated constant. A named-report count is not a kernel-constant count.

The final native inventory has **2,650 constants**. All **2,435 strict constants** retain identical kernel types, owners, kinds, flags and axiom lists. All **2,515 DEV58 candidate constants** retain identical complete native records, including direct proof dependencies. The only changes relative to the stock strict proof dependencies remain the same ten previously reviewed sampling proof replacements.

The **135 DEV59 native constants**, including 46 generated constants, all have empty axiom lists and are safe. The inherited 80 candidate constants also retain empty axiom lists. The complete candidate therefore has 2,635 empty-axiom records and the same 15 existing generated records with conventional foundation dependencies. The new state structure does not request Lean's optional propositional-equality injectivity simplifier; its operational proofs use projections and recursors. The complete native audit, including generated records, enforces this trust boundary.

## Native execution and preserved evidence

The authoritative successful execution is [DEV59_MATHEMATICS.json](evidence/DEV59_MATHEMATICS.json). Its deterministic [archive](evidence/DEV59_MATHEMATICS.zip) contains the result, the stock named-report log, both complete native inventories and all 58 module logs: **62 entries**, with no compiled object files. The archive is 825,595 bytes, SHA-256 `7ab2c5c207414945e950a9d966998ab5c99a1eb3df02c8d4945eda9fedc5da7c`. The exact public receipt is SHA-256 `0750b56707cbf428ccbbfeec261d79bd39ca06d81000819940c6197dce98f434`.

The compiler is the existing pinned Lean **4.35.0**, commit `eb6cafb7290e8bd5f2937522d8d804f58f02bafc`. The candidate source-map SHA-256 is `3108765d6df7376ef65424d81f8e502ebe3e090b9c74b52e347ff34cda0f41e7`. The receipt names and hashes every exact source compiled, and records the compiler binary hash and each module's exit status and output hash.

The native checker:

1. Validates the frozen DEV58 sources and saved native inventory before using them as the inherited reference.
2. Re-elaborates the stock root and requires exact equality with all 1,102 expected named reports.
3. Enumerates the stock kernel constants, including types and direct dependencies.
4. Builds all 58 candidate modules from staged source bytes. Its search path excludes every stock FFBBP build directory; no old FFBBP object is copied into the candidate.
5. Compares every strict constant and all 2,515 inherited candidate constants against their appropriate references.
6. Requires all 89 new named reports and checks all generated new constants for additional axioms or unsafe declarations.
7. Checks that the staged source bytes still match the source map after execution.

The one inherited `rareDenPositive` linter warning is compared with a fresh stock elaboration. All other warnings are errors. Static mode records `native=false`; only a completed pinned native run writes `native=true` and a successful exit code.

## Reproduction

Static source assembly, saved-execution validation and the 13 integrity/correspondence tests:

```bash
python3 -I -B verification/diagnostics/dev59_mathematics.py
python3 -I -B verification/diagnostics/dev59_mathematics.py --saved
python3 -I -B verification/diagnostics/test_dev59_mathematics.py -v
python3 -I -B verification/diagnostics/dev59_math_correspondence.py \
  --check verification/evidence/DEV59_CORRESPONDENCE.json
```

A saved-evidence check does **not** run Lean. It pins the native receipt, archive and runner; checks exact archive membership, source identities, all module logs and native comparisons; and returns `fresh_native_execution=false`.

After building the stock project with the pinned compiler, perform a new native execution in an unused directory:

```bash
lake build FFBBP
lake env python3 -I -B - "$RUNNER_TEMP/dev59-mathematics" <<'PY'
import os
from pathlib import Path
import subprocess
import sys

paths = [str(Path(p).resolve()) for p in os.environ['LEAN_PATH'].split(os.pathsep)
         if p and Path(p).is_dir()]
if not paths:
    raise SystemExit('DEV59: no existing Lean library directories')
command = [sys.executable, '-I', '-B', 'verification/diagnostics/dev59_mathematics.py',
           '--native', '--output', sys.argv[1]]
for path in paths:
    command.extend(['--dependency', path])
subprocess.run(command, check=True)
PY
```

For an already installed pinned compiler, `--lean-bin` and repeated `--dependency` options provide the same interface. Exactly one dependency directory must contain the stock `FFBBP.olean`; all imported package directories must exist. Selecting only existing directories permits minimal caches without accepting missing required imports.

## Review disposition and adoption

The candidate is `FFBBP_ABSTRACT_MATH_DEV59_REVIEW_1`, with `admitted=false`. No default root, strict edition pin, historical expected report or accepted proof source is replaced. Its source, complete native inventory, statement crosswalk and reproduction records make a later adoption decision reviewable.

This change proves finite mathematical statements. It does not prove the Python implementation, validate all upstream enclosures, introduce independent acceptance, certify a continuous-to-atomic TV comparison or authorize release. [DEV59_MATHEMATICS.md](DEV59_MATHEMATICS.md) states the quantifiers and premises; [DEV59_CORRESPONDENCE.md](DEV59_CORRESPONDENCE.md) maps the implemented computations to those statements.
