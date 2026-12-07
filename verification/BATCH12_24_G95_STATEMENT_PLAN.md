# Batch 12.24 — G95 finite rare-outlier statement assessment

Date: 2026-12-07. Pinned parent: `1843c68e24bebe83674ba73ce4614cb5c1109631`. Accepted baseline: 871 named empty-axiom reports, 122 Python regression methods and 203 native build jobs. Predecessor: [Batch 12.23 consolidated finite correspondence review](BATCH12_23_G68_G69_CONSOLIDATED_REVIEW.md). This is a standalone textbook mathematical assessment, not an applied inference method, system change or independent qualification.

## Original statement and scope

The November 24 G95 reference concerns a standard Bahadur–Savage-type obstruction to uniform finite-sample confidence guarantees for a mean over laws of finite but unrestricted variance. Its first argument uses a point law at zero and a two-point law with fixed nonzero mean and arbitrarily small nonzero mass away from zero. It separately discusses contamination of an arbitrary finite-variance law, confidence sequences, randomized procedures, extended-real interval endpoints, and an illustrative synthetic benchmark. The source makes no originality claim.

This batch proposes only a constructive finite natural-coordinate specialization of the first argument. The general contamination statement, real-valued means and signed coordinates, randomized procedures, confidence sequences, asymptotic statements and the original numerical benchmark are not admitted as proved by this assessment. The source and its private archive are retained separately; no original benchmark data, executable materials, private storage references or application claims are transferred here.

## Exact finite statement

Let q and mu be positive natural numbers and D = 1+q. Take a law Q with weighted rows [(0,q),(mu*D,1)]. Thus the nonzero mass is 1/D and the nonzero coordinate is mu*D. The mean is exactly mu and the variance is exactly mu^2*q. Both quantities are nonnegative rational representatives (the displayed values have denominator one). Positive total mass is automatic; no uniform upper bound on variance is imposed. Restricting to this one-count family is a deliberate choice sufficient for the finite impossibility statement, not an equivalence with every real-valued law in the original source.

Let Q_n be the actual independent n-word law of Q, and z_n the length-n all-zero word (including the empty word for n=0). Let P_n be the point law at z_n. The target identities are

    P_Qn({z_n}) = q^n/D^n
    TV(P_n,Q_n) = (D^n-q^n)/D^n
    TV(P_n,Q_n) <= n/D.

For any Boolean membership rule C : List Nat -> Nat -> Bool and natural bound B, assume all accepted coordinates at z_n are at most B: for every m, C(z_n,m)=true implies m<=B. Choose mu=B+1, fixed independently of q. The accepted event E(w)=C(w,mu) excludes z_n. Its probability under Q_n is at most (D^n-q^n)/D^n.

For any positive rational target c=a/b with a,b positive natural numbers, choose q=n*b+1 and D=n*b+2. Then n/D < 1/b <= c, with no limit or real division required. The finite target quantifiers are: for every n, membership rule C, bound B satisfying the zero-word premise, and positive target c, there exists a positive finite natural-coordinate law of finite variance, with actual mean mu=B+1, under whose independent n-word law the accepted event for that mean has probability strictly below c. Use an explicit cross-multiplied strict inequality (not negation of the reverse weak inequality, unless that equivalence is proved). This implies failure of a uniform positive coverage guarantee for the stated class and rules. It does not assert failure of pointwise inference at a fixed law. No particular confidence interval algorithm is needed.

## Inspected reusable evidence

All of the following relevant named results are present in the accepted [871-name report](evidence/BATCH12_22_AXIOM_REPORT.txt). Their statements or underlying definitions were inspected.

- FiniteLaw.expectationPushforward, firstMomentScaleCoordinates, secondMomentScaleCoordinates, varianceNumeratorPairwise, weightedMomentIdentity and the variance definition: actual weighted moment and finite variance semantics.
- SamplingMoments.bernoulliLaw and sampleWordLaw; bernoulliMass, bernoulliFirstMoment, bernoulliSecondMoment and bernoulliVarianceNumerator: actual Bernoulli weighted rows, independent recursive words and count moments.
- WordVariation.iidWordLaw, iidWordMassPower, iidWordLength, iidBernoulliAgreement, iidWordVariationBound, bernoulliWordVariationBound and ratioTimesCongr: independent words and the finite natural-multiple variation bound.
- BernoulliVariation.zeroWordCountPower, sampleWordMassPower, wordDenPositive, pointVariation, pointWordHorizon, bernoulliHorizon and bernoulliDistance: exact Bernoulli point/word mass and variation, including the zero horizon.
- FiniteLaw.pushforwardProbability, mapEventCount, probabilityComplement and VariationProperties.eventLower, variationPushforward, variationCongr: actual event transport and normalized probability bounds.

## Proof obligations for the next candidate

1. Construct Q using the accepted Law and actual positive mass. Establish mean and variance using the actual finite moments, not assigned summaries. A route is scaling the Bernoulli law with p=1 and q>0 by the positive coordinate multiplier mu*D. Check the variance numerator cancellation or equivalent pairwise identity.
2. Connect the actual independent Q_n to the pushforward of sampleWordLaw 1 q along the corresponding word map. Prove the word-law correspondence rather than just equating their masses. In particular establish the map preserves and reflects the zero word on the relevant support. The accepted Bernoulli horizon applies directly to the binary law, not automatically to an arbitrary mapped law.
3. Derive the exact all-zero atom probability and TV identity using actual Q_n, positive denominator D^n and pointVariation. The Bernoulli upper bound and pushforward contraction can supply n/D once the law correspondence is established. Alternatively prove the integer power bound directly; retain the exact TV identity regardless of route.
4. Transport the arbitrary Boolean acceptance event to its actual probability. Its exclusion of the zero word gives zero probability under P_n; use the existing event inequality and exact TV. Establish mu=B+1 violates the zero-word membership condition. Derive the strict positive-target inequality using q=n*b+1. Keep all rule, bound, positivity and sample-size quantifiers explicit.
5. Freeze the named inventory only after candidate statement review. Use the existing strict empty-axiom gate, preserve the 871-report prefix, accepted proof bodies, dependency lock, historical failures and frozen RC1, and reconcile native PR and main replay evidence before acceptance.

## Fresh bounded arithmetic assessment

An isolated Python calculation using fractions.Fraction and explicit finite word enumeration passed all checks:

| Check family | Cases |
| --- | ---: |
| Exact mean and variance for D=2,...,9 and mu=1,...,6 | 48 |
| Normalization, zero-word mass, exact TV and n/D bound for the same laws and n=0,...,6 | 336 |
| Every subset of the nonzero words for the same laws and n=0,...,3 | 6,672 |
| Explicit positive-target witness for n=0,...,20 and 1<=a<=b<=12 | 1,638 |
| Total distinct check-family cases | 8,694 |

For each explicit word, the independent weight was computed directly from the number of nonzero symbols. For each small event test, the probability was summed directly over the selected words excluding the zero word. The target checks use D=n*b+2 and exact rational arithmetic. Zero failures. This is new bounded arithmetic evidence, not the original G95 simulation, a committed regression method, a native Lean run or proof of the universal statement.

## Disposition

Documentary statement and prerequisite review complete. The restricted finite proof target is mathematically specified; the exact word-law correspondence and universal strict coverage obstruction are not yet accepted as named kernel-checked results. No executable files, accepted declaration counts, proof policy, independent review status or publication authorization have changed. Proceed next with a standalone finite candidate subject to these exact boundaries.
