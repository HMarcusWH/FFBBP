# DEV60 finite joint smoothing

A trajectory law can differ completely from another law even when every one-time marginal agrees. Give equal weight to the binary paths 00 and 11 in one model, and to 01 and 10 in the other. Both coordinates are fair in each model and the trajectory total variation distance is one. Likewise, dropping a branch with probability 1/100 at one epoch can omit 100/101 of the smoothed target when a later observation favours that branch by 9,900 to one. Both cases are executable regression tests.

## Contract

Use `from ffbbp.dev60_joint import joint_history_inference` in the staged DEV60 package and call `joint_history_inference(payload, beam_width=64)`. The [implementation](dev60/runtime/ffbbp/dev60_joint.py) accepts the DEV59 history schema. In the alternate `FFBBP_DEV60_INTERVAL_HISTORY_V1` schema, replace each transition's `target_kernel` with entrywise `target_lower` and `target_upper` matrices. Each box must contain a stochastic row for every source state. The approximation still supplies a stochastic `approximate_kernel`. A null transition preserves the state. A missing observation contributes a factor of one. Use rational strings or integers.

The caller supplies a finite state representation and sound bounds on every factor. Labels must distinguish any origins, common nuisance variables or other information needed for the law. Cardinalities alone cannot recover that information. The reported bounds are conditional on this contract. For each epoch the approximation applies the observation, then the optional mask, then selects the largest remaining path weights with ties resolved by index sequence. The retained paths are renormalized. The first selection occurs after the first observation, or at initialization for a history without epochs.

## Derivation

For a path $x$, multiply lower and upper nonnegative prior, transition and observation factors to obtain $l_x$ and $h_x$. Any admissible unnormalized weight $w_x$ satisfies $l_x \le w_x \le h_x$. Write $L_A = \sum_{x\in A}l_x$, and similarly $H_A$. Require $L_\Omega>0$. Then

$$
\frac{L_A}{L_A+H_{A^c}} \le P(A) \le \frac{H_A}{H_A+L_{A^c}}.
$$

At each endpoint, forward messages include the current observation and backward messages begin with the next transition. Their product summed over states must equal the corresponding terminal mass. Both passes cover the entire target, including histories the approximation omits. Taking the complement at the same endpoint gives $H_{A^c}=H_\Omega-H_A$. Endpoint matrices need not themselves be stochastic. Normalizing them at intermediate steps would change these sums.

Let $S$ be the retained support of the approximation $Q$, and $a_x$ a lower bound from the event formula for a singleton. The complete trajectory certificate is

$$
d_{\mathrm{TV}}(P,Q) = \sum_{x\in S}(Q(x)-P(x))_+ \le \sum_{x\in S}(Q(x)-a_x)_+.
$$

The inequality becomes equality for point inputs. If $Q$ is exactly $P$ conditioned on $S$, the distance equals the omitted posterior mass. The report always computes an interval for this mass separately from local mask and beam losses under the approximation. Every deterministic projection inherits the joint bound. The report also gives direct smoothing intervals for each state at each epoch, including the initial time, and for requested events.

The wheel computes exact rational endpoints. The inherited `precision_bits` field is validated for compatibility. A missing positive evidence floor, empty approximation or exhausted arithmetic or work budget raises `CertificationRefusal`. Limits include 4,096 bits per checked rational component, a beam of 1,024 paths, 65,536 requested path coordinates and 500,000 edge expansions. The implementation retains the full state graph for endpoint messages.

## Lean review

[Dev60Joint.lean.in](diagnostics/Dev60Joint.lean.in) extends the isolated DEV59 review tree with 13 theorems and five definitions. `pathEnvelope`, `eventBounds`, `omittedUpper`, `sparseVariation`, `jointVariation` and `smoothProjection` cover the inequalities above in the finite integer representation. Each path uses a common scale per factor stage and one factor per stage. For rational inputs, positive common denominators cancel on normalization. The discrete law lemmas take the scaled inequalities as hypotheses. Three theorems establish the binary counterexample.

The [kernel record](evidence/DEV60_JOINT_KERNEL.json) retains the new rows and the digest of the complete inventory. Lean 4.35.0 reported 2,674 native constants in 59 modules, including 24 new constants with empty axiom reports. The audit compares all 2,650 inherited records and dependencies. The 51-module strict tree is unchanged. This review leaves Python equivalence, the message recurrence, analytic integration and independent acceptance open.

## Differential tests

The [recovery manifest](dev60/p2/recovery.json) binds 20 original synthetic reference, fixture and test files to two archive digests. Replay verifies the files and accounts for 401 distinct tests outside the inherited runtime test count. The profiles are kept separate.

- P2 R3 covers a continuous two-epoch Gaussian model with one Bernoulli target and shared bias. Its 110 tests include a numerical comparison of covariance and information forms.
- P2 R4 covers finite marked observations, repeated returns, missingness, clutter and common nuisance variables. Its 291 tests include exact enumeration and count convolution.
- [Joint tests](dev60/tests/test_joint.py) compare five physical path examples at two widths and three full origin and nuisance examples at three widths against both R4 references. Splitting a physical transition into $K/n$ and multiplying each observed origin factor by $n$ preserves each product for those fixtures. The split has no separate generative interpretation. The tests also check 128 DEV59 vertices, nine feasible transition choices, 36 integrated polynomial reset histories and explicit refusals.

## Gaussian cell experiment

[Gaussian tests](dev60/tests/test_gaussian.py) use $X_0\sim N(0,1)$, followed by two independent Gaussian resets conditional on the preceding sign, with mean $-1$ or $1$ and variance one. Two positive reports have likelihood $1/2+x/16$ clipped to $[1/4,3/4]$. The grids cover $[-4,4]$ with steps one and one half and retain both unbounded tails. Each transition row assigns less than 0.0014 mass to the tails together. The comparison integrates each trajectory using the Gaussian first moment within each finite cell and constant likelihood on the tails. Both methods share the scalar enclosures.

The recovered [R55B2 scalar implementation](dev60/gaussian/alternate_scalar.py) uses 192-bit outward bounds. Its source SHA-256 is `f55c1a27259cef6a7a8ba5663a40d2b0466ee73d0be77889f25e187a993d34bf` from archive `16271924d8232edb20d5915b84bc7e866e57c3f0b7cd4b289679d53c363240e7`.

| Cells | Histories | Wheel, width 6 | Wheel, width 1,024 | Separate experiment, width 1,024 |
| --- | --- | --- | --- | --- |
| 10 | 1,000 | ≤ 0.792282 | 4,096-bit refusal | ≤ 0.217560 |
| 18 | 5,832 | ≤ 0.955344 | 4,096-bit refusal | ≤ 0.133753 |

All displayed TV upper bounds round upward. The wide exact sums encounter mixed denominators. [An experimental calculation](dev60/gaussian/common.py) separately uses $a_x=2^{-b}\lfloor 2^b l_x/H_\Omega\rfloor$ with $b=128$. This lower floor is sound since the true evidence is at most $H_\Omega$. The additional rounding cost over the unrounded common denominator bound is at most $|S|2^{-b}$. The change from the tighter singleton formula can incur a separate loss. The tests check positivity, floor direction, the rounding budget and the integrated reference. This experiment runs outside the wheel and preserves the original refusal.

These comparisons address finite distributions on cell histories. An atomless continuous law and an atomic approximation on the original space can have TV distance one. No general continuous-state TV bound, arbitrary association law, uniform accuracy target or production admission follows.

## Reproduction

Run from the repository root with the documented NumPy and pytest environment for P2. The other Python tests use the standard library.

```sh
python3 -I -B verification/dev60/p2/replay.py
python3 -I -B verification/dev60/tests/test_joint.py -v
python3 -I -B verification/dev60/tests/test_gaussian.py -v
python3 -I -B verification/diagnostics/dev60_mathematics.py
```

The last command checks the saved record. After the DEV59 native job, use the same Lean environment and an unused output path for the fresh kernel comparison.

```sh
lake env python3 -I -B verification/diagnostics/dev60_mathematics.py \
  --native "$RUNNER_TEMP/dev59-mathematics" --output "$RUNNER_TEMP/dev60-mathematics"
```
