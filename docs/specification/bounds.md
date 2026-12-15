# Numerical guarantees and refusal boundaries

[Specification](README.md) · [Proof map](proof-map.md) · [Finite history examples](../../verification/dev61/BOUNDS.md)

A certificate is conditional on the supplied law and enclosures. Always record the target, the common space of comparison, the horizon, evidence floor, approximation, endpoint directions and any exhausted budget. There are three different finite guarantees.

| Entry point | Compared quantity | What is retained |
|---|---|---|
| [`finite_history_inference`](../../runtime/source/ffbbp/dev59_certified_inference.py) | Current marginal at each step | Approximate law and a propagated error allowance |
| [`joint_history_inference`](../../verification/dev60/runtime/ffbbp/dev60_joint.py) | Complete finite paths and smoothed events | Full endpoint messages and a sparse approximation |
| [`association_smoothing`](../../verification/dev61/runtime/ffbbp/dev61_bounds.py) | Clock, physical paths and ordered mark origins | Full scan and clock sums, restricted association sums and selected paths |

## B1

### Finite variation and rectangles

On a common finite labelled alphabet $\Omega$,

$$
d_{\mathrm{TV}}(P,Q)=\max_{A\subseteq\Omega}|P(A)-Q(A)|
=\sum_x(P_x-Q_x)_+=\tfrac12\sum_x|P_x-Q_x|.
$$

The maximizing positive event contains all positive differences. Total mass equality balances the two signs. Taking inverse images of events proves that every deterministic projection contracts TV. For any bounded score $f$, subtract its minimum and bound each signed part to get $|Pf-Qf|\le\operatorname{osc}(f)d_{\mathrm{TV}}(P,Q)$, with $\operatorname{osc}(f)=\max f-\min f$.

Let $\ell_x\le w_x\le h_x$ be nonnegative unnormalized weights. Write $L_A=\sum_{x\in A}\ell_x$, $H_A=\sum_{x\in A}h_x$ and require $L_\Omega>0$. For $P_x=w_x/\sum_y w_y$, monotonicity in event and complement masses gives

$$
\frac{L_A}{L_A+H_{A^c}}\le P(A)\le
\frac{H_A}{H_A+L_{A^c}}.
$$

These endpoints are attained for a free weight rectangle by using opposite corners inside and outside $A$. Dependence between entries can make the interval conservative. [`posterior_box`](../../runtime/source/ffbbp/dev54_finite_bounds.py) takes the largest upper event probability minus $Q(A)$ over all events through 12 states. For larger nonpoint rectangles it sums the largest absolute singleton deviations, halves and clips at one. Empty and full events remain exact.

## B2

### Current-marginal transport

Suppose $d_{\mathrm{TV}}(P,Q)\le d$ before a step. Each formula below applies to **all** target laws satisfying its premises.

**Transition.** Given stochastic target rows $K_i$ and approximate rows $R_i$ on a common destination alphabet, let $\alpha=\max_{i,j}d_{\mathrm{TV}}(K_i,K_j)$. Then

$$
d_{\mathrm{TV}}(PK,QR)\le
\min\left(1,\alpha d+\sum_i Q_i d_{\mathrm{TV}}(K_i,R_i)\right).
$$

For any event $A$, $K_i(A)$ oscillates by at most $\alpha$. Apply B1 to compare $PK$ with $QK$, then use the triangle inequality and convexity for $QK$ versus $QR$. Point inputs at maximally separated rows show that no smaller uniform contraction factor is possible for $K$. The input and destination alphabets can have different sizes.

**Likelihood.** Let $0\le l\le f\le u$ componentwise bound the target likelihood and let $g\ge0$ be the actual approximate likelihood. From B1,

$$
a=\max(\min l,Ql-d\operatorname{osc}(l))\le Pf\le
\min(\max u,Qu+d\operatorname{osc}(u)).
$$

Require $a>0$ and $Qg>0$. For measures $\mu_i=P_i f_i$, $\nu_i=Q_i g_i$, total weights $m,n$ and $m\ge n$, each positive normalized difference is at most $(\mu_i-\nu_i)_+/m$. Reverse roles for $n>m$. Since $\mu_i-\nu_i=(P_i-Q_i)f_i+Q_i(f_i-g_i)$, the signed surpluses imply

$$
d_{\mathrm{TV}}(\mu/m,\nu/n)\le
\min\left(1,\frac{d\max u+\max\{Q(u-g)_+,Q(g-l)_+\}}{\max(a,Qg)}\right).
$$

Here $Q(u-g)_+$ means the expectation of the **pointwise** positive part. If $a=0$, a positive target normalizer has not been established. This is different from proving the target observation impossible.

**Pruning.** Conditioning $Q$ on a retained set $S$ of positive mass changes it by exactly $Q(S^c)$ in TV. The target stays fixed. Add that loss to the previous bound and clip at one. In the finite composition procedure, the explicit `missing` operation represents a unit likelihood. A scheduled report that failed to arrive can carry state-dependent information. In that case use its missing-report probability in the observation update, as in [M5](model.md#m5). The [DEV59 composition](../../verification/DEV59_IMPLEMENTATION.md) rounds allowances upward to the dyadic grid after operations. For $b$ bits, $d\le 2^{-b}\lceil 2^b d\rceil<d+2^{-b}$. The approximate law remains rational. Induction protects each **current** event by $[Q(A)-d,Q(A)+d]\cap[0,1]$.

## B3

### Complete trajectories

**Why a different calculation is needed.** Equal mixtures on paths $\{00,11\}$ and $\{01,10\}$ agree on each time marginal and have trajectory TV one. Also, a branch of prior mass $1/100$ gets posterior mass $9900/(9900+99)=100/101$ after a likelihood ratio of 9,900. Dropping it early can lose most of the smoothed target. [Both regressions](../../verification/dev60/tests/test_joint.py) concern full histories.

For each complete path multiply its lower factors to obtain $\ell_x$ and its upper factors to obtain $h_x$. Include initial weights, each transition and each likelihood exactly once. Nonnegativity preserves the inequalities. A transition box must contain a stochastic row for each source state. The endpoint matrices themselves can have nonunit row sums.

For either endpoint let $M_t(i,j)$ be the transition bound times the destination likelihood bound. Initialize $a_0$ with the endpoint initial weights and $b_T$ with ones. Compute

$$
a_t(j)=\sum_i a_{t-1}(i)M_t(i,j),\qquad
b_{t-1}(i)=\sum_j M_t(i,j)b_t(j).
$$

Then $\sum_j a_t(j)b_t(j)$ equals the endpoint evidence at every epoch by substitution. Never normalize these intermediate messages. Sum $a_t(j)b_t(j)$ over each requested event and apply B1. The endpoint graphs include all target paths, even those eliminated from the approximation. For a selected event, obtain its complement using the **same** endpoint, for example $H_{A^c}=H_\Omega-H_A$.

The [DEV60 implementation](../../verification/DEV60_JOINT.md) masks approximate states after their observations and selects the largest remaining path weights with deterministic ties. Normalize over the retained support $S$. With singleton lower probabilities $p_x^-$ from B1,

$$
d_{\mathrm{TV}}(P,Q)=\sum_{x\in S}(Q_x-P_x)_+
\le\sum_{x\in S}(Q_x-p_x^-)_+.
$$

Point bounds yield equality. Only when $Q=P(\cdot\mid S)$ can one infer equality to omitted mass by conditioning alone. An approximation with different preselection weights may have additional error. The solver reports an omitted target interval separately from local mask and beam losses.

## B4

### Clocks and ordered mark assignments

Supply the [M2 clock law](model.md#m2), with observations entering through scans and every history observation slot set to `missing`. Each state supplies one Bernoulli detector per object, categorical mark laws, a clutter count law and iid clutter marks. Object identifiers are local to the supplied model. Dependence or cross-time identity needed by an event must be encoded in the state.

Consider a uniformly shuffled **ordered** list $y$ of length $m$. Let assignment $a$ place each detected object at one distinct index and place clutter, labelled 0, at the other $c$ indices. For detected set $D$, count probabilities $v_c$, clutter law $q$, detection probabilities $p_i$ and conditional marks $f_i$,

$$
w(a,y)=\frac{c!}{m!}v_c
\prod_{j:a_j=0}q(y_j)
\prod_{j:a_j=i>0} p_i f_i(y_j)
\prod_{i\notin D}(1-p_i).
$$

There are $c!$ permutations of the clutter labels per placement out of $m!$ equiprobable permutations, even for equal-valued marks. Summing over assignments and lists gives one by the emission experiment. For one always-detected object and one certain clutter mark, both with the same deterministic value, two origin lists each receive mass $1/2$. Counting each with unit mass would double the likelihood. An observed empty list contributes $v_0\prod_i(1-p_i)$.

**Bounds and selection.** Use lower and upper products, reversing endpoints for a miss. Keep any branch with positive upper mass in endpoint sums even when its nominal mass vanishes. Within a scan, collect all prefix sums by occupied object subset. Keep the $K$ highest nominal prefixes per subset separately. Every discarded positive prefix has $K$ alternatives with the same remaining choices and terminal factors, each at least as heavy. This proves the top-$K$ property for that scan by replacing prefixes, with lexicographic ties. It does not imply the retained origins are optimal for other parameter values inside the boxes.

For each clock, multiply the initial law by its weight. Propagate full endpoint messages as in B3 and also a second set using only selected local assignments, before applying path masks. Maintain the best $B$ approximate prefixes per current state and clock, subject to those choices and masks, then select globally. The prefix argument works only when the state preserves all continuation information. Sum over clocks for the common evidence. The posterior of a clock is its **weighted** evidence divided by that same total.

With retained approximate weights $q_x$, $R=\sum_{x\in S}q_x>0$ and $H=H_\Omega$, $P_x\ge\ell_x/H$. Thus the implementation computes

$$
d_{\mathrm{TV}}(P,Q)\le\frac{\sum_{x\in S}(q_x H-\ell_x R)_+}{RH}.
$$

Require positive lower evidence. As in B3, the bound is exact for point target factors. Report posterior omissions of local assignments and final paths using B1 on complements. These losses overlap and must not be added. In the [three-epoch fixture](../../verification/dev61/tests/test_bounds.py), $K=16,B=1024$ retains all 107 positive paths. Reducing $B$ to 5 gives TV $503233/1540033$ for the point law. The [input contract](../../verification/dev61/BOUNDS.md) lists work, frontier and output caps.

### How the messages and retained paths interact

```mermaid
flowchart TD
    A["Clock and state graph"] --> B["Enumerate scan origins by occupied subset"]
    B --> C["Full endpoint sums"]
    B --> D["Top K local assignments"]
    C --> E["Forward and backward messages"]
    D --> F["Restricted forward sums"]
    D --> G["Apply masks and retain best paths"]
    E --> H["Evidence and smoothed events"]
    H --> I["Compare omitted mass and joint TV"]
    F --> I
    G --> I
```

The following pseudocode mirrors `_scenario` and `association_smoothing` in [the finite solver](../../verification/dev61/runtime/ffbbp/dev61_bounds.py). The first and last entries of a mass record enclose the target. For a clock or scan the middle entry uses the nominal choice inside the specified box. For the initial law and transitions it uses the supplied approximation, which may lie outside the target box. Rank by the resulting approximate mass with deterministic ties.

```text
for each complete clock map:
    weight the prior by the clock probability
    initialize full sums, restricted sums and paths from that prior
    for each physical epoch and each destination state:
        sum incoming full and restricted masses separately
        extend approximate prefixes through allowed destinations only
        for each scan placed here:
            multiply full sums by the sum over all assignments
            multiply restricted sums by the sum over selected assignments
            extend approximate paths by the selected assignments and rank
    check backward products against the full mass at every epoch
    accumulate full and restricted totals and candidate paths
rank across clocks and require positive lower evidence and retained mass
normalize selected paths and compute the two omission intervals and TV bound
```

**Optional Poisson clutter.** For $0\le r\le32$ and $N=2^{128}$,

$$
(1-r/N)^N\le e^{-r}\le (1+r/N)^{-N}
$$

by $e^x\ge1+x$ in both directions. The bases are nonnegative. Round outward on a 320-bit fractional grid, square 128 times with outward rounding, then round outward at 160 bits. Multiply by $r/j$ successively to obtain count bounds through $m$. For a nominal extension use the lower probabilities through count 24 and put the rest at 25. No admitted list exceeds 24 marks. The target retains the Poisson law.

**N29 origin sensitivity is a separate calculation.** [`association_bounds`](../../verification/dev61/runtime/ffbbp/dev61_posterior.py) groups the issued binary64 paths by paired H origin histories and sums their exact integer multiples of $2^{-1074}$. Renormalize to $P$. Retain every physical path in the highest-ranked origin groups $S$, with $s=P(S)>0$. For $Q=P(\cdot\mid S)$ the nominal TV is $1-s$. If every one of $n$ active bundles has multiplicative perturbation in $[1-e,1+e]$ on unchanged support, write $L=(1-e)^n,H=(1+e)^n$ where $0\le e=\text{factor\_ppm}/10^6<1$. The perturbed target $P'$ obeys

$$
\frac{(1-s)L}{(1-s)L+sH}\le P'(S^c)\le
\frac{(1-s)H}{(1-s)H+sL},\qquad d_{\mathrm{TV}}(P',Q)\le 1-sL/H.
$$

B1 yields the first bracket. On $S$ both laws dominate $(L/H)P$, giving the common mass in the second inequality. The radius is a user assumption. This calculation neither estimates calibration error nor grades the binary64 weights against the unrounded generative model.

## B5

### Polynomial cells and continuous quantities

For a compact interval and a rational polynomial prior density $p$, nonnegative likelihood $f$ and observable $g$, the target is $\int pfg/\int pf$. Require positive prior and joint integrals. For a cell $[a,b]$ write $x=a+(b-a)t$ and expand the polynomial in $t$ with coefficients $c_k$. Its degree-$n$ Bernstein coefficients are

$$
b_j=\sum_{k=0}^j c_k\frac{\binom jk}{\binom nk},\qquad
B_{j,n}(t)=\binom nj t^j(1-t)^{n-j}.
$$

Expanding the binomial theorem gives $t^k=\sum_{j\ge k}\binom jk B_{j,n}/\binom nk$. The basis is nonnegative and sums to one, so the extreme coefficients enclose the polynomial. A negative lower coefficient can indicate a loose bound. Subdivide or report unresolved nonnegativity.

- [DEV59](../../verification/DEV59_NUMERICAL.md) computes exact prior cell masses $m_i$. A proposed lower mean $r$ is sound if $\sum_i m_i\inf_i(f(g-r))\ge0$. Use the minimum of the four endpoint products for each cell enclosure. Reverse direction and use maxima for an upper bound. This argument allows dependence inside a cell. Refinement and grid precision affect tightness and work. When the [range algorithm](../../runtime/source/ffbbp/dev59_certified_inference.py) divides likelihoods by a common $s>0$ before outward rounding, restore the original evidence units by multiplying each evidence endpoint by $s$. The common factor cancels from a normalized posterior. For example, changing a constant likelihood from 1 to 3 triples the evidence and leaves all posterior expectations unchanged.
- [DEV60 polynomial moments](../../verification/dev60/runtime/ffbbp/dev60_performance.py) exploit $B_{i,n}B_{j,m}=\binom ni\binom mj B_{i+j,n+m}/\binom{n+m}{i+j}$. Each degree-$n$ basis term integrates to $(b-a)/(n+1)$ under the change of variable. Integrate the products exactly, normalize once and round endpoints outward.

A finite cell law compares masses on the shared partition. To use B2 over time, justify the cell transition and observation bounds for every relevant hidden configuration or conditional distribution. A continuous density and finitely many atomic quadrature nodes can give TV one by taking the set of nodes. Narrow cell intervals do not remove that obstruction.

**Counterexample to changing the quadrature rule.** In the [fixed comparison](../../verification/DEV58_QUADRATURE.md), independent $X\sim\operatorname{Beta}(1,1)$, $Y\sim\operatorname{Beta}(2,3)$ and likelihood $1+20X^4Y^4$ give $P(X\ge1/2\mid\text{observation})=29/48$. Indeed $E[Y^4]=1/14$ and the upper-half fourth moment integral for $X$ is $31/160$. The resulting numerator is $1/2+20(31/160)/14$ and the denominator is $1+20/(5\cdot14)$. Reweighting the same four nodes by half-cell masses increases absolute error from about 1.68 to 4.44 percentage points in this case.

## B6

### Arithmetic scope

**Rational histories.** The new history APIs accept integer or rational-string scalars. The [parser](../../runtime/source/ffbbp/dev59_certified_inference.py) limits input components to 512 bits and checked arithmetic to 4,096 bits. Exceeding arithmetic, expansion or storage limits is a refusal. It gives no approximate success. DEV60 and DEV61 path endpoints use rational arithmetic even though their schemas validate the inherited `precision_bits` field.

**Binary64, N29 overflow.** For $N\sim\operatorname{Pois}(r)$, direct subtraction can lose the entire small positive tail. For $0<r\le1$ the [installed count kernel](../../verification/dev61/runtime/ffbbp/dev61_count.py) evaluates

$$
P(N\ge2)=e^{-r}\frac{r^2}{2}\sum_{k=2}^\infty\frac{2r^{k-2}}{k!}.
$$

It sums backwards through order 20. Relative to the leading term, the omitted series is at most $(2/21!)/(1-1/22)<4.2\cdot10^{-20}$. This bounds truncation alone. For $r>1$ the complement $1-(1+r)e^{-r}$ is at least $1-2/e$. The kernel refuses nonpositive or nonfinite rates, subnormal or zero returned probabilities and values rounded to one. The installed owner also rejects loss of a positive complete-path mass. [The separate decimal regression](../../verification/dev61/tests/test_tails.py) exercises the tiny-exposure case. A small absolute discrepancy alone could hide a large relative error.

**P2 display.** The [separate R4 reference](../../verification/dev61/p2/README.md) retains exact factors $Qe^{-V}$ with positive rational $Q$ and nonnegative rational $V$. Evaluate $\log Q-V$ with decimal enclosures before display conversion. Accept when both bounding endpoints round to the same binary64 value or the documented direct rational path applies. A displayed zero due to underflow is distinct from exact zero evidence. This route does not supply a general binary64 guarantee for I1–I6.

**Historical width criterion.** The [frozen three-scan comparison](../../runtime/docs/precision.md) illustrates the difference between a numerical criterion and a general guarantee. B15 missed the evidence-width limit of 0.001 with width approximately 0.876. Both B16 routes met this criterion on the same model and prior. The MPFR-256 width was about 0.0006954. These are widths of enclosures for one fixed evidence calculation. They give no calibration or universal error rate for a sampler.
