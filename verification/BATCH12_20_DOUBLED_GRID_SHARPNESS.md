# Batch 12.20 — common doubled-grid squared-distance sharpness (M01.03/M10.01)

Pinned parent: `255178ddc151ff68699275570c917126856f59ff`. Entry: reconciled Batch 12.19 (840 named empty-axiom reports, 119 regression methods, 200 native build jobs). This standalone textbook candidate uses the existing natural-coordinate squared-distance bound and midpoint equality on the same doubled grid, with original endpoints a,b in Nat and a single positive finite law of doubled coordinates. It does not derive shared-law equality, introduce an observation model, or extend to real-valued or measure-theoretic expectations.

## Candidate statements

- `FFBBP.DoubledGridSquaredDistance.doubledGapSquare`
- `FFBBP.DoubledGridSquaredDistance.doubledThreshold`
- `FFBBP.DoubledGridSquaredDistance.quarterLowerTransport`
- `FFBBP.DoubledGridSquaredDistance.doubledGridLowerBound`
- `FFBBP.DoubledGridSquaredDistance.doubledGridSharpness`

The first two declarations reuse the existing gap scaling and natural multiplication identities to convert the unscaled doubled-coordinate lower threshold to the integer squared gap. The third transports the inequality under division by four. The fourth applies the existing M01.03 normalized finite bound on the doubled endpoints and rescales it. The fifth pairs that lower bound with the already verified M10.01 constant-midpoint equality at both endpoints. All three comparisons use exactly the same scaled expectation and target ratio. The midpoint pushforward is defined for all nonnegative integer endpoints, including odd gaps; no arbitrary real or general statistical procedure is claimed.

## Acceptance

- Strict native build, all 845 exact named empty-axiom reports in matching root/workflow order, all 120 Python methods.
- Preserve the exact prior 840-report prefix, prior source statements and proof bodies, pinned dependencies, frozen RC1, and all historical evidence.
- Verify artifact bytes, tested source identity, merge and main replay before promoting acceptance.

A fresh isolated execution of the new Python method under Python 3.13.5 passed (one method; 81 ordered endpoint pairs times 63 positive-mass weight configurations, 5,103 paired lower-bound/midpoint cases, plus 81 coordinate-scaling checks). The tested method is 1,067 ASCII bytes, SHA-256 `307975cebb36b354611f59c77e55c0faffee1550712493695ffa902592c7111e`, FNV-1a 64-bit `f06f3323101d7610`; the appended source matches the length and FNV checksum. This is not a full-suite or Lean execution. Static preservation checks recover the predecessor root, workflow and regression bytes exactly when the additions are removed.

**Initial candidate status (superseded by the final acceptance below): native verification pending.** Local Lean/Lake unavailable. General analytical statements, independent mathematical review/reproduction, library-wide assurance, licensing and release authorization remain outstanding. Historical review sets and the strict acceptance policy are unchanged.

## Final acceptance — 2026-12-06

**Accepted, merged and main replay reconciled within the common finite doubled-grid shared-law scope only.** [PR #34](https://github.com/HMarcusWH/FFBBP/pull/34) passed [PR run 47672665281](https://github.com/HMarcusWH/FFBBP/actions/runs/47672665281) and merged at `b69bf6573c03def5387f3c0723d9ff390a2504ab`. [Main run 47674999965](https://github.com/HMarcusWH/FFBBP/actions/runs/47674999965) passed both jobs: 845 unique exact named empty-axiom reports, 120 regression methods and 201 native build jobs. Main Python job 146162626980 ran 120 tests in 0.998 s (OK), including the new method; Lean job 146162627225 completed 201 build jobs. Ordered root/workflow audit inventories agree at 845 names. The main and PR build logs retain 54 nonblocking warning entries each.

Candidate `35aba6d21801f7c0d9e3e1b8034fb09b387f7df6`, tested PR merge preview `dea47379d3655ec30b0906faf860e776dd8a61cd` and actual main merge all have tree `09ce275b225832bd9be787a92e2780797ba3b8e5`.

The following original archives were freshly downloaded, locally rehashed, CRC checked and compared; each contains exactly the three expected evidence members.

| Archive | Bytes | SHA-256 |
| --- | ---: | --- |
| Batch 12.19 main 15996632755 | 17864 | df2489157473cf8323b40ea8ace3df79466616bb77d313475e2d8e8a94dfad89 |
| Batch 12.20 PR 15997094389 | 17969 | d5dff425327a2b703f3f3168d22f17987b1d52db0942f676fe76b3295c1d69c6 |
| Batch 12.20 main 15998214998 | 17963 | 539feec3d097ec4420a5d92eb9a28135e2013978c1885bc79d37c0322301f167 |

All manifests are identical (3,123 bytes; SHA-256 `4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a`; Git blob `d0d5afd6f802f8159255011089485e0806a64fc1`). PR and main reports are identical (64,836 bytes; SHA-256 `56b5bca4583cbd9403fc133a433e6eee12305aca68a0858391c2cf36f190044f`; Git blob `f820c60fb0ebc256df0f4417024b895b55d44d0b`). The previous 64,412-byte, 840-line report is the exact byte prefix. The [permanent report](evidence/BATCH12_20_AXIOM_REPORT.txt) matches the archived bytes by Git blob identity. Both new build logs report successful 201-job completion.

This establishes the five stated finite rational propositions and the scoped common-grid correspondence only. No derivation of the shared-law premise, general real-valued theorem, new operational capability, policy change, redistribution license or release authorization is established. Independent native reproduction, external mathematical review and broader analytical obligations remain open.
