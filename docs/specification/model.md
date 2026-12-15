# Generative law and observation measures

[Specification](README.md) · [Inference](inference.md) · [Limits of interpretation](interpretation.md)

## M1

### Joint target

Fix a model, its parameters and the design (including any noninformative schedule). Let $X_{0:T}$ contain all physical and shared latent variables and let $D$ denote a clock hypothesis. A normalized initial law, stochastic kernels and a normalized conditional clock law define

$$
\Pi(dx,dd)=\pi_0(dx_0)\prod_{t=1}^T K_t(dx_t\mid x_{0:t-1})\,C(dd\mid x).
$$

For a fixed clock use a unit atom. With a static latent vector there is just the prior. Let $L(y,a\mid x,d)$ be a joint density or mass with respect to the declared observation measure $\nu$ and counting measure on discrete origins $a$. Require nonnegativity and $\sum_a\int L(y,a\mid x,d)\,\nu(dy)=1$ for each admitted conditioning state. Then

$$
Z(y)=\sum_a\int L(y,a\mid x,d)\,\Pi(dx,dd),\qquad
P_y(E)=\frac{\sum_a\int [(x,d,a)\in E]L(y,a\mid x,d)\,\Pi(dx,dd)}{Z(y)}.
$$

This requires $0<Z(y)<\infty$. Integrating the numerator over observations recovers the prior probability of events in $(X,D)$ by the normalization assumption. $Z$ is a density for continuous observations and changes with the choice of units. Evidence comparisons require the same recorded observations, conditioning design and measure, including any selection term and Jacobian.

Conditional independence permits multiplication **after** conditioning on the relevant shared variables. For two sensors sharing a nuisance $U$ with weights $p_u$, the joint factor is $\sum_u p_u L_1(u)L_2(u)$. Multiplying separately averaged likelihoods would draw two nuisances. For a fair bit read perfectly by both sensors, the observation $(1,1)$ has probability $1/2$ under the shared model and $1/4$ under separate draws. A persistent nuisance must be carried over time or marginalized as a whole path.

## M2

### Opportunities and clocks

An opportunity specifies which sensor could report, for what physical epoch, under which calibration and on what evidence root. A source record, its transformation and a proposal derived from either are dependent. Count a physical observation once. Choose a joint law if the same root supports multiple measured coordinates. The [evidence graph](../../runtime/source/ffbbp/evidence_graph.py) records dependencies. It cannot infer conditional independence from distinct names.

| Situation | Factor |
|---|---|
| Inactive or unavailable by design | One, provided availability is conditioned on or uninformative. |
| Active and empty | Probability of zero recorded marks under the active law. |
| Scheduled but missing | Sum or integral of the unreported outcomes, including the reporting process. |
| Censored | Total probability of all outcomes in the reported set. A two-plus atom includes every count at least two. |
| Unknown availability | Refuse in the finite demo. A different experiment would need a law for the unknown state. |
| Correction or withdrawal | Construct the updated experiment. Replace or remove the old contribution before inference. |

In the [finite demo](../../runtime/source/ffbbp/multisensor_group.py), each configured sensor supplies an explicit opportunity, event times increase strictly between epochs and clock uncertainty must be zero. All sensors at one epoch share the same state. The first epoch constructs the initial world and later epochs apply one physical transition apiece.

In the [finite clock solver](bounds.md#b4), $D$ is independent of the path, with a distribution over **whole** acquisition maps. Sensor assignments may correlate across scans. Each acquisition is no later than its recorded arrival and there is at most one scan per sensor per epoch. Equal physical times combine under a single state. Given the map and path, scan factors multiply. Arrival contributes no additional likelihood. If delay itself informs the state, this procedure needs a different model. A late observation can change the posterior for an earlier epoch. Replay the updated physical experiment.

## M3

### Fixed slots, the CLI experiment

[FiniteGroupFieldModel](../../runtime/source/ffbbp/multisensor_group.py) uses counting measure on field indices, slot states and canonical partitions. Given previous world $(f^-,x^-,g^-)$, draw $f$ from the field transition. For initialization use the field prior, absent slots and the empty partition. Set $r_i=w_i^\top F(f)$ and $\sigma(p,a)=pe^a/(1-p+pe^a)$, preserving endpoints 0 and 1.

- An absent slot is born with probability $\sigma(b_i,\gamma_b r_i)$ and draws its site from the birth row. Otherwise it stays absent.
- A live slot survives with probability $\sigma(s_i,\gamma_s r_i)$. Failure produces absence. On survival the row for site $y$ is proportional to

$$
M_{x_i^-,y}\exp\left(\gamma_m r_i\left(\frac{2y}{\max(1,n-1)}-1\right)
+\eta\sum_{j\ne i} [i\sim_{g^-}j][x^-_j=y]\right),
$$

where $n$ is the number of sites and $i\sim_g j$ means both lie in a common block. Normalize over all sites. A zero base probability remains zero. Slot draws are independent given the previous world and the new field. Conditional on the resulting site assignment and its live set $S$, draw an exclusive partition $g$ of **all** its members, with weights

$$
v(g)=\exp\left(
\rho\sum_{i<j\in S}[[i\sim_g j]=[i\sim_{g^-}j]]
+\xi\sum_{i<j\in S}[i\sim_g j][x_i=x_j]\right),\qquad
P(g)=\frac{v(g)}{\sum_{g'}v(g')}.
$$

Here $\sum_{i<j\in S}$ runs over unordered distinct pairs in $S$. The executable and [second generator](../../runtime/source/tools/independent_synth.py) count a previously absent pair as previously separate. The older inline comment about neutral newborns is inaccurate. For two births at different sites the grouping probability is $1/(1+e^\rho)$, approximately 0.3100 at the demo value $\rho=0.8$. Neutrality would give 0.5. [This comparison](check.py) makes the convention observable.

**Normalization and uniqueness.** For an empty set there is one empty partition. Induct on the sorted live labels. On adding the least label, either create a singleton or insert it into exactly one existing block. Removing it recovers a unique predecessor and insertion choice. Canonical ordering therefore counts every partition once. Each finite score has a positive exponential and the denominator is finite and positive in real arithmetic. The sum over partitions cancels first, then the normalized slot rows and finally the field row. This proves normalization of the whole finite kernel, including empty populations. Implementation resource and floating-point limits remain separate.

### Variable births and exclusive groups

[B016](../../runtime/source/ffbbp/variable_group.py) assigns a fresh birth ordinal to every new member. Let $S^-$ and $g^-$ denote previous live members and groups. Jointly draw survivors $S'\subseteq S^-$ and birth count $k$. With survival probabilities $s_i$ indexed by previous site and Poisson rate $\lambda$, the joint mass is proportional to

$$
\left(\prod_{i\in S'}s_i\prod_{i\in S^-\setminus S'}(1-s_i)\right)
e^{-\lambda}\frac{\lambda^k}{k!}
\exp\left(\beta\left[\binom{|S'|+k}{2}+\sum_{b\in g^-}\binom{|b\cap S'|}{2}\right]\right).
$$

Use the zero-rate point mass at $k=0$. Sum the weights over **all** survivor and birth pairs with $0\le k\le\min(k_{\max},N_{\max}-|S'|,N_{\mathrm{ever}}-n_{\mathrm{born}})$. Divide once by this sum. Normalizing births separately within each survival set generally changes the survival law. The caps define the model.

Restrict old blocks to survivors, drop empty blocks and add newborn singletons. Allocate the stay, split and merge probabilities to this base or uniformly across the respective [candidate sets](../../runtime/source/ffbbp/interacting_group.py). A missing move class transfers its entire probability to staying. This preserves a unit sum even for zero or one entity. A group partition is exclusive. A field response can involve several fields simultaneously.

Draw each categorical influence mode from its initial or survivor row and draw the field from its own prior or transition. Given these and the partition, the **joint** site law is proportional to the product of base motion or birth rows times

$$
\exp\left(\gamma\sum_i r_i\left(\frac{2x_i}{\max(1,n-1)}-1\right)
+\sum_{i<j} [x_i=x_j]\eta_{[i\sim_g j]}\right).
$$

Each $r_i$ is the field vector dotted with the mode vector. Normalize over site tuples, including the sole empty tuple. There is a positive term whenever each base row has support. Successive summation over sites, modes, partition events, population and field proves unit transition mass. Joint normalization is essential when sites interact.

[Continuous B017](../../runtime/source/ffbbp/continuous_influence.py) replaces categorical influences with two coordinates in $(0,1)$ on a fixed field basis. For coordinate $j$ the birth density is $\operatorname{Beta}(\alpha_j,\beta_j)$. For survivor value $w$, use $\operatorname{Beta}(\alpha_j+\kappa_jw,\beta_j+\kappa_j(1-w))$. The density is $u^{a-1}(1-u)^{b-1}/\mathrm B(a,b)$ against Lebesgue measure. Conditional draws factor by coordinate. Conditioning on motion and observations can couple them. The components need not sum to one. The [C06 finite q2 computation](../../runtime/source/ffbbp/w3_b017_c06_joint_q2.py) uses a discrete emitted-factor law and cannot by itself establish a continuous error bound.

## M4

### Observation measures

**Categorical count vectors.** In the demo each live slot misses with probability $1-p_i$, or produces one mark with probability $p_i$ and conditional probability $z_i$ of category 1. Apply the sensor's field shift $\sigma$ to the baseline mark probability. Independent Poisson clutter of rate $\lambda$ has mark probabilities $q_0,q_1$. With counting measure on count pairs, the likelihood for $(a,b)$ is the coefficient of $u^av^b$ in

$$
\exp\left(\lambda(q_0u+q_1v-1)\right)
\prod_i\left(1-p_i+p_i((1-z_i)u+z_iv)\right).
$$

The value at $(1,1)$ is one. An active empty scan has mass $e^{-\lambda}\prod_i(1-p_i)$. [I1](inference.md#i1) computes the same coefficient in two ways. A uniformly shuffled ordered list requires the [different factorial convention in B4](bounds.md#b4).

**U07 counts.** Under the [count model](../../runtime/source/ffbbp/u07_count_laws.py), the mean is exposure times cell measure times detection probability times $\exp(x_j+\text{offset})$. For mean $\mu$, use Poisson probabilities or the negative binomial mass

$$
p(n)=\frac{\Gamma(n+r)}{\Gamma(r)n!}
\left(\frac r{r+\mu}\right)^r\left(\frac{\mu}{r+\mu}\right)^n
$$

for dispersion $r>0$, with a point mass at zero when $\mu=0$. For a selected range $D$, reported range $B\subseteq D$ and reporting probability $r_n$ determined by zero versus positive count, the report and missing factors are respectively

$$
\frac{\sum_{n\in B}p(n)r_n}{\sum_{n\in D}p(n)},\qquad
\frac{\sum_{n\in D}p(n)(1-r_n)}{\sum_{n\in D}p(n)}.
$$

Require positive selection mass. Summing reports over a partition of $D$ and adding the missing factor gives one. For an exact total and mark counts $m_j$ summing to $n$, multiply by the multinomial mass $n!\prod_j(q_j^{m_j}/m_j!)$. Unavailable and withdrawn factors are one. Exposure zero can yield a genuine observed zero.

**U07 operators.** [OperatorFactor](../../runtime/source/ffbbp/u07_operator_laws.py) uses location $a+b^\top x+x^\top Qx$ with symmetric $Q$, positive scale $s$ and Student degrees of freedom $\nu>0$. For standardized residual $z$ the reading density against Lebesgue measure is

$$
f(y\mid x)=\frac{\Gamma((\nu+1)/2)}{s\sqrt{\nu\pi}\,\Gamma(\nu/2)}
(1+z^2/\nu)^{-(\nu+1)/2}.
$$

Divide the reading density or the probability of the reported interval by the selection probability. Multiply by the reporting probability. Scheduled missing uses its complement. In [U07 joint inference](../../runtime/source/ffbbp/u07_joint_reference.py) these count and operator factors share one positive-definite Gaussian prior, one to three axes, up to 16 distinct source factors. Condition on the latent vector before multiplying. The reference compares quadrature orders as a diagnostic. Agreement alone gives no certified remainder.

## M5

### N29, a specific two-epoch H/G/C/O experiment

[N29](../../runtime/source/ffbbp/n29_variable_hgco.py) reuses the [W3 physical law](../../runtime/source/ffbbp_research_reference/w3_joint_tiny.py). At times 100 and 101 a state consists of a two-bit live mask, field sign, grouping bit, two influence codes and nuisance sign. There are $2\cdot2(1+2\cdot3+2\cdot3^2)=100$ states. Grouping requires both slots. A live code selects a value in $\{1,0.75,1.75\}$ and an absent code is $-1$.

| Coordinate | Initial law | Transition |
|---|---|---|
| Field sign | Fair | Same sign with probability 0.8 |
| Nuisance sign | Positive with probability 0.6 | Redrawn with the same law, shared within epoch |
| Each live indicator | Probability 0.55 | Survival 0.8, birth 0.2 |
| Group given both live | Probability 0.30 | 0.80 if previously grouped, 0.25 if both were separate, otherwise 0.45 |
| Live code | Uniform on three codes | Birth uses uniform, survivor copies with probability 0.75 and otherwise redraws uniformly |

For each H or C opportunity, combine Poisson rates to $\lambda=\sum_o\lambda_o$. Use a disjoint observation space with atoms for missing, empty and overflow, plus a real line for a singleton mark. For reporting probabilities $r_0,r_+$, $p_0=e^{-\lambda}$ and Gaussian mark densities $\phi_o$, the scheduled law is

| Recorded outcome | Mass or density |
|---|---|
| Missing | $(1-r_0)p_0+(1-r_+)(1-p_0)$ |
| Empty | $r_0p_0$ |
| Singleton of origin $o$ at $y$ | $r_+p_0\lambda_o\phi_o(y)$ |
| Two or more, censored | $r_+(1-(1+\lambda)p_0)$ |

Integrating all singleton densities gives $r_+p_0\lambda$, making the total one. H has clutter and one component per live slot, with reporting pair $(0.85,0.90)$. C uses a single exposure-scaled rate from the [W4 intensity function](../../runtime/source/ffbbp_research_reference/w4_count_family.py) with field input $[F=+1]$ and the same nuisance. C uses reporting pair $(0.80,0.90)$. The exact Gaussian offsets and scales are in `H_parts` and `C_factor` of N29. The installed [count transformation](../../verification/dev61/tails.py) changes the evaluation of tiny probabilities as described in [B6](bounds.md#b6). Validator limits on input magnitudes are computational admission limits. They do not truncate the generative Gaussian density.

For O, sensor A is active at epoch 1. B is unavailable, missing, or active with the [specified dropout law](../../runtime/source/ffbbp_research_reference/w4_operator_family.py). For the selected rows of $H$, operator prior $V\sim N(m,C)$, state offset $d$ and noise independent of the prior with covariance $R=\operatorname{diag}(v)+c\mathbf1\mathbf1^\top$, set $S=HCH^\top+R$. Multiply B's status mass by the normal density $N(y;Hm+d,S)$. Conditioning on a given terminal field and nuisance gives

$$
m'=m+CH^\top S^{-1}(y-Hm-d),\qquad
C'=C-CH^\top S^{-1}HC.
$$

The shared noise component remains inside $R$. Unavailable B has no status factor. O supplies neither a second prior for the field nor a new physical transition.

For states $s,t$ and paired H origin labels $a,b$, enumerate

$$
w(s,t,a,b)=\pi(s)H_0(s,a)C_0(s)K(s,t)H_1(t,b)C_1(t)O_1(t).
$$

Each H and C term groups both sensors at that epoch. Normalize over all four indices. The complete posterior is a mixture over the resulting paths with the conditional operator law above. If terminal component weights are $p_i$, the unconditional mean is $\bar m=\sum_i p_i m'_i$ and covariance is $\sum_i p_i(C'_i+m'_i (m'_i)^\top)-\bar m\bar m^\top$. Dropping variation between components understates uncertainty. See [I6](inference.md#i6) for the revision and replay contract.
