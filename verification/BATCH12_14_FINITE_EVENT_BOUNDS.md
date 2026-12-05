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

**Initial candidate status (superseded by the final acceptance below): native verification pending.** Local Lean/Lake/Elan unavailable. General analytical statements, independent mathematical review/reproduction, library-wide assurance, licensing and release authorization remain outstanding. Historical review sets and the strict acceptance policy are unchanged.

## Final acceptance — 2026-12-05

**Accepted, merged and main replay reconciled, within finite rational law scope only.** [PR #28](https://github.com/HMarcusWH/FFBBP/pull/28) passed [PR run 47467289542](https://github.com/HMarcusWH/FFBBP/actions/runs/47467289542) and merged at `8c1a5120b0482df73ce78fe11efc06ebb4b46d6c`. [Main run 47473707967](https://github.com/HMarcusWH/FFBBP/actions/runs/47473707967) passed both jobs: 811 exact unique named empty-axiom reports, 114 regression methods and 197 native build jobs. The main Python job 145528075063 ran 114 tests in 1.344 s (OK); Lean job 145528075286 completed 197 build jobs. Existing compiler warnings remain nonblocking. Root and workflow ordered inventories match at 811 names.

The candidate `8c5c9b1bbc85d9ea502dd4914d4338747fa2f16f`, tested merge preview `87e3e0a2c8c0e5746cb6b7a01998a3d93a387664`, and actual merge commit have identical tree SHA `27c25035b33976ff7314d51951df8d0bdc5025a2`. The following three original archives were downloaded, SHA-256 rehashed, CRC checked, and compared in the working container.

| Archive | Bytes | SHA-256 |
| --- | ---: | --- |
| Batch 12.13 main 15905094985 | 17029 | 578d16195e3b468c8bf91acd6e35c11ca6a792d4505d4f44bb89d02dda4d6faa |
| Batch 12.14 PR 15910466225 | 17183 | dd400ff56b217b3a90e588834a3696ec4d0f4ecc9ba068d5d3e55bbaaed7b76e |
| Batch 12.14 main 15912553830 | 17180 | 8f38f7d6ad5a911996e72f7b3f08dd4704b7d16a051370ac513e14824ea1a14a |

All manifests are byte-identical, SHA-256 `4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a`, Git blob `d0d5afd6f802f8159255011089485e0806a64fc1`. PR and main smoke reports are identical (61,955 bytes; SHA-256 `5f3e722a81bc9eb768b218d9e3b6e6c59ca9cb92d55573fd638a458fcf098866`; Git blob `cbfaa7a240a36a834c66b00f91d08f516e706257`). The prior 61,489-byte, 805-line report is the exact byte prefix. The [permanent report](evidence/BATCH12_14_AXIOM_REPORT.txt) matches the archived bytes by Git blob identity. Both new build logs report successful 197-job completion.

The six added propositions prove the normalized finite rational two-event bounds via actual cell accounting, not an arbitrary probability-measure result. No prior proof body, dependency, foundational policy, historical review disposition, frozen RC1, licensing or release authorization is changed. Independent native reproduction, external mathematical review and broader analytical obligations remain open.
