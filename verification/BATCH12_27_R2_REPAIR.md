# Batch 12.27 R2 — constructive finite-event definition repair

Date: 2026-12-08. Pinned R1 candidate `8242c16681582f8f76f98c0e09d38ffd4ac00dfd`; tested merge preview `ffaa0c23411e2de1d9b4539824796bc5647572d7`. Main `f6bd525dfb7c477fdbd7cd40738c2e1e48c86792`. [R1 run 47969262777](https://github.com/HMarcusWH/FFBBP/actions/runs/47969262777), Lean job 147150881762, Python job 147150882188.

Native build 208/208, Python 126/126 (1.291 s), strict named reports 1,042/1,075 empty; all 1,040 previous reports pass and match the accepted prefix exactly. Of the 35 new declarations only g98Mass and g99Mass pass; all 33 remaining reports contain only propext. The original maximum-recursion-depth error is resolved. The 65 inherited lint warning entries remain.

## Failed evidence

[Artifact 16127927324](https://github.com/HMarcusWH/FFBBP/actions/runs/47969262777/artifacts/16127927324) downloaded and locally inspected. 22,865 bytes, SHA-256 `96ac7afbddae8f12bc255b89a8c49d11ef9cfd0fb8c4484125d30cfb7f803156`; ZIP CRC verification passed.

| Member | Bytes | SHA-256 | Git blob |
| --- | ---: | --- | --- |
| lake-manifest.json | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a | d0d5afd6f802f8159255011089485e0806a64fc1 |
| lean-build.log | 125340 | a719a8928d591174229f822f8d597d099f01c240d21ed39012b7be9e4cbdb604 | 76be39795db16a7858f24d22d2369ece72514c2b |
| lean-smoke.log | 81899 | 8d818ea3745419271fe094eeaa99b093423d17ee5475d13f8304c6422097772c | d0b977414cd67bc422c87c8d0ee32fa04b9cf33f |
| int-primitive-audit.log | 3242 | bb022bb198fffb626bb4914c0c38eed062a51e377bb1d80e3754a2266bb3d0ba | c7b23a11d46b37389d503144da50a1644d18bba3 |

The exact 1,075-line report is reconstructed from the hosted strict-step output and retained as [R1 failed report](evidence/BATCH12_27_R1_FAILED_AXIOM_REPORT.txt); its Git blob must equal the archived member. The original R1 proof-only repair and initial compiler failure record remain unchanged.

## R2 source changes

The fact that the two mass-only statements pass but the elementary event disjointness and reflexive level statements fail suggests shared definition-level contamination. In particular, both R1 event predicates use wildcard equation-compiler patterns. This is a hypothesis pending native diagnostic, not yet an established upstream dependency result.

- Replace eventA/eventB by explicit Atom.rec truth tables, retaining their types, constructor order and all values.
- Use primitive Atom.rec in the two elementary disjointness proofs and replace Bool.noConfusion by explicit equality transport through the Bool.rec constructor discriminator.
- Define ownEvent and levelNumerator using Expert.rec and Snapshot.rec; define frozenNumerator with Bool.rec. Preserve all constructor values, finite laws, denominators, comparisons and fixed fixture semantics.
- Preserve the R1 g99InitialLevel proof and both passing mass proof bodies. All other theorem bodies are unchanged. No recursion-limit adjustment, new assumption or tactic bypass.
- Add a separate 32-report diagnostic of the reconstructed R1 wildcard predicates, recursors, current definitions and primitive dependencies. It runs after the library build. Retain its output separately; the strict audit loop and its ordered 1,075 names are unchanged.

The four source replacements reverse exactly to the R1 module. All 35 theorem names and statements are retained, and the 126-test source and root audit inventory are unchanged. No generalized statistical or operational capability is added. No local Lean executable is available; native CI must verify the candidate and diagnose any residual dependencies. A green native build and exact empty reports for all 1,075 names plus 126 regressions, evidence inspection, merge and main replay are required before acceptance. Main, frozen RC1, dependency lock, foundational policy and publication boundaries remain unchanged.
