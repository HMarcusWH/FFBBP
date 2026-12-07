# Batch 12.25 R2 — remove remaining successor-zero dependency

Pinned R1 candidate: `192685eaf34819c4fc9e8a512f08c98c195de95e`; tested preview `5ff304166830163a73ed6a0a8f03518efc494bf5`. [R1 run 47856320301](https://github.com/HMarcusWH/FFBBP/actions/runs/47856320301), Lean job 146758137582, Python job 146758137909. Native build 206/206; Python 124/124 (2.260 s); 928/1,015 exact empty-axiom reports, 87 reports containing only propext. All 898 previously accepted declarations pass, 6/51 new interval declarations pass (one additional pass relative to initial), 24/66 new arithmetic helpers pass. The original 65 nonblocking lint warnings remain. The diagnostic has 68 entries: 19 empty, 49 with propext, including the prime-suffixed Int.sub_eq_iff_eq_add' name. The diagnostic is not an acceptance gate.

## Retained R1 failure evidence

[Archive 16076467052](https://github.com/HMarcusWH/FFBBP/actions/runs/47856320301/artifacts/16076467052): locally measured 21,811 bytes; SHA-256 `4412858d1a382bd75b0738bea91d2623c8abf3f63349209f5ed5839dc6e19b27`. Local CRC and hash checks also passed on initial artifact 16069587766 and accepted predecessor artifact 16057882169. Their manifests are byte-identical (3,123 bytes; SHA-256 `4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a`). The 898-line accepted report is an exact byte prefix of both failed reports. The exact ordered R1 logs were reconstructed from the hosted job log, then checked by Git blob identity against the locally inspected ZIP members.

| Member | Bytes | SHA-256 | Permanent record |
| --- | ---: | --- | --- |
| lean-smoke.log | 77283 | 79096be0baf7b1ffd0a17e571f65d74e610ea995ed4fcbf8ad4c00d5a017b051 | [Exact failed report](evidence/BATCH12_25_R1_FAILED_AXIOM_REPORT.txt), blob 9597bd5a6a5088742a5a868400a89bc2ea07ccf2 |
| int-primitive-audit.log | 3242 | bb022bb198fffb626bb4914c0c38eed062a51e377bb1d80e3754a2266bb3d0ba | [Exact primitive report](evidence/BATCH12_25_R1_INT_PRIMITIVE_AUDIT.txt), blob c7b23a11d46b37389d503144da50a1644d18bba3 |
| lean-build.log | 119099 | 5df89fbdf4d241b3fa8c443ee578636e36148cd7a8d37d35c7bd61f176ecd97f | retained in original CI artifact |

## Proof-only repair

The actual primitive report confirms Nat.succ_ne_zero depends on propext. The first failing helper eqOfCross uses it twice in mixed-sign cases. The strict comparison lemma lt_iff_le_and_ne uses it once. These are three direct sites in the new constructive helper module. R2 replaces each use with equality transport through the explicit constructor discriminator (zero maps to False; successor maps to True). A successor-equals-zero equality transports True.intro to False. The reverse mixed-sign case uses the equality's symmetry.

All three changes reverse exactly to the R1 source; no statement, definition, audit name, interval source, regression method, workflow or dependency file is changed. All 1,015 names remain required. This is a focused candidate repair, not a claim that the remaining transitive axiom dependencies have been eliminated. Native verification is required; any residual failure must be inspected. All original and R1 failed evidence is retained. The [R1 repair record](BATCH12_25_R1_REPAIR.md) remains historical.

No local Lean executable is available. The next hosted run must pass all 1,015 strict named reports and 124 regression methods before further acceptance checks. No change to main, publication policy, or foundational requirements.
