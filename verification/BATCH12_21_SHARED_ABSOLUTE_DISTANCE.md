# Batch 12.21 — G68 finite shared-law absolute-distance bound

Pinned parent: `789752b363c4d8bfaec21318ec08777d5bccfc7d`. Entry: reconciled Batch 12.20 and [G68–G69 statement review](G68_G69_STATEMENT_REVIEW.md), 845 named empty-axiom reports, 120 regression methods, 201 native build jobs. This is a standalone textbook finite-probability candidate. G68 is addressed first; G69 is a separate open statement. The common positive finite law is explicitly shared and scalar coordinates are natural numbers. No observation model, estimation algorithm, application or real-valued probability theorem is introduced.

## Candidate statements

- `FFBBP.SharedAbsoluteDistance.gapSymmetry`
- `FFBBP.SharedAbsoluteDistance.gapOfOrdered`
- `FFBBP.SharedAbsoluteDistance.gapLeftBound`
- `FFBBP.SharedAbsoluteDistance.cancelAddRight`
- `FFBBP.SharedAbsoluteDistance.subBoundFromAdd`
- `FFBBP.SharedAbsoluteDistance.gapFromTwoBounds`
- `FFBBP.SharedAbsoluteDistance.gapPathBound`
- `FFBBP.SharedAbsoluteDistance.absoluteTriangle`
- `FFBBP.SharedAbsoluteDistance.weightedSumMonotone`
- `FFBBP.SharedAbsoluteDistance.weightedAbsoluteSumBound`
- `FFBBP.SharedAbsoluteDistance.halfBoundFromSum`
- `FFBBP.SharedAbsoluteDistance.sharedAbsoluteDistanceLowerBound`

The first eight declarations give separately auditable arithmetic identities and triangle inequality without editing the historical private helper bodies. The next three establish monotonic weighted summation, the triangle sum bound, and the elementary half-sum inequality. The final statement compares two actual finite normalized expected absolute distances to fixed endpoints, under a single positive-mass law and an arbitrary abstract scalar function. It neither derives a common law from equality of marginals nor covers two distinct laws. All statements concern exact natural arithmetic and cross-multiplied rational comparisons.

## Verification and acceptance

- Native Lean build and 857 exact named empty-axiom reports, with ordered root/workflow inventory agreement; all 121 Python methods.
- Preserve the exact prior 845-report prefix, prior source statements and proof bodies, pinned dependencies, frozen RC1, and all historical evidence.
- Inspect actual CI results, archive bytes and tested source identity; main replay and evidence reconciliation before acceptance.

The new isolated Python method ran successfully under Python 3.13.5 (one method in 0.018 s). It checks 343 pointwise triangle cases, 9,261 positive-mass weighted-law cases (49 ordered endpoint pairs times three abstract coordinate maps times 63 weight configurations), and both equalities in each of 49 equally weighted two-point fixtures. Method bytes: 1,152; SHA-256 `66b0a4c8376586e831b64481d11ab80364c05344505f6c5b1c7e8d8021cb5e94`; FNV-1a 64-bit `b6d0b87380084954`. The appended text matches length and FNV checksum. This isolated run is not a full-suite or Lean run. Static checks recover the predecessor root, workflow and regression text exactly upon removal of the additions.

**Initial candidate status (superseded by the final acceptance below): native verification pending.** Local Lean unavailable. G69, general real-valued and measure-theoretic extensions, independent review/reproduction, library-wide assurance, licensing and release authorization remain outstanding. Historical review sets and the strict acceptance policy are unchanged.

## Final acceptance — 2026-12-06

**Accepted, merged and main replay reconciled within the standalone finite natural-coordinate shared-law scope only.** [PR #35](https://github.com/HMarcusWH/FFBBP/pull/35) passed [PR run 47682124305](https://github.com/HMarcusWH/FFBBP/actions/runs/47682124305) and merged at `a2dc1848c3d3147b640ddfd635c166cf0dfd8023`. [Main run 47695317249](https://github.com/HMarcusWH/FFBBP/actions/runs/47695317249) passed both jobs: 857 unique exact named empty-axiom reports, 121 regression methods and 202 native build jobs. Main Python job 146226849683 ran 121 tests in 1.800 s (OK), including the new method; Lean job 146226849467 completed 202 build jobs. Ordered root/workflow audit inventories agree at 857 names. The main Lean log contains 54 nonblocking warning entries.

Candidate `7bc162f024111037fafc32c37dac75cfc57fe2ad`, tested PR merge preview `435faee9017850f0565b8944ec82abd7871ec38f` and actual main merge all have tree `4ef537edf706ed5c545ad9ce909f7f9587bc928c`. Direct candidate-to-merge comparison shows no changed files.

The following original archives were freshly downloaded, locally rehashed, CRC checked and compared. Each contains exactly the expected three evidence members.

| Archive | Bytes | SHA-256 |
| --- | ---: | --- |
| Batch 12.20 main 15998214998 | 17963 | 539feec3d097ec4420a5d92eb9a28135e2013978c1885bc79d37c0322301f167 |
| Batch 12.21 PR 16005749804 | 18298 | fdc4220d2cb89067cfd5fe9903c7f2e0dc04f5e194db3b0ac89ed0a4f724dd74 |
| Batch 12.21 main 16006658494 | 18306 | c49f58e4bbaae064579c688e49424de856ed4b05267c09d75f21660f27c571d5 |

All manifests are identical (3,123 bytes; SHA-256 `4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a`). PR and main reports are identical (65,779 bytes; SHA-256 `001f0df419eac471620a19fde3d5348d0c89a496d653141f6d770a62a0a5f63b`; Git blob `759d24a51099f7eac8c08e93e5e6ab41ae152742`). The previous 64,836-byte, 845-line report is the exact byte prefix. The [permanent report](evidence/BATCH12_21_AXIOM_REPORT.txt) matches the archived bytes by Git blob identity. Both new build logs report successful 202-job completion.

This establishes the twelve stated finite mathematical propositions and the scoped G68 correspondence only. No two-law G69 theorem, derivation of the shared-law premise, general real-valued result, operational capability, policy change, redistribution license or release authorization is established. The prior isolated-run paragraph is historical candidate evidence; final acceptance here relies on actual hosted runs and directly inspected archives. Independent native reproduction, external mathematical review and broader analytical obligations remain open.
