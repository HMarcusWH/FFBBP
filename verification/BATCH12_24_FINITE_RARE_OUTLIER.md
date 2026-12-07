# Batch 12.24 — G95 finite rare-outlier candidate

Pinned parent: `340bfa72307f501b5760149f48e7877a46273d58`. Accepted predecessor: 871 named empty-axiom reports, 122 Python methods, 203 native build jobs. The [statement assessment](BATCH12_24_G95_STATEMENT_PLAN.md) controls this standalone textbook finite-probability candidate. No operational or private implementation changes.

## Named candidate inventory

- `FFBBP.FiniteRareOutlier.rareMass`
- `FFBBP.FiniteRareOutlier.rareFirstMoment`
- `FFBBP.FiniteRareOutlier.rareSecondMoment`
- `FFBBP.FiniteRareOutlier.rareMean`
- `FFBBP.FiniteRareOutlier.rareVarianceNumerator`
- `FFBBP.FiniteRareOutlier.rareVariance`
- `FFBBP.FiniteRareOutlier.mapAtomsAppend`
- `FFBBP.FiniteRareOutlier.scaleWordRow`
- `FFBBP.FiniteRareOutlier.scaleWordProduct`
- `FFBBP.FiniteRareOutlier.rareWordAtoms`
- `FFBBP.FiniteRareOutlier.rareWordMass`
- `FFBBP.FiniteRareOutlier.scaleReflectZero`
- `FFBBP.FiniteRareOutlier.scaleZeroWord`
- `FFBBP.FiniteRareOutlier.scaleWordReflectZero`
- `FFBBP.FiniteRareOutlier.scaleWordZeroDecision`
- `FFBBP.FiniteRareOutlier.rareZeroWordCount`
- `FFBBP.FiniteRareOutlier.rareZeroWordProbability`
- `FFBBP.FiniteRareOutlier.rareWordVariation`
- `FFBBP.FiniteRareOutlier.binaryOneCountVariation`
- `FFBBP.FiniteRareOutlier.rareWordVariationBound`
- `FFBBP.FiniteRareOutlier.pointEventZero`
- `FFBBP.FiniteRareOutlier.rareExcludedEventBound`
- `FFBBP.FiniteRareOutlier.boundedZeroExclusion`
- `FFBBP.FiniteRareOutlier.rareCoverageBound`
- `FFBBP.FiniteRareOutlier.ratioStrictOfLeStrict`
- `FFBBP.FiniteRareOutlier.positiveTargetStrict`
- `FFBBP.FiniteRareOutlier.rareOutlierObstruction`

The actual positive law is the coordinate-scaled Bernoulli one-count family, with exact finite mean and variance. The candidate constructs the actual iid word law and establishes atom-list correspondence to the scaled binary word law, preserves and reflects the zero word for positive coordinate multiplier, and derives exact zero-word mass and point-law variation. The finite upper bound reuses accepted Bernoulli word variation. The final statement quantifies over arbitrary Boolean membership rules, a bound on accepted coordinates at the zero word, and arbitrary positive rational coverage targets. The law witness has integer mean B+1 and a finite integer variance, and its actual iid-word event probability is strictly below the target by cross-multiplication. The zero horizon is included. This is a restricted finite counterpart of the textbook counterexample, not the general real-valued contamination or randomized/sequential statement. The construction permits q=0 in intermediate lemmas; the final witness always chooses q>0.

## Regression and static checks

A fresh isolated execution of the appended Python method passed in 0.047 seconds. The method uses fractions.Fraction and independent finite word enumeration: 48 moment cases, 336 word cases, 6,672 event cases, and 1,638 positive-target cases, 8,694 in total. The method has 1,739 bytes, SHA-256 `c51c7383637e97ec9069ed2d15e911b94ddfe98d9fc0e3a4619a5d797c842c4a` and FNV-1a 64-bit `6cee9188c1983e45`; the submitted method matches its byte length and FNV checksum. This is not a full-suite or native run.

The root and workflow named lists agree in order at 898 names; the original 871-name prefix is intact. Removal of the additions and restoration of the count label recovers the predecessor root, workflow and Python texts exactly. The Python inventory contains 123 methods. Prior proof bodies, manifest, frozen RC1 and historical evidence are unchanged. Strict empty-axiom checks remain controlling.

**Native candidate status: pending.** Lean and Lake are absent locally. Hosted PR verification, all named exact axiom reports, full-suite regression, source identity and archive inspection, merge and main replay are required before acceptance. The broader G95 source obligations, independent mathematical review/reproduction, licensing and release authorization remain separate.

## Final acceptance — 2026-12-07

**Accepted, merged and main replay reconciled within the standalone finite natural-coordinate scope only.** [PR #37](https://github.com/HMarcusWH/FFBBP/pull/37) passed [PR run 47729447624](https://github.com/HMarcusWH/FFBBP/actions/runs/47729447624) and merged at `c16d1c2c36bd3a6f8bc7e5e6aae7100acf47863b`. [Main run 47817010987](https://github.com/HMarcusWH/FFBBP/actions/runs/47817010987) passed both jobs: 898 unique exact named empty-axiom reports, 123 regression methods and 204 native build jobs. Main Python job 146621642459 ran 123 tests in 1.453 s (OK); Lean job 146621642875 completed 204 jobs. The ordered root/workflow inventories and main log report agree; no missing or unexpected names. Candidate `4841ef94f98b70b214200bdfac07bfc8ae3f1900`, tested PR merge preview `fdf9371d5ce80deb23a2c69b3012f7bb7c8704bb` and actual main merge were compared directly: both candidate-to-preview and candidate-to-main diffs are empty. No proof repairs were required.

The three original archives were freshly downloaded, locally rehashed, CRC checked and compared; each contains the exact expected three members.

| Archive | Bytes | SHA-256 |
| --- | ---: | --- |
| Batch 12.22 main 16016194404 | 18547 | f7665064cd632947b60763af393f04c9d265f26763efce60ff5f36c5b54e2e39 |
| Batch 12.24 PR 16022790150 | 19148 | 73fdb197260914fafed1aeea263f9424ab0f9d9393bf70fb057e139be607b9a5 |
| Batch 12.24 main 16057882169 | 19155 | 6181d79e9c44c7c322bc842d13511d53846774a52a78dc3b927310ac83f3cf82 |

All manifests are identical (3,123 bytes; SHA-256 `4cf42be720e442c8476af0d94dccd7c9228e4abb569b64cd51d5edbd2dc2c79a`; Git blob `d0d5afd6f802f8159255011089485e0806a64fc1`). The PR and main reports are identical (68,920 bytes; SHA-256 `e722b51bda0ced51608eaec019171f404b75b6a4421e0bcbbdcf753fcac43cb4`; Git blob `1ef4d9a1a612cc2217646d101eac56b239671ee9`). The previous 66,926-byte, 871-line report is the exact byte prefix. The [permanent report](evidence/BATCH12_24_AXIOM_REPORT.txt) matches archived bytes by Git blob identity.

The 59 nonblocking build lint warning entries include five new entries in FiniteRareOutlier.lean: proposition-valued definition rareDenPositive at line 18 and two redundant-tactic lint messages each at lines 228 and 247. The tested proof source is preserved; these warnings are retained rather than suppressed. The count 898 denotes the exact named audit inventory, not all generated or supporting declarations. In particular rareDenPositive is a supporting definition, not an additional separately named report.

The twenty-seven named propositions are accepted in their declared finite scopes; the earlier candidate-only disposition is superseded. No broader statistical, real-valued, randomized, sequential or asymptotic result, operational capability, policy change, redistribution license or release authorization is established. The prior isolated-run paragraph is historical candidate evidence; final acceptance relies on the native runs and directly inspected archives. Independent native reproduction and mathematical review remain outstanding.
