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
