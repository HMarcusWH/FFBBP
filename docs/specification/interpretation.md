# What the experiment can distinguish

[Specification](README.md) · [Experiment](model.md#m1) · [Finite checks](proof-map.md)

## Identification

Fix a design $d$ including acquisition, masks, selection and any authorized interventions. Write $\theta\sim_d\theta'$ when the observable laws agree for every allowed history length and every measurable observation event. A functional $g$ is identified under this design if and only if

$$
\forall\theta,\theta',\qquad \theta\sim_d\theta'\Longrightarrow g(\theta)=g(\theta').
$$

Necessity follows because one observable law cannot determine two different values. Conversely, assign to each attainable law the value of $g$ on any representative. The implication makes this choice well-defined. This gives a set-theoretic factorization. It gives no estimator, measurability proof for that factorization, finite-data accuracy or robustness bound. If a symmetry preserves the law, invariance under that symmetry is necessary. It is sufficient only with an additional argument that the invariant also agrees on any larger equivalence classes.

For equal laws with common dominating measure, equal densities hold almost everywhere. At positive common likelihood and positive prior masses, posterior odds between those alternatives equal prior odds. The [N27 synthetic bank](../../runtime/source/ffbbp/n27_mechanism_bank.py) deliberately includes a field and a sensor-side explanation with identical observable parameters. Report equivalence and abstain on causal attribution.

### A persistence counterexample

[The S7 witness](../../runtime/source/ffbbp/e7_s7_causal_counterexample.py) uses a fair hidden Markov bit $U_t$ that stays unchanged with probability $4/5$. Let $b(0)=1/4$ and $b(1)=3/4$.

- **World A.** The two physical bits both equal $U_t$. Independent sensors return ones with probability $b(U_t)$ conditional on this bit.
- **World B.** The physical bits are fresh independent fair draws, independent of the hidden process. Sensor $i$ returns one with probability $b(U_t)+(2X_{it}-1)/8$. The hidden process now affects the sensor.

In B, marginalizing each physical bit separately gives the same conditionally independent emissions as A. The hidden path laws also agree. Therefore the observable processes match at every finite horizon for each externally fixed sequence of availability masks. Yet the simultaneous physical agreement probabilities are $1$ and $1/2$, and the physical single-bit persistence probabilities are $4/5$ and $1/2$.

Now add independent probe noise, with $P(Z_i=1\mid X_i)=b(X_i)$. When only the two probes are active, both reading zero has probability $((3/4)^2+(1/4)^2)/2=5/16$ in A and $1/4$ in B. The event gap is $1/16$. With both original sensors and both probes active, summation over the full one-epoch alphabet gives TV $3/16$. A derived copy of the original readings would not implement this intervention.

[The rational automaton](../../runtime/source/ffbbp/e7_s7_automaton.py) compares a pair of finite hidden Markov models on the same measurement alphabet. Start from the signed row $(\pi_A,-\pi_B)$. For symbol $y$ right-multiply by a block diagonal matrix with blocks $D_yK$, where $D_y$ is the diagonal of emission probabilities. The row sum after a word equals the difference of its probabilities because $K\mathbf1=\mathbf1$. Extend a rational basis of reachable rows and close it under all symbols. If every basis row sums to zero, linearity gives equality for **all** finite words. A nonzero sum gives an explicit witness. Budget exhaustion before closure leaves the question open.

## Reduction and interventions

Suppose a finite state model emits a symbol and then transitions, independently conditional on current state and action. Let $r$ map states to blocks. For every admitted action $a$ and each $x,x'$ with $r(x)=r(x')$, require

$$
\forall y,\quad O^a_x(y)=O^a_{x'}(y),\qquad
\forall b,\quad \sum_{z:r(z)=b}K^a(x,z)=\sum_{z:r(z)=b}K^a(x',z).
$$

Define reduced emissions and transition rows by these common values and push the initial distribution through $r$. This preserves the joint law of every finite block and symbol trace. For the induction step, multiply the mass of each previous trace by its common emission probability and next-block probability. Summing over the prior fibre gives exactly the reduced recursion. The same proof allows a policy depending only on the preserved history. For a dependent emission and transition, equality of the joint symbol and next-block kernel is required. Separate marginals can miss reversed correlations.

[`check_quotient`](../../runtime/source/ffbbp/finite_quotient.py) compares finite observations and summed transition rows exactly. The [corrected implementation](../../verification/maintenance/patches/quotient.patch) treats omitted atoms as zero and refuses distinct block labels that would collide as string keys. Its intervention argument replaces the transition while keeping the observation table fixed. For a changed measurement law repeat the comparison with the changed observation table. A baseline quotient alone cannot justify a field removal, a new motion rule, regrouping or a change in sensing.

For example, collapse $A,B$ to block 0 and keep $C$ in block 1. Identical emissions in the first block and identity dynamics allow this collapse. A new action mapping $A$ to itself and $B$ to $C$ breaks the equality of next-block rows. An action that changes just the emission at $B$ breaks observation equality. [The executable check](check.py) exercises both. Neither test establishes that a physical intervention is feasible or causally identified.

## Decisions and computation

For any two laws and a possibly randomized decision with acceptance probability $h(y)\in[0,1]$, the TV event bound gives $Ph\le Qh+d_{\mathrm{TV}}(P,Q)$. Thus an upper bound on TV gives an upper bound on sensitivity at a specified false-positive rate. A single observed event gap supplies a **lower** bound on TV. Reversing this direction would give an unjustified limitation. If the laws agree and the estimands differ by $\Delta$, the triangle inequality gives worst-case expected absolute error at least $|\Delta|/2$ for every estimator. A randomized rule using the same independent random seed law under both hypotheses has the same limitation.

[The work allocator](../../runtime/source/ffbbp/dev59_budget.py) considers a fixed set of queries with nonnegative widths and explicit costs. It uses pre-evaluation envelopes to select an eligible cell per query. In `width_per_cost` mode it then chooses the query maximizing weighted current posterior width divided by that cell's cost. For each attempt it charges the cost, checks the binding and returned value against the designated enclosure, updates accepted bounds or records a refusal. By induction the budget is respected because only affordable cells are eligible. Prior valid certificates survive a failed attempt. This argument assumes the callback reports the intended target and true values. It cannot certify those premises or optimal allocation of work.

A [resource grant](../../runtime/source/ffbbp/work_control.py) controls an execution. It changes neither the observations nor the normalization in M1. Logical evaluation counts cannot certify wall time, process memory, independent custody or physical calibration. The [study agreements and open gates](../../verification/dev60/science/README.md) identify where prospective evidence is still required.

## Disclosure depends on the output

A proposal may preserve the Bayesian target yet reveal information through its result. For prototypes $(-2,0)$ and $(2,0)$, the difference between squared distances from $(x,y)$ to the first and second is $(x+2)^2-(x-2)^2=8x$. The closest index therefore discloses the sign of a nonzero first coordinate in this idealized experiment. [The finite tests](../../runtime/tests/test_privacy.py) cover specific inputs. This calculation says nothing about reconstructing arbitrary feature vectors.

The [separate capped count experiment](../../runtime/docs/privacy.md) assumes one stable Boolean per entity. Adding or removing one entity must leave every other Boolean unchanged. For cap $M\ge1$, let $t$ be the capped sum. The integer noise mass $2^{-|z|}/3$ sums to one. Clamping $t+z$ to $[0,M]$ gives each output $j$ mass $2^{-|j-t|}/3$, doubled at either endpoint by the geometric tails. Neighbouring counts differ by at most one, so each output likelihood ratio lies in $[1/2,2]$ by the reverse triangle inequality. This proves an event bound with $\epsilon=\log 2$ for a single ideal count release under the stated adjacency and unbiased sampling. An output computed from many linked posterior coordinates need not have that sensitivity. The bound excludes the shortlist, metadata and the rest of the system.
