# Finite information gain and deterministic copies

These mathematical proofs cover finite hypothesis and observation spaces. They establish the entropy and likelihood claims reviewed under G70 and G75 in ordinary real arithmetic. The repository's strict Lean inventory counts machine-checked declarations separately.

## G70 · posterior odds on an observed atom

Let two hypotheses have positive prior masses π₁ and π₂. Let Lᵢ(y) denote the probability of observation y under hypothesis i. For an atom with both likelihoods positive, Bayes' formula and cancellation of the common evidence probability give

$$
\frac{P(H=1\mid Y=y)}{P(H=2\mid Y=y)}
= \frac{\pi_1}{\pi_2}\frac{L_1(y)}{L_2(y)}.
$$

If the two full observation laws agree, apply their equality to the singleton event {y}. This gives L₁(y) = L₂(y). At every positive atom of this common law the likelihood ratio is one, so the posterior odds equal the prior odds. The same argument applies to a complete observation history regarded as a single finite-valued observation. Positivity matters because both hypotheses can assign zero probability to an atom.

## G70 · expected information gain

Write p(h,y) for a finite joint law, p(h) and p(y) for its marginals, and p(h|y) = p(h,y)/p(y) for p(y) > 0. Use natural logarithms and sum over positive joint masses. For a finite law r write H(r) = −Σᵢ rᵢ log rᵢ, with a zero mass contributing zero. Conditional entropy H(H|Y) is the average of posterior entropies at positive y. Define

$$
I(H;Y)=\sum_{p(h,y)>0}p(h,y)\log\frac{p(h,y)}{p(h)p(y)}.
$$

At every contributing pair the ratio inside the logarithm equals p(h|y)/p(h). Summing the log p(h|y) terms gives −H(H|Y). Grouping the log p(h) terms by h gives −H(H). Grouping the same expression by y gives the expected posterior divergence. Therefore

$$
I(H;Y)=H(H)-H(H\mid Y)
=\sum_{p(y)>0}p(y)D_{\rm KL}\big(p(\cdot\mid y)\,\|\,p(\cdot)\big).
$$

For finite laws r and s with s positive wherever r is positive, the inequality −log t ≥ 1−t at t = sᵢ/rᵢ gives

$$
D_{\rm KL}(r\|s)\ge \sum_{r_i>0}(r_i-s_i)
=\sum_{r_i=0}s_i\ge 0.
$$

Equality requires t = 1 at every positive rᵢ and zero remaining s mass. It holds exactly when r = s. Every posterior above has support inside the support of its prior. The weighted sum is consequently nonnegative and equals zero precisely when p(h|y) = p(h) for every positive y and every h. This is equivalent to independence, including zero-mass rows or columns.

A single observation may increase entropy. For instance, take prior (9/10,1/10) and likelihoods (1/9,1) for a particular binary outcome. Its evidence probability is 1/5 and the posterior is (1/2,1/2). The strict inequality H(1/2,1/2) > H(9/10,1/10) follows from the positive KL divergence of the latter law from the uniform law.

## G75 · the chain rule and an exact copy

For a finite joint law of H, Y and Z, define conditional mutual information by averaging mutual information in the conditional joint law of (H,Z) over positive y. On positive triples,

$$
\frac{p(h\mid y,z)}{p(h)}
=\frac{p(h\mid y)}{p(h)}\frac{p(h\mid y,z)}{p(h\mid y)}.
$$

Taking logarithms and summing with weights p(h,y,z) gives I(H;Y,Z) on the left. Summing the first term over z gives I(H;Y). For fixed y, the second ratio equals p(h,z|y)/(p(h|y)p(z|y)), whose conditional expectation is the mutual information under that y. Hence

$$
I(H;Y,Z)=I(H;Y)+I(H;Z\mid Y).
$$

Suppose Z = d(Y) almost surely for the same deterministic function d throughout the model. At each positive y, Z is constant and p(h,z|y) = p(h|y)p(z|y) for every h,z. The conditional information is zero. Observing the pair therefore gives exactly I(H;Y), even if d maps several distinct observations to one copied value.

For the likelihood statement, write Lᵢ(y,z) = Lᵢ(y)Lᵢ(z|y) whenever y has positive mass under hypothesis i. On a pair with positive joint mass under both hypotheses, divide these factorizations to obtain the joint Bayes factor as the first Bayes factor times the conditional Bayes factor. For a deterministic copy, at the compatible pair (y,d(y)), the conditional copy likelihood is one under each. The conditional likelihood ratio is one, and the joint likelihood ratio of the pair equals that of y alone. At an incompatible pair the conditional likelihoods are both zero and a likelihood ratio there is undefined.

## Exact arithmetic checks

The companion Python script checks an exhaustive bounded family of integer-weight tables. A sum of terms w log(a/b) is represented by the positive rational product of (a/b) raised to the integer powers w. With total table weight N, this represents the exponential of N times the corresponding information value. Strict monotonicity of the exponential preserves comparisons and equality. No floating-point tolerance enters the check.

Run `python3 examples/finite_evidence_checks.py` from the repository root. It tests posterior odds, entropy and expected KL, the chain rule on three-variable tables, and deterministic copies. The universal arguments are given above. The executable enumerates only its declared finite ranges.
