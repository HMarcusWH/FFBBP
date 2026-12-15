# DEV59 — Finite inference mathematics

DEV59 adds constructive Lean results for the two remaining DEV54 transport formulas: the **sharp Dobrushin transition coefficient** and the **perturbed-likelihood normalization bound**. It then composes transitions, likelihood updates, approximation-only pruning, representation changes, missing observations and outward error enclosures in arbitrary finite operation sequences.

The sources are a **review edition**, assembled outside the accepted `FFBBP` library. The [edition record](DEV59_EDITION.md), [native receipt](evidence/DEV59_MATHEMATICS.json) and [complete native archive](evidence/DEV59_MATHEMATICS.zip) give the executed evidence. The [implementation crosswalk](DEV59_CORRESPONDENCE.md) distinguishes these statements from the Python implementation and the model-specific numerical enclosures.

## Representation and scope

A `FiniteLaw.Law X` contains an actual finite list of labelled nonnegative integer weights and a proof that their total is positive. Probabilities are normalized by that total. Rational comparison uses the existing `Ratio`, whose denominator is intrinsically positive, and `RatioLE`/`RatioEq`, which compare cross-products. No reduced-fraction or quotient equality is required.

Any finite nonnegative rational weights or likelihoods can be represented at a common integer scale. The normalization statement uses distinct coordinates and equal prior mass `D`; an error allowance is `t/D`. Clearing the denominators of both priors and the error allowance realizes that representation. Likelihoods use a separate common scale, which cancels from the bound. The executable [common-scale witness](diagnostics/dev59_math_correspondence.py) checks this correspondence for each retained likelihood case; it is not a formal proof of Python's rational parser or scaling algorithm.

The channel results allow different input and output types. The composition theorem uses one label type but permits arbitrary finite supports within it, including changes in support cardinality. These are finite laws and current-marginal bounds. No result identifies a continuous distribution with its atomic quadrature nodes, establishes a full path-law TV guarantee or claims an infinite-horizon limit.

## W02 — Dobrushin contraction

[Dev59Contraction.lean.in](diagnostics/Dev59Contraction.lean.in) defines `coefficient K ks` as the finite maximum of the **actual** row total variations:

\[
\alpha(K;S)=\max_{x,y\in S}\operatorname{TV}(K(x),K(y)).
\]

`rowLECoefficient`, `coefficientLeast` and `coefficientLEOne` establish the maximum's bounding and least-upper-bound properties and its upper bound of one. `identicalRowsZero` proves that pairwise agreeing row laws give coefficient zero.

`dobrushin` proves, for a distinct finite set covering both input laws,

\[
\operatorname{TV}(PK,QK)\le\alpha(K;S)\operatorname{TV}(P,Q).
\]

The argument is constructive. For any output event, its row probabilities have oscillation at most the row-TV diameter. A finite minimum shifts that score to a nonnegative range. The balanced positive and negative prior excesses then give the range-weighted expectation bound. Existing canonical-channel agreement and the event characterization of TV transfer the result to the actual output laws.

`pointChannelAgreement` proves that a point input selects its actual kernel row. `coefficientNecessary` then proves that **every contraction factor valid on the declared input set dominates the computed row diameter**. Together with `dobrushin`, this establishes optimality of the coefficient on that set. The zero-coefficient and zero-prior-distance cases require no division by either quantity.

`perturbedTransition` combines this contraction with DEV58's weighted kernel perturbation theorem. If the current approximate law is `Q`, and the pointwise row allowances are valid, it proves

\[
\operatorname{TV}(PK,QR)
\le\min\!\left(1,\alpha(K;S)d+
\mathbb E_Q[\operatorname{TV}(K(X),R(X))]\right).
\]

The formal statement allows upper allowances on each row TV. It uses actual approximate weights, including zero weights, and retains the common positive row-mass premise used by the existing weighted perturbation representation. The theorem does not validate an external kernel parser or prove that a supplied matrix encloses transitions of a separately specified continuous model.

Exact Lean witnesses cover identical rows, identity rows and a two-state kernel with coefficient `3/5`; point inputs attain the latter. These closed witnesses supplement the arbitrary-law proofs.

## W03 — Likelihood normalization

[Dev59Normalization.lean.in](diagnostics/Dev59Normalization.lean.in) treats actual nonnegative likelihoods `f` and `g`, with supplied pointwise target enclosures

\[
l_i\le f_i\le u_i.
\]

Let `P,Q` be normalized finite priors, with `TV(P,Q) ≤ d`. Define

\[
M=\max_i u_i,\qquad V=\mathbb E_Q g>0,
\]

\[
z_- = \max\!\left(\min_i l_i,
\mathbb E_Ql-(\max_i l_i-\min_i l_i)d\right),
\]

\[
z_+ = \min\!\left(\max_i u_i,
\mathbb E_Qu+(\max_i u_i-\min_i u_i)d\right),
\]

\[
a_+=\sum_iQ_i(u_i-g_i)_+,
\qquad a_-=\sum_iQ_i(g_i-l_i)_+.
\]

`floorBound` and `ceilingBound` prove that the actual target evidence `U = E_P f` satisfies `z_- ≤ U ≤ z_+`. The lower/upper extrema in their natural-number statements can be any valid bounds; choosing the finite endpoint minima and maxima gives the displayed formula.

`likelihoodSurplus` proves both signed unnormalized excess bounds. At a common integer scale, its pointwise building blocks are

\[
(p_i f_i-q_i g_i)_+
\le M(p_i-q_i)_+ + q_i(u_i-g_i)_+,
\]

\[
(q_i g_i-p_i f_i)_+
\le M(q_i-p_i)_+ + q_i(g_i-l_i)_+.
\]

The prior excesses have equal total mass. Their allowance and the likelihood mismatch therefore give the common numerator `Md + max(a_+,a_-)`.

`normalizationBound` proves the normalization step itself. For arbitrary nonnegative finite measures `μ,ν` with **unequal positive totals** `U,V`, if their two signed raw surpluses are bounded by `D`, then

\[
\operatorname{TV}(\mu/U,\nu/V)\le D/\max(U,V).
\]

The proof uses the larger total in each of the two order cases. This is the max-normalizer/overlap estimate, so replacing it by a minimum normalizer or paying a second independent normalization cost is unnecessary.

`normalizationWithFloor` replaces the unknown `U` by its sound lower floor and clips at one. Finally, `likelihoodTransport` assembles the actual prior, raw surplus and normalization results into

\[
\boxed{\operatorname{TV}(P^f,Q^g)
\le\min\!\left(1,
\frac{Md+\max(a_+,a_-)}{\max(z_-,V)}\right).}
\]

A positive `z_-` remains an explicit certificate obligation, as do the actual likelihood enclosures and positive approximate evidence. Failure to establish the floor does not prove that the true evidence is zero. No theorem assumes that a Bayesian update contracts TV. A compiled witness retains an update that changes TV from `1/1000` to `1/2`.

## W04 — Arbitrary finite operation sequences

[Dev59Composition.lean.in](diagnostics/Dev59Composition.lean.in) defines a state from the target law, approximate law and error allowance. `Sound` is their TV invariant. The typed `Step` relation has these supported constructors:

| Operation | Mathematical change | Required premises |
| --- | --- | --- |
| `transition` | Apply actual target and approximate kernels; update the clipped Dobrushin budget | Finite covering input set, positive common row scale and valid row-TV allowances |
| `likelihood` | Multiply and normalize actual target and approximate likelihood weights | Balanced common prior representation, pointwise likelihood enclosures, positive evidences and lower floor |
| `prune` | Keep the target fixed; condition only the approximation on the retained event | Positive retained approximate mass; pay the discarded approximate mass |
| `enclose` | Leave both laws fixed and enlarge the allowance | The next allowance is at least the preceding allowance |
| `represent` | Replace weighted representations by agreeing laws | `LawAgree` for both representations |
| `missing` | Leave the complete state fixed | No artificial likelihood or observation is introduced |

`stepSound` derives the invariant separately for every constructor. None of those constructors takes the desired posterior TV conclusion as its premise. `Run` is an actual finite sequence of these operations. `historySound` proves the invariant for **every finite run length**, by induction; `historyEvents` derives the two event inequalities at the resulting marginal. These are equivalent to clipping the interval around `Q(A)` to `[0,1]`.

Three initializers are supplied: identical exact priors with allowance zero; arbitrary priors with allowance one; and `rectangleInitialization`, which derives a conservative normalized rectangle allowance from actual lower and upper raw-weight bounds. The latter does not claim DEV54's exhaustive tight-TV allocator. A tighter initialization may enter `historySound` only with its own sound initial TV premise.

The mathematical result has no arithmetic bit cap. The executable implementation bounds state counts, history length and rational representation sizes; refusal or resource exhaustion is not a mathematical counterexample and must not be reported as a successful computation. The monotone `enclose` operation is the formal interface for the implementation's outward TV rounding; equivalence of the concrete division/rounding code remains a separate implementation obligation.

## Evidence and retained boundaries

The new sources have **89 named declarations: 67 theorems, 19 definitions and three types**. The declarations include the constructive arithmetic helpers needed to avoid additional trust dependencies. The complete native audit includes generated constants as well as named declarations. See the [edition record](DEV59_EDITION.md) for all counts, frozen source identities and reproduction commands.

The [exact semantic campaign](evidence/DEV59_CORRESPONDENCE.json) records 4,096 square-kernel cases, 256 rectangular-kernel cases, 3,159 likelihood targets with integer-scale witnesses, 81 intended missing-floor refusals, 2,240 outward-rounding cases and three extreme/common-scale checks. The shared three-epoch fixture adds 128 concrete target histories, 896 intermediate marginal checks and 768 event projections. These finite observations are reported as differential evidence, never as the general Lean proof or as formal Python equivalence.

Unchanged obligations include upstream enclosure provenance outside explicitly checked models, the tight rectangle allocator's implementation proof, a general Bernstein/numerical-library verification, joint path-law guarantees, independent statement review and independent scientific or release acceptance. The accepted strict edition and the release disposition remain unchanged.
