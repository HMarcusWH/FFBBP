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

**Status: proof candidate only; native verification pending.** Local Lean/Lake unavailable. General analytical statements, independent mathematical review/reproduction, library-wide assurance, licensing and release authorization remain outstanding. Historical review sets and the strict acceptance policy are unchanged.
