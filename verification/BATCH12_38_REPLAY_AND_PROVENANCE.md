# Batch 12.38 · replay and statement provenance

On 8 December 2026 the cache-disabled hosted replay of the accepted mathematics passed on candidate `d1b02bed2e58b42cafb8d2868d3f75e6c5eaed53`. Its source tree was `f91700580b5ce811c283bec0d60879e51d4f4eb5`. The accepted mathematics is commit `47d7075eb5704debb8f5a458abae20e431763ee4`. The documentation baseline for this register is `8cb73aa9517a5c128c3742679d5201306a115650`. [Hosted run and step logs](https://github.com/HMarcusWH/FFBBP/actions/runs/48121925802)

| Observation | Result |
| --- | --- |
| Hosted build | 208 jobs, Lean 4.35.0, nine dependency revisions matched |
| Named public theorem statements | 1,075 unique exact empty-axiom reports |
| Complete observed project environment | 49 modules, 1,627 explicit declarations, 2,365 visible constants |
| Dependencies on axioms | 2,350 empty, 13 generated records depending on propext, two generated records depending on Quot.sound |
| Original regression suite | 126 individual methods passed on the hosted runner and when rerun locally |
| Archived evidence | 59,064 bytes, SHA-256 `44d30dc6e3ec6ed09f030144c4a45855ef6396b83696a63eb46e4be65d2015f8` |

All 13 members passed ZIP CRC checks. For the 12 files listed in the receipt, the observed sizes, SHA-256 values and Git blob IDs matched. The named report, environment output, environment summary, two primitive diagnostics and nine-revision list matched their committed references byte for byte. The original artifact is available from the run and its identity remains verifiable after its retention period. [Replay receipt](evidence/BATCH12_37_COLD_RECEIPT.json) · [Preflight](evidence/BATCH12_37_COLD_PREFLIGHT.json) · [Evidence totals](register/replay_scorecard.json)

A second project-controlled environment rebuilt the accepted Lean sources from the locked dependency source revisions, using the official Lean 4.35.0 release at compiler commit `eb6cafb7290e8bd5f2937522d8d804f58f02bafc`. Local Git object storage supplied previously fetched source objects. All 208 jobs completed with Lake artifact downloads disabled. The 1,075-line strict report, 2,415-line native inventory and both primitive diagnostics matched the accepted files byte for byte. An independently administered machine and an external statement review remain outstanding.

## Which historical statements were recovered

The consolidated G64–G80 research record summarizes earlier discussions. G70 concerns prior odds at equal positive likelihoods and expected information gain. G71 characterizes identification on the attained observation-law image. G75 treats a deterministic duplicate's conditional likelihood and information contribution. A later crosswalk also asks about identified-set equality under reversible duplication. The M15 source explicitly requires both the diameter-tail probability and expected diameter under one full-data law, with common randomization permitted. These source locators are retained separately from the public repository. The G64–G80 record supplies secondary evidence for its discussions. G81 was proposed and unperformed in that record. G82 has no located primary record in this review.

## Distribution and external review

Two previously unresolved package-byte checks now pass. The exact ProofWidgets lockfile tarballs for webgl-constants 1.1.1 and @vscode/codicons 0.0.40 match their SHA-512 integrity strings. The inspection recorded package identity and the hashes of the license files actually present. The owner’s project license choice and redistribution decisions for a specified release remain open. [Tarball observations](evidence/BATCH12_38_NESTED_PACKAGE_IDENTITIES.json) · [Existing distribution assessment](BATCH12_10_DISTRIBUTION_BOUNDARIES.md)

The independent reviewer can use the accepted source and replay kit, then record the machine, compiler, dependency revisions, actual results and statement-level dispositions for the four questions above. An independent reviewer must supply their own observations and sign-off. [Replay instructions and kit hashes](BATCH12_34_INDEPENDENT_NATIVE_REPLAY_HANDOFF.md) · [Reviewer fields](BATCH12_31_PROVENANCE_ASSURANCE_HANDOFF.md)
