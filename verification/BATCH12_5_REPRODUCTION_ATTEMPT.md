# Batch 12.5 — independent reproduction attempt and blocker record

Date: 2026-12-03. Documentary parent `533282f8e624d0606c92629a089990b2ccd13d50`. Scope: existing standalone abstract mathematical proof evidence only. No new proof or operational functionality.

## Observed local results

The retained bundle FFBBP_Batch12_4_verified_evidence_2026-12-03.zip was read directly from the working container. Python 3.13.5 was available. The outer archive and all five nested provider archives passed CRC checks. All five nested archive lengths and SHA-256 digests matched the 12.4 record; all fifteen member records matched their recorded byte lengths, SHA-256 and computed Git blob identities. All five manifest members agree; all three successful smoke reports agree; the previous 777-line report is their exact byte prefix. The failed initial report differs from the accepted report only at line 781. The successful report is 794 unique exact empty-axiom lines and its computed Git blob matches the committed evidence.

| Item | SHA-256 |
| --- | --- |
| Retained outer ZIP | 215fa065eb497e09e69ce7141e65138b4cea7a210020ea3b71f134b2a33c2d2e |
| Original enclosed verification receipt | 05a32b9e270e3902452c1a8e988740d8a356a1111e0f915b69965200b2cc8d1e |
| Fresh local recheck receipt (4432 bytes) | 4d81c86a83ccec0b90384b5ccc95a06838aa85402fda7a9f4cc926ddf902771a |

The fresh receipt is a separate conversation attachment, not repository-hosted evidence. The current root audit list was independently compared with the committed report via the GitHub connector, and the 111 regression methods were counted in the existing source. No tests were rerun locally.

## Independent native reproduction — blocked

The local PATH does not contain lean, lake or elan. A read-only git ls-remote request to the repository failed with “Could not resolve host: github.com”. A HEAD request to the pinned Lean 4.35.0 Linux release distribution endpoint failed with the same DNS error. Consequently, the existing Lean sources were not compiled locally, dependencies were not fetched, and independent native reproduction is not established.

The accepted native baseline remains [main replay 46958713560](https://github.com/HMarcusWH/FFBBP/actions/runs/46958713560) on merge `516dfb9ae5270684b1932dccde3be46e3bf849bf`: 794 empty-axiom reports, 111 passed regression methods, 196 native build jobs. That historical hosted evidence is not a new independent reproduction.

## Remaining gate

An independently controlled environment with the pinned compiler and dependency access is needed for a fresh source-bound replay of the existing abstract mathematics baseline. Use the existing audited mathematical scope and unchanged acceptance policy; retain exact compiler reports, regression results and provenance. Independent third-party mathematical review is a distinct requirement. Do not mark the native reproduction gate passed on the strength of the archive checks, or count this record as structural or analytical closure.

**Disposition: retained-evidence recheck PASS; independent native reproduction BLOCKED.** The current strict acceptance policy, explicit theorem assumptions, residual scope limitations, and frozen RC1 are unchanged.
