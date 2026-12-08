# Finite mathematical review

The candidate adds twelve named Lean theorems on four historical claims. Lean 4.35.0 reported an empty axiom set for each. Fourteen Lean examples cover normalization, changes in odds when likelihoods differ, exact duplication, a failed factorization, degenerate confidence sets and attainment of the diameter bounds. The historical count of 1,075 belongs to the earlier snapshot.

| Claim | Candidate theorem | Scope |
| --- | --- | --- |
| G70, equal likelihoods | `priorOddsOfCommonLaw`, `normalizedPosteriorOfCommonLaw` | For two finite laws agreeing on every Boolean event, a positive event gives Bayes factor one. Updating positive first prior weight and nonnegative second weight preserves the full normalized Boolean prior law. The odds statement accepts any nonnegative rational prior odds with positive denominator. |
| G71, factorization | `identifiableIffUniqueValue`, `identifiableIffAttainedFactor`, `finiteAttainedFactor` | For arbitrary model spaces, fiber constancy is equivalent to a unique target value at each attained observation law. A section of the observation map supplies an actual unique factor function on its image. Exhaustive finite enumeration and decidable law equality construct the section. Uniqueness is pointwise. |
| G75, exact duplication | `duplicateConditionalLikelihoodRatio`, `duplicateIdentifiedSet`, `reversibleIdentifiedSet` | Under each hypothesis, condition on the same event of positive mass. Observing the event again contributes conditional likelihood ratio one. Any law encoding with a left inverse preserves membership of every target value in the identified set. Pairing a law with itself has first projection as a left inverse. |
| M15.02, confidence-set diameter | `coverageDiameterBounds` | One finite positive-mass observation law and a procedure returning a finite set of natural coordinates. If both exclusion probabilities are at most rational α with 0 ≤ α ≤ 1/2, the theorem bounds the actual diameter tail and expectation. The denominator of α is independent of the law's total weight. |

## Finite diameter

For a finite confidence set, the module computes the maximum ordered-pair difference, with zero for the empty set. If both a and b belong to the set, its diameter is at least b − a for a ≤ b. The two exclusion events therefore cover the complement of the diameter tail. Adding their probabilities yields P(diameter ≥ b − a) ≥ 1 − 2α. On the tail the diameter is at least b − a, so E[diameter] ≥ (b − a)(1 − 2α). Both probabilities and the expectation are formed from the same weighted list and normalized by its positive total mass.

The example with four equiprobable units places two on {0, 3}, one on {0}, and one on {3}. Each endpoint has coverage 3/4. The diameter is three with probability 1/2 and zero otherwise, so its expectation is 3/2. This attains both inequalities. A zero-mass row in the executable example checks that an arbitrarily large reported diameter there has no effect.

The same proof in measure-theoretic prose allows real-valued confidence sets and infinite diameter. It needs measurable endpoint-inclusion and diameter events, a measurable nonnegative diameter for the expectation, and a single law for the reported confidence set under the two models. A randomized procedure requires the same auxiliary randomization law. A native measure-theoretic Lean declaration remains a separate deliverable.

## Information-theoretic source claims

The following finite-alphabet derivations describe the remaining analytical statements. The candidate's Lean declarations cover the likelihood and structural results in the table.

Let H and X have finite alphabets and joint mass p(h,x). Use any logarithm base greater than one and omit zero joint mass terms. For p(h,x) > 0 both marginals are positive. Substituting p(h|x) = p(h,x)/p(x) in the definition gives

$$I(H;X)=\sum_{h,x}p(h,x)\log\frac{p(h,x)}{p(h)p(x)}
=\sum_{x:p(x)>0}p(x)D_{\rm KL}(p(H\mid x)\Vert p(H)).$$

For natural logarithms, −log t ≥ 1 − t on t > 0. Applying it to t = q_i/p_i and summing over p_i > 0 gives D(p‖q) ≥ 1 − ∑_{p_i>0}q_i ≥ 0 when q is positive on the support of p. Equality requires matching weights on that support, which already carry total mass one. Changing the log base rescales the result by a positive constant. In the displayed application a positive posterior entry always has positive prior mass. Thus expected information gain is nonnegative and is zero under independence.

For a second finite observation Y, each positive joint atom satisfies

$$\frac{p(h,x,y)}{p(h)p(x,y)}
=\frac{p(h,x)}{p(h)p(x)}\,
\frac{p(h,y\mid x)}{p(h\mid x)p(y\mid x)}.$$

Taking logarithms and averaging gives I(H;X,Y) = I(H;X) + I(H;Y|X), where the second summand is the expectation over positive-mass x of the mutual information in the conditional law. If Y is an exact copy of X, its conditional probability given X=x is one at y=x. Its conditional joint law with H factors at every such x. Each positive conditional summand consequently has log ratio zero. This proves I(H;Y|X)=0, even if I(H;X) is positive. Null histories contribute no term.

For arbitrary measures, conditional distributions, absolute continuity and extended-real conventions must be specified before transporting these finite sums to integrals. Conditional entropy differences involving infinity require additional hypotheses. Those generalizations and the finite Shannon identities above have no new Lean certification in this candidate.

## Checking the candidate

With the two modules built under the repository's pinned dependencies, run the executable boundary examples and the named axiom reports.

```sh
lake build FFBBP
lake env lean -DwarningAsError=true verification/diagnostics/FiniteEvidenceExamples.lean
lake env lean -DwarningAsError=true FFBBP.lean
python3 -I -B examples/finite_evidence_checks.py
```

Both proof modules were also elaborated directly against the matching baseline modules on Lean 4.35.0, commit `eb6cafb7290e8bd5f2937522d8d804f58f02bafc`. The twelve lines in the audit use the exact qualified declaration names, so historical replay of the baseline can retain its own fixed inventory.

## Integrated verification

The ordinary root entry point now imports both modules. The strict named inventory contains 1,087 unique theorems. The original 1,075 lines remain the exact prefix. Both added modules contribute 42 visible constants, all with empty axiom reports. The combined environment contains 2,407 constants in 51 modules. The original 2,365 kernel records match by name and all reported fields. The complete pinned local build passed 210 jobs. [Added strict report](evidence/FINITE_EVIDENCE_STRICT.txt) · [Added native records](evidence/FINITE_EVIDENCE_ENVIRONMENT.log)

The CI job also exercises five exact finite information tests. They enumerate 728 two-variable tables, 6,560 three-variable tables, 5,824 recodings and 648 positive-atom odds cases. The [written information identities](../mathematics/FINITE_INFORMATION_IDENTITIES.md) give the universal finite-alphabet proofs and zero-mass conventions.

The maintenance changes removed 64 of 65 prior warnings and replaced nine duplicate private arithmetic proof bodies with references to existing lemmas. On the maintenance-only tree, the type expressions of every original constant matched their baseline, as did the named and native reports and both primitive diagnostics. The remaining linter warning concerns the public proof-valued definition `rareDenPositive`. It keeps the same kernel kind and transparency for downstream callers.
