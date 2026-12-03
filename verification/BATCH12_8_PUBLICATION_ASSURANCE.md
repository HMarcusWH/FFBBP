# Batch 12.8 — publication and release-assurance prerequisites

Date: 2026-12-03. Pinned reviewed parent `3eca045bd207d3768100275b636978187b8f7f5a`. Scope: documentary assurance of the existing public standalone abstract mathematics, not approval of a new edition, operational functionality, private archive publication or redistribution.

## Immutable edition and current evidence

The complete recursive Git tree for the frozen [abstract-math-0.1.0-rc.1 source](https://github.com/HMarcusWH/FFBBP/tree/8bda6958f7176665b29a6768cadeaecba750d493) was retrieved. Its 19 regular-file entries, totaling 65,580 bytes, match all 19 path, size and Git-blob rows in the [original edition record](../editions/ABSTRACT_MATH_0.1.0_RC1.md). The edition document retains Git blob `89375638560b1caa4ad1345d567fcc38a8202d36`. The identifier remains attached to the original snapshot; it must not be reinterpreted as the current main branch.

The complete recursive tree of the reviewed parent has 145 regular files totaling 2,401,787 bytes. Neither tree listing was truncated. Comparison with the complete 133-file tree of the accepted [main replay commit](https://github.com/HMarcusWH/FFBBP/commit/516dfb9ae5270684b1932dccde3be46e3bf849bf) found 20 changed paths: README.md, RESEARCH_STATUS.md and verification records or retained reports only. There are no removed files and no changed executable/build input paths. This is Git object identity verification, not new proof execution or an exhaustive contents/rights audit.

The retained local 12.4 evidence bundle was actually read and rehashed during this review. Its outer SHA-256 remains 215fa065eb497e09e69ce7141e65138b4cea7a210020ea3b71f134b2a33c2d2e (91,007 bytes). Outer and five nested ZIP CRC checks pass; all five enclosed archive lengths and SHA-256 digests match the 12.4 record. The original enclosed receipt SHA-256 remains 05a32b9e270e3902452c1a8e988740d8a356a1111e0f915b69965200b2cc8d1e. The 12.5 and 12.6 local JSON receipts were also rehashed and match the recorded digests 4d81c86a83ccec0b90384b5ccc95a06838aa85402fda7a9f4cc926ddf902771a and 6c22a6244777e2cd03c992f6cc171dea0ec1c64b5dac101e72281d0eeba886dd respectively. Receipt identity is not a new execution or independent attestation.

## Publication boundary and rights

The repository metadata reports public visibility and a null detected license. The complete reviewed tree contains no project-wide LICENSE, COPYING or equivalent license file by path inspection. The [publication scope](../governance/PUBLICATION_SCOPE.md) expressly states that a project-wide license remains to be selected by the owner and that public visibility implies no license grant. The [G03 publication review](../governance/PUBLICATION_REVIEW.md) expressly retains the private originals and does not clear them for verbatim import. No new license is chosen here, no rights clearance is inferred, and no private source material is transferred.

The pinned Lake manifest retains nine package entries. A dependency-specific license and redistribution review has not been performed in this stage. Pinned revisions and project-wide licensing are distinct questions. The GitHub releases endpoint returned an empty list. Tag inventory was not verified because the available endpoint rejected the request; absence of tags is not asserted. No tag or release is created.

## Outstanding owner/reviewer gates

| Gate | Disposition |
| --- | --- |
| Frozen RC1 identity | PASS — 19/19 inventory rows match |
| Source preservation since accepted replay | PASS — all 20 changed paths documentary/evidence only |
| Local retained evidence custody | PASS — current hashes and CRC checks match |
| Project-wide license choice and rights clearance | Outstanding owner decision |
| Dependency-specific redistribution review | Outstanding |
| Independent native reproduction | Blocked in current environment; no Lean/Lake/Elan found in PATH |
| Independent mathematical review | Outstanding; internal review is not an external attestation |
| Library-wide axiom/dependency assurance | Outstanding; 794 named endpoints are not an exhaustive library audit |
| New candidate edition, tag or release | Not authorized or created |

The accepted scoped mathematical baseline remains 794 named empty-axiom reports, 111 historical regression methods and 196 native build jobs. No new compilation, test execution, theorem acceptance or policy change is claimed. Larger structural/analytical obligations and the residual formal correspondence gaps remain open. The next actionable prerequisite is an independently provisioned reproduction environment and review, alongside an explicit owner licensing decision. Additional repetitions of existing documentary checks do not discharge these gates.

**Disposition: frozen-edition and publication-prerequisite review complete; release qualification remains outstanding.**

## Batch 12.9 pinned dependency license inventory — 2026-12-03

[Dependency license inventory](BATCH12_9_DEPENDENCY_LICENSE_INVENTORY.md): all nine root LICENSE files inspected at their exact pinned revisions (8 Apache-2.0, 1 MIT). Recursive path listings identified ImportGraph's separately licensed template and ProofWidgets' nested npm lockfile (387 non-root entries, one missing license metadata). Root identification is complete; distribution-specific nested asset review, toolchain/CI rights review and project-wide licensing remain outstanding. No license grant or release created; no mathematical source or policy change.
