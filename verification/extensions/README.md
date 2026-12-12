# Batch 12.52 · Quantitative inference and approximation

The central estimate is an exact one. If a finite law discards probability mass $r<1$ and normalizes what remains, its total variation distance from the original law is **exactly $r$**. For a quantity whose values lie between 0 and 1, the absolute expectation error is therefore at most $r$. Section 7 proves this and explains how to include weight errors and sampling uncertainty.

These seven extensions build on the [foundations](../../mathematics/FOUNDATIONS.md) and [statement register](../register/BATCH12_46_STATEMENT_RECONCILIATION.json). They are separate candidates. The strict root, the analytical review branch and the 51 recorded dispositions retain their original scope.

## Reading and reproducing the results

The proofs below use ordinary mathematics. The [Lean candidate](Extensions.lean.in) covers the indicated portions using the existing finite rational laws. The [exact checks](check.py) exercise finite cases using integer and rational arithmetic. The following tables distinguish what each method checks.

| Section | Lean candidate scope | Further results proved below in prose |
|---|---|---|
| 1 · M02.03 | Infinite periodic paths, shift identity, equality of all Boolean path tests under phase shift, two prefix probabilities | The independent process and comparison of the two stationary laws |
| 2 · M05.01 | Mean, variance and total variation of both historical laws | Interpretation of the moment comparison |
| 3 · M06.02 | Equal priors, common positive integer scaling, component probabilities, total variance and original within/between terms | Arbitrary positive prior weights and common positive likelihood |
| 4 · M15.01 | Finite weighted Chebyshev inequality and empirical Bernoulli tail bound | Exponential tail and consequences for a fixed decision margin |
| 5 · M01.01 | Exact criterion for a summary to preserve every identifiable target | Representation of a single target on attainable observations |
| 6 · Sample size | Finite rational sufficient condition based on the actual Bernoulli variance | Uniform upper and two-point lower bounds |
| 7 · Approximation | Exact discarded mass distance and two-sided normalized expectation bounds | Perturbed weights, repeated transformations and an independent sampling allowance |

Run from the repository root with Python 3.10 or later.

```bash
python3 -I -B verification/extensions/check.py
```

For the separate native audit, use the repository's pinned toolchain and dependencies.

```bash
lake build FFBBP
python3 -I -B verification/extensions/check.py --lean
```

Both commands for the candidate check the source digest, the ordered theorem inventory and 54 frozen inputs from [5bc31d4](https://github.com/HMarcusWH/FFBBP/tree/5bc31d47b95be6350804ead655ca6bb9ccb3dc5f). These inputs comprise 51 Lean files and three build files. The checker hashes a compact, key-sorted JSON mapping of relative paths to SHA-256 digests. The [live verifier](../BATCH12_48_LIVE_VERIFICATION.md) additionally checks Git identities and the broader historical record.

The template suffix keeps candidate proofs separate from the accepted Lean source inventory. The native command copies the pinned bytes unchanged into a temporary Lean file in the generated build directory and requests no compiled output file. It requires successful elaboration with warnings treated as errors and exact agreement with [20 expected empty-axiom reports](expected.txt), including support lemmas. The expected report alone establishes no compilation result. An independent reviewer must still check statement correspondence and assumptions.

## 1. Two stationary processes agree through time two

Use indices $n=0,1,2,\ldots$. On a uniformly sampled phase $U\in\{0,1,2,3\}$ define $X_n=w_{(U+n)\bmod 4}$ with $w=0011$. This defines all coordinates on one probability space. For any offset $k$, replacing $U$ by $(U+k)\bmod 4$ preserves uniformity. The resulting path has coordinates $X_{n+k}$. Every finite joint law is consequently unchanged under a common time shift, including when indices repeat or have gaps.

In Lean the four phases are successive bit pairs $00,01,11,10$. The rotation $(a,b)\mapsto(b,1-a)$ cycles through them. The lemma `pathShift` identifies shifted coordinates pointwise. The theorem `stationaryPaths` compares the original and rotated path laws using an arbitrary Boolean test on the whole path. This construction needs only four weighted atoms even though each atom is an infinite sequence.

For a second process take $V$ uniform on $[0,1)$ and define

$$
Y_n=\lfloor 2^{n+1}V\rfloor-2\lfloor 2^n V\rfloor.
$$

Each length-$m$ binary prefix represents an integer $j$ and occurs exactly on $[j2^{-m},(j+1)2^{-m})$. This follows by successively taking the quotient and remainder of $\lfloor 2^m V\rfloor$ modulo two. For any $d$ distinct specified coordinates among these $m$, exactly $2^{m-d}$ prefixes realize prescribed bits. Their probability is $2^{-d}$. The bits are therefore independent and fair, which implies stationarity. Both process maps are measurable for the product sigma-algebra because the inverse images of cylinder sets are measurable.

Every adjacent pair occurs once per period in the first process. Both processes have fair single bits and uniform adjacent pairs. The word $000$ has probabilities $0$ and $1/8$ respectively, so the two stationary laws differ. This is a comparison of contiguous windows. The pair at indices 0 and 2 already distinguishes them.

## 2. Equal means can hide a unit variance difference

On the points $0,1,2$, take the original unnormalized weights $(0,2,0)$ and $(1,0,1)$. Both total two. The first moments after normalization are $1$ and $1$, and the second moments are $1$ and $2$. Subtracting the squared means gives variances $0$ and $1$. The event $\{1\}$ has probability one in the first law and zero in the second, so total variation is one. The theorem `equalMeanDifferentVariance` uses the actual historical law definitions, including the zero-weight rows.

## 3. A common likelihood leaves both odds and structural variance unchanged

Let a model indicator choose the deterministic outcomes $0$ and $10$ with prior weights $a,b>0$. At an observation where the two likelihoods have the same finite positive value $k$, the unnormalized posterior weights are $ak,bk$. Dividing by $k(a+b)$ gives probabilities $p=a/(a+b)$ and $1-p=b/(a+b)$. Posterior odds are $a/b$. With densities this statement applies where both densities are defined and their common value is positive.

Conditional on the model, variance is zero. The posterior mean and second moment are $10(1-p)$ and $100(1-p)$, so the entire variance is between models,

$$
100(1-p)-100(1-p)^2=100p(1-p).
$$

For equal priors this is $25$. The Lean proof `varianceRescale` shows why a common positive integer multiplier leaves the variance of *any* finite natural-coordinate law unchanged. Both the numerator $MT-S^2$ and denominator $M^2$ acquire the same factor $k^2$, where $M,S,T$ are total mass, first and second raw weighted sums. The theorem `mixtureOddsVariance` specializes this identity to the original two-model law. A zero common likelihood gives no normalized posterior by this argument.

## 4. Quantitative convergence for empirical proportions

Let $X_i$ be independent Bernoulli variables of common success probability $p$, and let $\hat p_n=\sum_{i=1}^n X_i/n$ for $n\ge1$. Linearity gives $E\hat p_n=p$. The cross terms in the centered second moment vanish by independence, leaving $\operatorname{Var}(\hat p_n)=p(1-p)/n$.

For $e>0$, the squared deviation is at least $e^2$ on the event $|\hat p_n-p|\ge e$. Taking expectations gives

$$
\Pr(|\hat p_n-p|\ge e)\le\frac{p(1-p)}{ne^2}\le\frac{1}{4ne^2}.
$$

The second inequality follows from $(p-1/2)^2\ge0$. Both endpoint laws have zero failure probability. The Lean proof works with any selected subevent of the deviation event. The predicate `outside` clears the positive denominators for an atom $x$ on a coordinate scale $c>0$ with raw first moment $S$. Its test is $|Mx-S|\ge Mc e$. The lemma `centeredEnergy` supplies the exact weighted identity

$$
\sum_x w_x(Mx-S)^2=M(MT-S^2).
$$

For the empirical proportion the coordinate is the count, $c=n$ and the law is the existing iterated independent Bernoulli sum. The theorem `empiricalTail` uses its proved variance formula.

**Exponential refinement.** For one Bernoulli variable define $g(t)=\log(1-p+pe^t)-pt$. Then $g(0)=g'(0)=0$. Differentiation gives $g''(t)=r_t(1-r_t)\le1/4$ with $r_t=pe^t/(1-p+pe^t)$. Taylor's theorem gives $g(t)\le t^2/8$ for either sign of $t$. Independence multiplies the moment generating functions. On the upper tail and for $t>0$, $\exp(t\sum_i(X_i-p))\ge\exp(tne)$, so

$$
\Pr(\hat p_n-p\ge e)\le\exp(-tne+nt^2/8).
$$

Setting $t=4e$ and applying the same argument to the lower tail gives $2\exp(-2ne^2)$ for the two-sided event. For a fixed decision threshold at distance $g>0$ from the true parameter, a wrong-side decision requires a one-sided deviation of at least $g$. Its probability is bounded by $\exp(-2ng^2)$. This bound becomes uninformative as the allowed margin approaches zero. For independent die throws, applying this result to parity indicators bounds error in the parity frequency alone.

## 5. Which summaries preserve identifiable functionals?

Let $O:\Theta\to Y$ be the observation-law map and $T:Y\to S$ a deterministic summary. A target $q:\Theta\to V$ is determined by the summary precisely when it is constant on the fibers of $T\circ O$. Necessity follows by evaluating the same summary twice. For sufficiency, each attained value $s$ determines the unique value $q(\theta)$ shared by all $\theta$ for which $T(O(\theta))=s$. These values define a unique function on the attained summaries. There is no claim of measurable extension to other summaries.

**Uniform preservation criterion.** Every target identifiable from $O$ is identifiable from $T\circ O$ if and only if $T$ is injective on the range of $O$. If it is injective there, equality of summaries forces equality of laws and hence equality of target values. Conversely, take the law itself as the target $q=O$. Its preservation forces exactly this injectivity. In Lean, `preservesEveryTarget` uses targets valued in $Y$ for the equivalence, and `retainsTarget` allows arbitrary output types for the sufficient direction.

The condition can fail while a particular target remains identified. For instance, keeping only the mean identifies the mean but loses the variance in Section 2.

## 6. Upper and lower sample-size bounds

For $0<\delta<1$ and $e>0$, either of the following positive sample sizes suffices for the empirical Bernoulli proportion to have two-sided error probability at most $\delta$, uniformly in $p$,

$$
n\ge\left\lceil\frac{1}{4\delta e^2}\right\rceil
\quad\text{or}\quad
n\ge\left\lceil\frac{\log(2/\delta)}{2e^2}\right\rceil.
$$

Substitution into the two bounds in Section 4 proves the claims. If a variance bound $v\ge p(1-p)$ is available, the first numerator $1/4$ can be replaced by $v$. The Lean theorem `sampleSize` checks the rational inequality $p(1-p)/n\le\delta e^2$ and cancels the positive factor $e^2$.

**A necessary sample size for any estimator.** Suppose $0<e<1/2$, $0<\delta<1/2$, and the same estimator has failure probability at most $\delta$ for all $p$, where failure means absolute error at least $e$. Consider the two parameters $1/2-e$ and $1/2+e$ with $n$-sample laws $P,Q$. The two open success intervals are disjoint. At each data word, even with common auxiliary randomization, the sum of the two conditional success probabilities is at most one. Multiplying failure probabilities by their respective word weights and summing shows the sum of risks is at least $\sum_x\min(P_x,Q_x)=1-\mathrm{TV}(P,Q)$.

The affinity $A=\sum_x\sqrt{P_xQ_x}$ factors over the independent trials as $A=(\sqrt{1-4e^2})^n$. Applying Cauchy–Schwarz to $|\sqrt{P_x}-\sqrt{Q_x}|(\sqrt{P_x}+\sqrt{Q_x})$ gives $\mathrm{TV}(P,Q)\le\sqrt{1-A^2}$. Consequently $1-2\delta\le\sqrt{1-A^2}$ and

$$
n\ge\frac{\log(1/[4\delta(1-\delta)])}{-\log(1-4e^2)}.
$$

This necessary bound and the exponential sufficient bound both scale as $e^{-2}\log(1/\delta)$ when $e$ and $\delta$ approach zero. They concern the stated independent Bernoulli experiment. A finite sample guarantee for a hidden parameter additionally needs identifiability.

## 7. Certified error for finite approximations

For probability vectors $P,Q$ on a common finite alphabet, write $\mathrm{TV}(P,Q)=\tfrac12\sum_i|P_i-Q_i|$. The positive and negative parts of $P-Q$ have equal mass, each equal to TV. Thus TV is the largest absolute event probability difference. Subtracting $\min f$ from a bounded function $f$ shows

$$
|E_P f-E_Q f|\le (\max f-\min f)\,\mathrm{TV}(P,Q).
$$

**Discarding mass.** Retain a set $B$ of mass $1-r>0$ and let $Q=P(\cdot\mid B)$. Outside $B$ the lost mass is $r$. Inside $B$ each probability increases by $P_i r/(1-r)$, with total increase $r$. Hence $\mathrm{TV}(P,Q)=r$. The indicator of the discarded set attains this bound. The Lean proofs `discardCost` and `discardExpectation` give the equality and the normalized expectation bound on the existing rational law type. Arbitrary repeated labels and zero-weight rows are allowed. The retained set is an event on labels. Losing all mass makes conditioning undefined.

**Perturbed weights.** Let $w,v$ be nonnegative vectors with positive sums $W,V$, and $D=\sum_i|w_i-v_i|$. If $W\ge V$, insert $v/W$ between $w/W$ and $v/V$ and apply the triangle inequality. The two distances in the sum of absolute differences are $D/W$ and $(W-V)/W$. Interchanging the roles when $V>W$ gives

$$
\mathrm{TV}(w/W,v/V)\le\min\left(1,\frac{D+|W-V|}{2\max(W,V)}\right).
$$

When weights are perturbed after truncation, add this bound for the retained weights to $r$, capped at one. This requires a justified error bound for the unnormalized weights. Agreement on a sample of entries cannot certify the sum $D$.

**Repeated transformations.** Let $K$ be a stochastic matrix and $\alpha=\max_{i,j}\mathrm{TV}(K_i,K_j)$ the largest distance between rows. Write $P-Q=d(U-V)$ with $d=\mathrm{TV}(P,Q)>0$ and normalized positive and negative parts $U,V$. Then $UK-VK=\sum_{i,j} U_iV_j(K_i-K_j)$. The triangle inequality gives $\mathrm{TV}(PK,QK)\le\alpha d$, also immediate for $d=0$. If at step $t$ the approximation deviates by at most $r_t$ from applying the same matrix to its own previous law, its distance to the exact sequence satisfies

$$
d_t\le\min(1,\alpha_t d_{t-1}+r_t).
$$

This recurrence applies to the stated linear transformations. A normalization after reweighting requires its own bound, especially when the retained mass can be small.

**Sampling allowance.** Suppose $\mathrm{TV}(P,Q)\le r$ is established and $n$ samples are drawn independently from $Q$. For a fixed event $A$, its indicators are Bernoulli with parameter $Q(A)$. Section 4 and the triangle inequality imply that with probability at least $1-\delta$,

$$
|\widehat Q_n(A)-P(A)|\le r+\sqrt{\log(2/\delta)/(2n)}.
$$

For example, dropping mass $1/100$ and taking 10,000 independent draws gives an absolute error bound below $0.024$ at 95 percent confidence for one fixed event. Dependence, adaptive event selection and simultaneous coverage require separate arguments.
