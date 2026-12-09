# Batch 12.45C — real scalar and finite-coin residuals (review candidate)

Date: 2026-12-09. Analytical parent `4bdf8649314605277ae4537bba89d7a2bfe88cb1`; strict correspondence reference `18146e75d622a4a168682a155f38855cc33711b5`. Separate review track. The prior 96 analytical reports and accepted strict root are unchanged.

## Historical correspondence and paper argument

A09 (M02.4): for two scalar endpoints p and q and one scalar estimate r, the triangle inequality gives |p-q| <= |r-p| + |r-q| <= 2 max(|r-p|,|r-q|). Both midpoint errors equal |p-q|/2. When interpreting the endpoints as probabilities at a specified history, both must be defined there; the inequality does not justify choosing conditional versions at null histories. The midpoint identity is elementary sharpness, not a practical estimation recommendation.

A14 (M07 §4): take the stipulated fair coin P and the fixed Bernoulli candidates A=3/5 and B=4/5. Using natural logarithms, D(P||A) = (1/2) log(25/24), and D(P||B) = (1/2) log(25/16). This follows by adding the two equiprobable log mass ratios; both log arguments exceed one. The expected one-draw log likelihood ratio of A against B is (1/2) log(3/2), exactly D(P||B)-D(P||A), since (25/16)/(25/24)=3/2. Both divergences are strictly positive. Relative preference does not prove absolute adequacy. The two candidate success probabilities differ from the stipulated truth by 1/10 and 3/10.

The real finite two-cell formula is used only for the two interior candidate probabilities; it is not an extended-real KL definition and does not address A12's singular Dirac measures. The historical notes were reread; no private text or locator is included.

## Evidence contract

- Candidate: [Batch12_45C.lean](Batch12_45C.lean), 10 named declarations.
- Local exact fixtures: 3/3 methods passed, including 4,913 scalar triples, 289 midpoint pairs, and the exact rational log-argument identities. The fixture checks rational arguments and ordering, not a numerical approximation to logarithms or a formal proof.
- Locally executed fixture SHA-256: `df5afcf4158c4097ad0f1e60938dc12f33f41576a4f67df46bba80a7f65e1921`; Git blob: `e183fad0c3feedd225fd14fa7e176ced13c713f2`.
- Hosted verification requires pinned Lean/Mathlib, warning-as-error native elaboration, exact ordered theorem names and only the conventional analytical foundation dependencies. Actual report sets must be retained. No empty-axiom promotion, independent review or release is claimed.

The scalar inequality and finite KL calculations are abstract limitations, not a change to an inference system or a scientific qualification decision. A12 and M01.02 remain measure-theoretic correspondence, and the arbitrary-p empirical mean and almost-sure convergence obligations remain separate.
