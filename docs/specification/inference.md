# Inference, projection and replay

[Specification](README.md) · [Models](model.md) · [Certificates](bounds.md)

## I1

### Finite filtering

For an admitted Markov state and an epoch factor $L_t(x)$, let $\alpha_t$ denote the normalized filter, $p_t$ the prediction and $z_t$ the incremental evidence. Initialize $p_0=\pi_0$. An implementation may generate this prior by applying its initialization kernel to a unit sentinel state. For $t>0$,

$$
p_t(x)=\sum_s\alpha_{t-1}(s)K_t(x\mid s),\qquad
z_t=\sum_x p_t(x)L_t(x),\qquad
\alpha_t(x)=p_t(x)L_t(x)/z_t.
$$

The latter two equations apply also at $t=0$. They give the conditional law by [M1](model.md#m1). Induction gives $Z_{0:T}=\prod_{t=0}^T z_t$. For an origin-specific joint quantity, carry the relevant labels through the update before summing. A filtered state table is insufficient to reconstruct arbitrary cross-time statistics.

[ExactGroupFieldFilter](../../runtime/source/ffbbp/multisensor_group.py) implements the following operation order for the categorical demo.

1. Return a unit increment for an identical retried epoch and reject a changed prior epoch pending replay. For a new epoch reconstruct the [evidence graph](../../runtime/source/ffbbp/evidence_graph.py), then check chronology, source identities and the complete opportunity bundle.
2. Accumulate predictions by full world key, charging each enumerated transition. There is one prediction per physical epoch regardless of sensor count.
3. For each active opportunity compute [M4](model.md#m4) at the observed count vector. Algorithm A enumerates products of miss, mark 0 and mark 1 for every live slot, then fills both residual counts with Poisson clutter. Algorithm B convolves the three-term polynomials, discards powers above the observed counts and takes the same residual convolution. The discarded coefficients can never contribute because all subsequent exponents are nonnegative.
4. Multiply the sensor terms conditionally. If the optional finite shared nuisance profile is supplied, average the product with the declared weights. Compute $z_t$, check positivity and finiteness, normalize and update the factor history. The update restores the saved state if an exception occurs.
5. For a requested event, sum probabilities of matching world keys. For a pair of slots, distinguish the joint probability of existence and co-membership from the ratio conditional on both existing. If the denominator is zero the latter is undefined.

This is exhaustive finite combinatorics in binary64. The result labels `FINITE_JOINT_ENUMERATION_BINARY64` and `NOT_INTERVAL_CERTIFIED` describe the representation and precision separately. [Two implementations and an example](../../runtime/source/tests/test_multisensor_group_extension.py) check finite cases. See [check.py](check.py) for the two-birth convention and a distinct coefficient calculation.

## I2

### Sequential Monte Carlo

A proposal must cover every positive target branch. At a fixed parent, for state and event $z$ generated under proposal $q$, use incremental weight

$$
w(z)=L_t(z)\frac{dK_t}{dq}(z).
$$

For parent resampling proportional to the previous normalized weights this is the entire incremental correction. A different parent proposal also needs its own ratio. Without resampling, multiply by the old weight. Conditional expectation against any bounded test function $h$ gives the target unnormalized integral $\int hL_t\,dK_t$. Correct weighting alone neither controls finite-sample error nor ensures that a rare branch is sampled.

**Variable group transition.** [The B016 sampler](../../runtime/source/ffbbp/variable_group_smc.py) draws field and population from [M3](model.md#m3). For group-event probabilities $p_e$ and positive boosts $b_e$, sample with $q_e=p_e b_e/\sum_jp_jb_j$ and correct by $\sum_jp_jb_j/b_e$. Draw influence modes. For the site tuple, propose from the independent base rows and accept with probability $\exp(V-M)$ where $V$ is the interaction exponent and

$$
M=\sum_i|\gamma r_i|+\max(0,\eta_0,\eta_1)\binom{|S|}{2}.
$$

The accepted density is proportional to base mass times $e^V$. For a given conditioning state, the first accepted proposal has that law conditional on success within the draw budget. Record exhausted runs. Conditioning an entire experiment on completion can bias parent frequencies.

**Multiple candidates.** [The temporal sampler](../../runtime/source/ffbbp/advance_dynamic.py) draws $k$ candidates from the unmodified transition and scores each with its predictive likelihood $L_i$. Its graph option uses logits $0.85\log L_i+0.28g_i$, where $g_i$ summarizes messages for a proposed history. It mixes the softmax with 5% uniform probability. For sampled index $J$ with probabilities $q_i$,

$$
\mathbb E\left[\left.\frac{L_Jh(z_J)}{kq_J}\right|z_1,\ldots,z_k\right]
=\frac1k\sum_i L_i h(z_i).
$$

Keep duplicate candidate indices. No graph score enters $L$. Averaging over the transition draws recovers the desired update. An optional independence Metropolis move at the fixed parent redraws from the transition and accepts with $\min(1,L'/L)$ for a positive current likelihood. The two directions have the same transition product times $\min(L,L')$, so the move preserves the conditional target. Keep the pre-move weights.

Normalize particle weights with a common log shift. With resampling at every step the log evidence estimate accumulates the log of the mean increment. Effective sample size $1/\sum_i\bar w_i^2$ measures weight concentration, without establishing accuracy or genealogical diversity. A zero particle total can arise even when the exact evidence is positive.

## I3

### Smoothing

For a Markov model with observations depending only on the current state, let $K_{t+1}(s',e\mid s)$ include an effective transition event $e$. Bayes' formula at a next state with positive predictive mass gives

$$
B_t(s,e\mid s')=
\frac{\alpha_t(s)K_{t+1}(s',e\mid s)}
{\sum_{u,a}\alpha_t(u)K_{t+1}(s',a\mid u)}.
$$

Future observations cancel from this conditional upon fixing $s'$. Start with $\gamma_T=\alpha_T$, then sum $\gamma_{t+1}(s')B_t(s,e\mid s')$ over $s'$ for the smoothed state and event joint. Summing over $e$ gives $\gamma_t$. A path-dependent observation process requires sufficient augmentation before this cancellation is valid.

[Interacting group smoothing](../../runtime/source/ffbbp/interacting_group_smoothing.py) distinguishes following sampled ancestors from applying this recursion on the retained particle cloud. [The bounded backward evaluator](../../runtime/source/ffbbp/interacting_group_backward.py) recomputes the finite transition including its population and site normalizers. Reweighting a cloud cannot restore support that it never sampled. A missing denominator is a failed calculation. A lagged smoothing horizon, a revision window and a full finite-history bound have different meanings. [B3](bounds.md#b3) and [B4](bounds.md#b4) retain the entire supplied target graph for interval messages.

## I4

### Conditional Poisson multi-Bernoulli mixture

Fix the field and nuisance history. Assume independent Poisson births on trajectory space, independent Markov motion and survival given the shared history, independent target emissions and Poisson clutter. Use an undetected Poisson point process (PPP) with intensity $\mu$ over living trajectories and a mixture of independent Bernoulli tracks conditional on each global hypothesis. Prediction thins the undetected intensity by survival, pushes it through motion and adds the birth intensity. Detected trajectory components may retain a terminated branch. A terminated trajectory produces no new returns.

The [Gaussian cluster law](../../runtime/source/ffbbp/gaussian_multireturn_reference.py) uses a product across active sensor opportunities of finite point-pattern measures with integration $\sum_{n\ge0}(1/n!)\int dy_1\cdots dy_n$ on symmetric densities. A live target emits independent Poisson clusters with fixed rates $\lambda_s$ and Gaussian densities $f_s(y\mid x)$ given its trajectory. The mass of a miss and the density for a nonempty block $B$ of indexed returns are

$$
q_0=\exp(-\sum_s\lambda_s),\qquad
\psi_B(x)=q_0\prod_{(s,y)\in B}\lambda_s f_s(y\mid x).
$$

The factorial in the measure cancels the exponential series for each sensor. This convention permits several returns from one sensor per object. For a terminated track set $q_0(x)=1$ and $\psi_B(x)=0$. A single-return detector would have different block support and miss probabilities.

[GaussianClusterPMBM](../../runtime/source/ffbbp/gaussian_multireturn_pmbm.py) enumerates legal partitions of the returns.

- An old Bernoulli track of existence $r$ with trajectory law $p$ has miss weight $1-r+r\int q_0\,dp$. Its updated existence is $r\int q_0\,dp$ divided by that weight. Reweight existing trajectories by $q_0$. A nonempty assignment $B$ has weight $r\int\psi_B\,dp$, unit existence and conditional density proportional to $\psi_B\,dp$.
- Thin the undetected PPP to $q_0\mu$. A previously undetected target assigned a nonempty block has weight $\int\psi_B\,d\mu$, unit conditional existence and law proportional to $\psi_B\,d\mu$. For Gaussian components, condition the same trajectory successively on all marks of the block.
- A clutter singleton contributes its sensor's intensity $\kappa_s(y)$. Assign disjoint blocks to old tracks, then branch on the first remaining mark as clutter or part of each possible new block containing it. Recursion gives every unlabelled new-block partition once.
- Multiply the prior hypothesis weight by the local factors and sum all branches. For evidence also multiply by the void factor

$$
\exp\left(-\sum_s\int\kappa_s(y)\,dy-\int(1-q_0)\,d\mu\right).
$$

The second term is the mean number of previously undetected trajectories with positive returns. Independent Poisson marking separates the zero-return component. For a fixed assignment the remaining likelihood factors separate by track, so the detected part is a product of Bernoulli updates. Summing those products gives the mixture. This argument depends on the specified conditional independence. General interacting G dynamics can invalidate it.

The cluster implementation is bounded to four epochs, six marks overall and six opportunities per epoch. If hypotheses are pruned, the predictive evidence is computed before that pruning on the currently represented prior. A discarded fraction is a local quantity. To marginalize an uncertain discrete nuisance history, weight its conditional posterior by prior history mass times conditional evidence and renormalize across histories. See the [nuisance reference](../../runtime/source/ffbbp/temporal_sensor_nuisance.py).

## I5

### Shared physical state and Gaussian fields

In [U05](../../runtime/source/ffbbp/u05_joint.py), define $v$ from the first field coordinate, live count, $\sum_{b\in G}(|b|-1)$ and the sum of all live response amplitudes. Active C has Poisson mean $\text{exposure}\,\lambda_0 e^{a^\top v}$ and active O has scalar normal mean $b_0+b^\top v$ and supplied variance. The H law uses categorical counts. The conditionally independent product uses one common world.

[The temporal extension](../../runtime/source/ffbbp/advance_dynamic.py) adds a zero-mean Gaussian process (GP) to the O mean, with input $(t,x)$ in seconds and metres. For a proposed path $x$ here denotes the mean live site, set to zero for an empty population. At active O observations only, subtract the U05 means to form residual vector $r$. For positive scales and independent noise variances $s_i^2$,

$$
K_{ij}=v_f\exp\left[-\frac12\left(\frac{(t_i-t_j)^2}{\ell_t^2}
+\frac{(x_i-x_j)^2}{\ell_x^2}\right)\right],\qquad
C=K+\operatorname{diag}(s_i^2).
$$

For scaled inputs $u$, the kernel is a positive diagonal rescaling of $e^{u_i^\top u_j}$. Each partial sum of its power series is a sum of Gram matrices of tensor powers. The limit is positive semidefinite. Positive diagonal noise makes $C$ positive definite. With $C=LL^\top$, the conditional log marginal likelihood and posterior at queries are

$$
\log p(r)=-\tfrac12\|L^{-1}r\|^2-\sum_i\log L_{ii}-\tfrac n2\log(2\pi),
\qquad
m_*=K_{*X}C^{-1}r,\quad
V_*=K_{**}-K_{*X}C^{-1}K_{X*}.
$$

The first expression follows by whitening the residual and including the determinant. Completing the square gives the latter two. Sequential innovation densities multiply to this same joint density. Integrate the GP once per history. Mix the resulting means and covariances by total covariance as in [M5](model.md#m5). A persistent GP cannot be redrawn independently at each epoch.

The [U06 reference](../../runtime/source/ffbbp/u06_exact_gp_contract.py) supports two spatial coordinates, a constant prior mean, positive noise and synthetic training data only. It centers the observations, solves by Cholesky and restores the mean for predictions. It refuses failed conditioning or invalid numerical projections. These are fixed-parameter likelihoods. They establish neither optimized hyperparameters nor a variational learning result. See the [temporal comparison and adverse results](../../runtime/docs/dynamic.md).

### Variational alternative

A distinct design would choose an approximating path density $q$ and an unnormalized joint density $p_\theta(x,y)$ with the same base measure and finite positive evidence $Z_\theta(y)$. If $q$ is absolutely continuous with respect to the posterior and the expectations exist, substitution of $p_\theta(x\mid y)=p_\theta(x,y)/Z_\theta(y)$ gives

$$
\log Z_\theta(y)=
\mathbb E_q[\log p_\theta(X,y)-\log q(X)]
+D_{\mathrm{KL}}(q\,\Vert\,p_\theta(\cdot\mid y)).
$$

The first term is a lower bound. Equality requires the posterior itself almost everywhere. Alternating optimization of this term over $q$ and $\theta$ can improve the bound without guaranteeing the same improvement in exact evidence. This identity states what an alternative would need to report. It is separate from the implemented fixed-parameter GP calculation.

## I6

### Full posterior and versioned replay

[The N30 journal](../../runtime/source/ffbbp/n30_durable_replay.py) owns versioned commits for the [N29 law](model.md#m5). The [installed DEV61 interface](../../verification/dev61/runtime/ffbbp/dev61_posterior.py) checks more than marginal projections.

1. Obtain the current token from the trusted caller. Reconstruct the admitted case from the baseline and ordered changes, including lineage, revisions and head. An update to a slot replaces the former reading. Recompute the complete two-epoch law.
2. Compare support and every positive path probability with the reference, using relative tolerance $10^{-12}$. Rows index initial state and paired origins. Columns index terminal state and paired origins. Check unit total and all four field and nuisance conditional Gaussian components against the precision-form calculations. Moment comparisons also use absolute tolerance. These tolerances are comparison thresholds.
3. For `commit_posterior`, N30 recomputes and compares the prepared work inside the transaction. A repeated commit checks the stored receipt. Reconstruct and check the committed result. `replay_posterior` requires a committed generation and performs no commit.
4. For `replay_archived`, require the current token **and** a strictly earlier pinned token. Check the earlier prefix and its committed receipt under one database snapshot, recompute its law and compare receipt contents. Never substitute an obsolete head for the current one. `verify_posterior` compares submitted coordinates with the recomputation.

A balanced $2\times2$ perturbation with signs $(+,-,-,+)$ can change positive path probabilities while leaving every row and column sum unchanged. [The mutation test](../../verification/dev61/tests/test_posterior.py) checks this failure of marginal-only review. Recalculation with external pins still needs trustworthy pin custody.

[Governed work](../../runtime/source/ffbbp/n31_governed_worker.py), [OS worker execution](../../runtime/source/ffbbp/n32_os_worker.py), [broker dispatch](../../runtime/source/ffbbp/n33_broker_boundary.py) and [atomic retention](../../runtime/source/ffbbp/n34_atomic_commit.py) are separate paths. They bind calculations to source and work identities under their individual assumptions. A process, receipt, serialized result or signed copy adds no likelihood to M1. Independent source authority and off-host custody require separate evidence.
