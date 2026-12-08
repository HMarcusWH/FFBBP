# Batch 12.27 R3 — executable exhaustive-constructor repair

Date: 2026-12-08. Pinned failed R2 candidate `06ee3ded24acd4ad39eb59eb1682c7ce5af633b9`; tested preview `0618a8920ed7b9ae4ef5057d9203782405bf408e`; protected main `f6bd525dfb7c477fdbd7cd40738c2e1e48c86792`. [R2 run 48056867498](https://github.com/HMarcusWH/FFBBP/actions/runs/48056867498), Lean job 147444528209 and Python job 147444528753.

R2 failed native code generation for Atom.rec in eventA and eventB (lines 19 and 22). Fifteen subsequent definitions reported inherited noncomputability; all seventeen module errors and the terminal build failure are retained. The Python suite passed 126/126 in 2.127 s. The existing integer diagnostic ran; the new 32-entry fixed-event diagnostic and 1,075-name strict audit were skipped. The 65 inherited lint warning entries remain. No conclusion about R2 axiom closure is warranted.

## Preserved R2 evidence

[Artifact 16165928732](https://github.com/HMarcusWH/FFBBP/actions/runs/48056867498/artifacts/16165928732) was downloaded, locally rehashed and checked with ZIP CRC verification. Archive size 3,873 bytes; SHA-256 `29a2742e6355dd133f962d5e600d64a4e216ce72463a4c72c15c453ded1c2ed9`, matching the provider digest.

| Member | Bytes | SHA-256 | Git blob |
| --- | ---: | --- | --- |
| lake-manifest.json | 3123 | 4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a | d0d5afd6f802f8159255011089485e0806a64fc1 |
| lean-build.log | 21289 | 625c591ae34c7013574c46f87f2a46284836e5d355e3167173525f60c5c66278 | 9ee8d46262285ca9f8a5cb10578ce4f0a9f04b6d |
| int-primitive-audit.log | 3242 | bb022bb198fffb626bb4914c0c38eed062a51e377bb1d80e3754a2266bb3d0ba | c7b23a11d46b37389d503144da50a1644d18bba3 |

The exact 314-line build log was reconstructed from the hosted job and its Git blob identity matched the independently inspected ZIP member. It is permanently retained in [the R2 failed build record](evidence/BATCH12_27_R2_FAILED_BUILD.log). The manifest and integer diagnostic match the previous archived members. No strict or fixed-event diagnostic report was generated in R2. The original and R1 failure records remain unchanged.

## R3 repair

Replace only the executable definitions eventA, eventB, ownEvent, frozenNumerator and levelNumerator with exhaustive constructor matches. All constructor branches and numerical values remain the same. In particular, Atom.a / Atom.b / Atom.neither are all explicit, with no wildcard case. Preserve the proof-level Atom.rec and constructive Boolean equality transport, the R1 initial-level normalization repair, and every other proof body.

The three replacements reverse exactly to the R2 source. All 35 theorem statements and proof bodies remain unchanged. The root and workflow retain the same 1,075 ordered audit names, and the 126-test source, pinned dependencies, existing 32-entry diagnostic, compiler limits, and strict acceptance policy are unchanged. No noncomputable workaround, new assumptions, generalized selection method, or operational capability is introduced.

This is a candidate correction to the observed compiler limitation, not an accepted mathematical result. The hypothesis that R1 wildcard matchers introduced propext must still be checked in the native diagnostic. The full strict audit and regression suite must pass before merge, main replay and evidence reconciliation. No local Lean executable is available. Main, frozen RC1, and publication boundaries remain unchanged.
