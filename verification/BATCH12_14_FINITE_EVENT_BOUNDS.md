# Batch 12.14 — finite two-event textbook probability bounds (M08.02)

Pinned parent: `22a4a29c436c6999653b82600233cd3f5bd9e104`. Entry: reconciled Batch 12.13 (805 exact named empty-axiom reports, 113 tests). The [remaining statement register](BATCH11D_RESIDUAL_GAPS.md) identifies M08.02 as an accepted four-cell count theorem with actual normalized-law correspondence still missing. This candidate concerns elementary two-event probability only, using the existing finite rational Law and RatioLE representation; no applied inference, estimation, optimization, or deployment is introduced.

## Candidate statements

- `FFBBP.FiniteEventBounds.selectedCellAccounting`
- `FFBBP.FiniteEventBounds.addThreeRows`
- `FFBBP.FiniteEventBounds.eventCellAccounting`
- `FFBBP.FiniteEventBounds.eventCellTotal`
- `FFBBP.FiniteEventBounds.eventIntersectionCountBounds`
- `FFBBP.FiniteEventBounds.probabilityIntersectionBounds`

The first four declarations establish actual cell and total mass identities by constructive Boolean case analysis and list induction. The fifth transports the original M08.02 count theorem with its positive-total premise supplied by the actual Law. The sixth expresses the two upper bounds and the nonnegative lower bound on the same positive denominator in RatioLE. No real-valued probability measure theorem or general measure-theoretic result is asserted. The original theorem is unchanged.

## Acceptance

- Strict native build, all 811 exact named empty-axiom reports in matching root/workflow order, all 114 Python regression methods.
- Preserve the exact prior 805-report prefix, prior source statements and proof bodies, pinned dependencies, frozen RC1, and all historical evidence.
- Verify artifact bytes, tested source identity, merge and main replay before promoting acceptance.

A fresh isolated execution of the new Python method under Python 3.13.5 passed (one method, 255 nonzero four-cell weight combinations with repeated and zero-weight rows, including boundary checks). The exact method is 1478 ASCII bytes, SHA-256 `3785a51b9700b5208e5d1d72b59adea28825123295888cd447c9742218f8c4bf`, FNV-1a 64-bit `351174fc364e2c71`; the appended source matches the length and FNV checksum. This is not a full-suite or Lean execution. Static checks confirm that removing the added module import, ordered audit commands, workflow inventory/count changes and appended method recovers the predecessor source bytes exactly.

**Status: proof candidate only; native verification pending.** Local Lean/Lake/Elan unavailable. General analytical statements, independent mathematical review/reproduction, library-wide assurance, licensing and release authorization remain outstanding. Historical review sets and the strict acceptance policy are unchanged.
