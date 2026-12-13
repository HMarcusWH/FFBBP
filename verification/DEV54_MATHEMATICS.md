# DEV54 · Exact finite approximation budgets

DEV54 adds an executable composition layer for **supplied finite probability laws**. It connects weight enclosures, stochastic transitions, perturbed likelihood updates and approximation pruning to an explicit total variation bound and event intervals. Every calculation uses rational arithmetic. The [implementation](../runtime/source/ffbbp/dev54_finite_bounds.py), [tests](../runtime/tests/test_dev54_finite_bounds.py), [replay command](diagnostics/dev54_math.py) and [preserved result](evidence/DEV54_MATH.json) are separate from all historical journal owners and numerical records.

This implements a finite part of the approximation discussion in [Batch 12.52, section 7](extensions/README.md#7-certified-error-for-finite-approximations). It also supplies the explicit normalization bound needed between successive linear transitions. The older `certificates.posterior_box` remains a binary64 calculation with its original limitation; none of its earlier outputs is retroactively relabeled.

## Checked scope

The alphabet has 1–128 distinct labels. Kernels are complete square stochastic matrices whose represented entries sum to **exactly one** in each row. Callers must normalize unnormalized weights explicitly. The calculator admits at most 256 steps and 128 named events. Inputs are exact rational strings, integers, fractions for direct Python calls, or the exact represented values of finite binary64 floats. In particular, float `0.1` and string `"0.1"` denote different rationals. Booleans are not numbers in this interface.

Each input scalar has a 4,096-bit numerator/denominator limit; string length and decimal exponent are checked before potentially large expansion. Every rational written to a report, including intermediate ledger values, has the same limit. If otherwise admitted scalars produce larger coprime denominators, report generation returns a structured refusal before decimal conversion; Python's process-wide integer digit guard remains enabled. Arithmetic remains exact or the input is refused. No decimal rounding, underflow threshold or quadrature-agreement test enters a bound. The examples at weights and likelihoods of $10^{1000}$ and $10^{-1000}$ exercise scales outside binary64 while retaining exact normalized values.

An interval family proves a conditional statement: **every finite law satisfying the supplied intervals obeys the reported bounds**. The calculator does not determine whether an independently computed or physically motivated quantity lies in those intervals. Its complete input hash and implementation hash identify what was calculated; they are not an external attestation. The result always retains `upstream_enclosure_provenance_verified=false`, `continuous_to_atomic_tv_certified=false`, `scientific_qualification=false` and `programme_release=DENY_FULL_RELEASE`.

## 1. Sharp normalization over a weight rectangle

Let $l_i\le w_i\le u_i$, with $l_i\ge0$ and $\sum_i l_i>0$. For an event $A$, monotonicity of the normalized fraction in the event and complementary weights gives

$$
\frac{L_A}{L_A+U_{A^c}}
\le \frac{\sum_{i\in A}w_i}{\sum_iw_i}
\le \frac{U_A}{U_A+L_{A^c}}.
$$

Here $L_A=\sum_{i\in A}l_i$ and $U_A=\sum_{i\in A}u_i$. Both endpoints are attained: choose lower weights inside and upper weights outside for the lower endpoint, and interchange them for the upper endpoint. The strict common evidence floor ensures every denominator is positive, including when some component weights vanish. Empty and full events have intervals $[0,0]$ and $[1,1]$.

For a fixed reference law $Q$, finite total variation satisfies

$$
\operatorname{TV}(P,Q)=\max_A\bigl(P(A)-Q(A)\bigr).
$$

For at most twelve states the implementation enumerates all $2^n$ events. Interchanging the two finite suprema and using the upper event endpoint above computes the **exact worst-case TV over the entire rectangle**. The report includes an attaining weight vector. For larger non-point rectangles it instead reports the explicitly labeled `COMPONENT_BOX_UPPER_BOUND`,

$$
\operatorname{TV}(P,Q)\le
\min\!\left(1,\frac12\sum_i\max\{|Q_i-a_i|,|Q_i-b_i|\}\right),
$$

where $[a_i,b_i]$ is the sharp component interval. This latter bound need not be tight. Point rectangles use the exact finite TV directly at every supported size.

## 2. Stochastic transitions and kernel perturbations

Suppose $\operatorname{TV}(P,Q)\le d$, and let $K,L$ be supplied stochastic kernels on the same alphabet. Define

$$
\alpha(K)=\max_{i,j}\operatorname{TV}(K_i,K_j),
\qquad
e_Q(K,L)=\sum_iQ_i\operatorname{TV}(K_i,L_i).
$$

For nonzero $\operatorname{TV}(P,Q)=r$, the positive and negative parts of $P-Q$ give $P-Q=r(U-V)$ for probability laws $U,V$. Write $UK-VK=\sum_{i,j}U_iV_j(K_i-K_j)$ and apply the triangle inequality. This proves contraction by $\alpha(K)$; zero initial distance is immediate. The triangle inequality and the mixture representation of $QK-QL$ then give

$$
\operatorname{TV}(PK,QL)
\le \min\bigl(1,\alpha(K)d+e_Q(K,L)\bigr).
$$

The calculator evaluates both quantities exactly from complete matrices and the current approximate law. The weighted perturbation can improve on the maximum row error. For example, a changed row with zero mass under $Q$ contributes nothing at that step. This argument concerns the current marginal after a transition; it does not assert a complete path-space TV bound or cover a nonlinear update without a separate calculation.

## 3. Likelihood normalization with uncertain likelihoods

Let $\operatorname{TV}(P,Q)\le d$, let the target likelihood satisfy $l_i\le f_i\le u_i$, and let $g_i$ be the supplied approximate likelihood. All are nonnegative. Put

$$
z_- = \max\{\min_i l_i,\ E_Q l-(\max_i l_i-\min_i l_i)d\},
\qquad
z_+ = \min\{\max_i u_i,\ E_Q u+(\max_i u_i-\min_i u_i)d\}.
$$

For any bounded function $h$, $|E_Ph-E_Qh|\le(\max h-\min h)d$. Applying this to $l,u$ proves $z_-\le E_Pf\le z_+$. The update refuses unless $z_->0$ and $V=E_Qg>0$. A failed floor is an unresolved calculation under these premises; it is not evidence that the actual target normalizer is zero.

Write $M=\max_i u_i$ and

$$
a_+=\sum_iQ_i(u_i-g_i)_+,
\qquad a_-=\sum_iQ_i(g_i-l_i)_+.
$$

For unnormalized measures $\mu_i=P_if_i$ and $\nu_i=Q_ig_i$, the decomposition $\mu-\nu=(P-Q)f+Q(f-g)$ implies that their positive surplus is at most $Md+a_+$ and their negative surplus is at most $Md+a_-$. Each signed part of $P-Q$ has mass at most $d$.

To normalize, put $W=\sum_i\mu_i$ and $C=\sum_i\min(\mu_i,\nu_i)$. The normalized laws overlap by at least $C/\max(W,V)$, because both normalized coordinates are at least the corresponding shared mass divided by that maximum. Thus their TV is at most

$$
1-\frac C{\max(W,V)}
=\frac{\max(\sum_i(\mu_i-\nu_i)_+,\sum_i(\nu_i-\mu_i)_+)}{\max(W,V)}.
$$

Using the checked lower floor for $W$ gives the implemented bound

$$
d'\le\min\!\left(1,\frac{Md+\max(a_+,a_-)}{\max(z_-,V)}\right).
$$

This bound accounts for likelihood perturbations and normalization amplification. It need not contract. The tests include a two-state example in which conditioning amplifies the actual TV by more than a factor of one hundred. A constant positive common likelihood preserves the prior allowance exactly, even when its value is $10^{-1000}$.

## 4. Pruning and reporting events

An approximation-only prune retains a set $B$ of positive approximate mass. The target law remains unchanged. If $r=Q(B^c)$, direct normalization gives $\operatorname{TV}(Q,Q(\cdot\mid B))=r$. The propagated allowance is $\min(1,d+r)$. Removed states remain on the common alphabet with zero approximate weight, which keeps comparisons against the unpruned target well defined.

After all steps, a named event with approximate probability $q$ receives the interval $[\max(0,q-d),\min(1,q+d)]$. Empty and complete events remain exact. The report retains the initial weight-box calculation, each transition/normalization/pruning term, the final approximate law and both hashes.

## Verification on 13 December 2026

All 26 new unittest methods passed. These include **945 weight-rectangle/reference combinations** with independently calculated endpoint laws and attainable maxima, **6,400 two-state prior/kernel combinations**, interior points of weight boxes, more than 3,000 direct perturbed-likelihood comparisons, interval/shape/type refusals, evidence separation, extreme scales, conditioning amplification and exact pruning cost. A review regression verifies structured refusal when admitted scalar inputs produce oversized intermediate denominators. These finite regression sweeps exercise the code; the derivations above supply the general finite arguments. The Python implementation has not received a new Lean proof.

The deterministic replay recomputes two three-state sequences and separately evaluates target distributions with a direct rational implementation:

| Input family | Separately evaluated target laws | Final TV allowance | Largest directly checked TV |
| --- | ---: | ---: | ---: |
| Exact finite inputs | 1 | $334697/6335424\approx0.0528295$ | $4/211\approx0.0189573$ |
| Weight and likelihood rectangles | 64 endpoint combinations | $152189/4575584\approx0.0332611$ | $20951267/1062837504\approx0.0197126$ |

The 64 endpoint checks are additional comparisons, not a proof that a composed nonlinear sequence attains its worst case at these endpoints. The universal finite-family claim uses the individual bounds proved above. “Separately evaluated” means another calculation in the local diagnostic, not independent administration or reviewer acceptance. A third input with zero target evidence is refused as required. The preserved record matches a second fresh replay exactly after canonical JSON serialization. Six additional [receipt controls](diagnostics/test_dev54_math_replay.py) reject changed Boolean/numeric types, duplicate keys and nonfinite values, while allowing harmless JSON formatting differences.

From the repository root:

```bash
python -I -B runtime/tests/test_dev54_finite_bounds.py -v
python -I -B verification/diagnostics/test_dev54_math_replay.py -v
python -I -B verification/diagnostics/dev54_math.py --check verification/evidence/DEV54_MATH.json
```

To calculate a user-supplied finite input, copy the complete `input` object from one preserved case into a JSON file and run:

```bash
python -I -B verification/diagnostics/dev54_math.py --input finite-input.json --output finite-result.json
```

The output path must be unused. Duplicate JSON keys, unknown schema fields, caller-supplied acceptance flags, unsupported operations and undefined normalizations are refused.

## Recovered Build3G3 fixtures

The broad regression audit found that all eight `Build3G3` shard JSON files were absent from the public source bundle, although the unchanged merged record already contained their individual SHA-256 values. DEV54 recomputed the eight exact original ranges from the shipped generator on the public arithmetic profile. **Every reconstructed file matches its historical receipt hash**, and merging them reproduces the complete original aggregate bytes with SHA-256 `51c35b3d396509d8f86bfbea9ee0b487ed042aa0726b9920d007f2ed88f6b7e2`.

The [reconstructed shards](../runtime/source/evidence/b017_build3g3_stage/shards/) total 732,813 bytes. They account for 1,058 conditional parent rows and 1,153,156 conditional arcs. The separate existing rational reviewer checked 4,818 spatial contexts and 18 sampled assembly rows. All **30 original tests** in `test_b017_build3g3_spatial_assembly.py` then passed unchanged. The [new recovery receipt](evidence/DEV54_SHARD_RECOVERY.json) records these checks without changing the historical aggregate, scope flags, error ceiling or test assertions.

The [recovery utility](diagnostics/dev54_math_recover_shards.py) verifies the eight files by default. Its `--reconstruct` option reruns the original generator in a temporary directory, authenticates all hashes and the merged aggregate, performs the separate rational review, and then writes to an unused directory. A mismatch refuses publication of the reconstructed set.

```bash
python -I -B verification/diagnostics/dev54_math_recover_shards.py
fresh="$(mktemp -d)"
python -I -B verification/diagnostics/dev54_math_recover_shards.py --reconstruct "$fresh/shards"
cd runtime/source
python -B -m pytest -q tests/test_b017_build3g3_spatial_assembly.py
```

Use the [public runtime arithmetic profile](../runtime/README.md) for reconstruction. The historical `PRIVATE` field is preserved as part of the authenticated bytes; this recovery does not alter any mathematical qualification or count an independently administered acceptance.

## Fresh precision and mathematical-tooling recheck

The [DEV54 precision receipt](evidence/DEV54_PRECISION.json) records a fresh run of both original B16 backends on 13 December 2026. MPFR-256 and directed Decimal-48 each recomputed **5,832 cells**, within the unchanged maximum of 12,000. The C++ source was rebuilt with g++ 14.2.0 and MPFR 4.2.2; the resulting executable matches the preserved binary hash. No archived executable was run. Both numerical outputs match their respective frozen fields after excluding elapsed time, and the complete fresh summary matches the existing `precision_fresh.json`.

Separate exact-rational subtraction of the serialized endpoints reconfirmed the original acceptance limits. The evidence width is approximately **0.000695395529784485**, below 0.001. The three posterior-mean widths are approximately **0.3768879372648194**, **0.4032864512426971** and **0.3669229764020439**, each below 1. Both routes' intervals overlap; their endpoint differences remain below $10^{-17}$ for evidence and $10^{-15}$ for each mean. These rounded figures are for reading; the receipt retains the original endpoints and exact fractions.

The run also passed 65 binary64 input/edge comparisons, five symbolic checks, thirteen point/CDF comparisons against the high-precision reference, and the original eight-seed conditional runtime comparisons. Its Python environment was 3.12.16 with NumPy 2.3.5, SciPy 1.17.0, SymPy 1.14.0 and mpmath 1.3.0. The entry points, B16 source archive and original contract/history records were checked against the merged DEV53 baseline and remain byte-identical. The current public runtime manifest was verified separately and is identified in the receipt.

To repeat the fresh integration, use the public runtime arithmetic profile, its Python environment and an unused output directory:

```bash
cd runtime
precision_work="$(mktemp -d)"
PYTHONPATH=source "$py" -B source/scripts/advance_precision.py \
    --fresh --output-dir "$precision_work/b16"
```

This verifies the frozen three-scan model under the original analytical and implementation assumptions. The eight sampled field paths do not transfer the integrated enclosure to other engines or models. B15 retains `NO_GO_NOT_MET`; neither a formal implementation proof, independent peer review nor general continuous-field certification is added.

The separate [mathematical recheck receipt](evidence/DEV54_MATH_RECHECK.json) and its retained logs record the following results on the unchanged proof inputs:

| Check | Observed result and scope |
| --- | --- |
| Offline pinned histories | 145 exact example checks passed; 32 verifier tests passed and one was skipped because the six original archive captures were unavailable for this local run. The 19 frozen edition files, nine package pins and 51 statement rows matched. |
| Archive/recovery controls | All five tests passed using disposable Git bundles and synthetic archive fixtures. These fixtures do not replace the six original captures. |
| Statement-review controls | All thirteen tests passed. |
| Extension examples | All eleven exact examples passed and expected source/report identities matched. No Lean compilation was requested. |
| Sampling-proof comparison | All thirteen public statements were unchanged; ten candidate proof-body replacements were identified. The check was static, with `native=null` and `admitted=false`. |

The exact commands and input/log hashes are in the receipt. No new native Lean execution or independent acceptance is claimed by this local recheck. The existing [175-test historical-owner replay](DEV54_HISTORICAL_REPLAY.md) remains a separate result and was not repeated or counted as current-source coverage here.

## Mathematical obligations retained

The accepted strict Lean sources, the 51 correspondence rows, analytical review-only history, sampling-optimization candidate, seven extension candidates, R8, B15, B16 and DEV53 enclosures retain their existing identities and dispositions. This change does not promote those candidates or modify their assumptions. The current [review handoff](CURRENT_REVIEW_HANDOFF.md) continues to govern statement review and native evidence.

General continuous latent-field error certification still needs justified upstream enclosures or model-appropriate distances, a continuous-to-discrete approximation argument where meaningful, domain-wide quadrature/mesh bounds and composition for the actual admitted observation laws. An atomic finite approximation generally cannot be close in TV to a nonatomic continuous distribution on the same space. The finite bounds above therefore cannot be inserted as such an upstream TV certificate. Independent mathematical review, physical calibration, host qualification, prospective studies, distribution decisions and final release approval remain separate obligations.
