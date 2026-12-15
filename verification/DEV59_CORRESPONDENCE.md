# DEV59 — Versioned implementation and theorem correspondence

This crosswalk relates the mathematical statements in the **58-module DEV59 review edition** to the actual DEV54/DEV59 rational computations. It records the representation, premises, numerical checks and remaining proof obligations. It is not a claim of formal Python equivalence.

The binding record is [DEV59_CORRESPONDENCE.json](evidence/DEV59_CORRESPONDENCE.json), schema `FFBBP_DEV59_SEMANTIC_CORRESPONDENCE_V1`. It binds the mathematical source map, both runtime source files, the independent numerical checker and the [exact witness runner](diagnostics/dev59_math_correspondence.py). Its rolling transcript digest identifies all deterministic witness inputs and outputs. The wider numerical certificate contract is documented in [DEV59_IMPLEMENTATION.md](DEV59_IMPLEMENTATION.md).

## Semantic mapping

| Implemented operation | Formal statement/interface | What is connected | Remaining distinction |
| --- | --- | --- | --- |
| `dev54_finite_bounds.transition_bound`; DEV59 rectangular `_transition` | `Dev59Contraction.dobrushin`, `coefficientNecessary`, `perturbedTransition` | Actual finite normalized rows; exact maximum row TV; prior error multiplied by that coefficient; row error averaged under the current approximation; clip at one | Python matrix validation and matrix-to-law representation are implementation obligations. Continuous cell-transition provenance must be supplied separately. |
| `dev54_finite_bounds.likelihood_bound` | `Dev59Normalization.floorBound`, `ceilingBound`, `likelihoodSurplus`, `normalizationBound`, `likelihoodTransport` | Pointwise likelihood intervals; actual approximate evidence; both signed likelihood mismatch allowances; positive floor; max-normalizer division and clip at one | The rational parser, concrete extrema loop and normalization implementation are not extracted Lean programs. |
| `dev54_finite_bounds.pruning_bound` | `Dev58Transport.pruneTransport`; `Dev59Composition.Step.prune` | Target remains fixed; normalize retained approximate mass; add the discarded approximate mass | Retained approximate mass must be positive; conditioning both laws is a different operation. |
| `finite_history_inference` operation ledger | `Dev59Composition.Step`, `stepSound`, `Run`, `historySound` | Arbitrary finite ordered combinations of transition, likelihood, pruning, representation and missing-data operations | The executable loop and its parser are checked by independent replay and exact witnesses, not formally verified Python control flow. |
| Event intervals after each epoch | `Dev59Composition.historyEvents`; DEV58 event transport | Both event inequalities from the current marginal TV allowance, interpreted with probability endpoints zero and one | Concrete event-name/member validation remains an implementation check. No full path-law bound is added. |
| `_up` and `_rounded_operation` | `Dev59Composition.Step.enclose` | Both laws stay fixed; the next TV allowance may only increase | The Lean interface assumes the inequality. The concrete dyadic ceiling is independently checked and exercised on 2,240 rational cases; it is not proved by those examples. |
| Initial normalized weight rectangle | `Dev59Composition.rectangleInitialization`; DEV58 event rectangle theorem | Actual raw weights between supplied endpoints give a conservative sound initial bound | DEV54's tighter exhaustive worst-case TV allocator remains separately checked numerical code. `historySound` requires the chosen initial budget to be sound. |
| Polynomial cell integration and conditional history fixture | Existing DEV56 partition results plus the foregoing finite transport theorems | Valid finite cell masses, transition entries and likelihood enclosures can discharge the mathematical premises | General Bernstein algorithms, arbitrary upstream models and continuous-to-atomic TV are not proved. The numerical checker establishes only the retained explicit model cases. |

## Exact rational representation

For priors `P,Q` and error allowance `d`, choose a common positive denominator `D` and write

\[
p_i=DP_i,\quad q_i=DQ_i,\quad t=Dd.
\]

Then `Σp = Σq = D`. With distinct coordinates, `Dev59Arithmetic.vectorVariation` proves that the actual normalized weighted laws have TV equal to

\[
\frac{\sum_i(p_i-q_i)_+}{D}.
\]

For likelihoods choose a separate common positive scale `C`, making `f,g,l,u` integer-valued after multiplication by `C`. The Lean numerator and denominator are both scaled by `DC`; cancelling that common scale gives exactly the displayed DEV54 likelihood formula. `likelihood_integer_witness` clears the denominators independently for every retained target and checks the raw prior excess, both raw likelihood surpluses, the evidence bracket and the normalized result.

The theorem's minimum/maximum bounds are explicit mathematical premises. The Python routine computes the finite extrema itself. The witness translation checks equality with those actual computations; it never replaces the target likelihood by an interval endpoint when checking an interior target.

For transitions, finite rational rows can share a common positive integer mass. The formal theorem compares actual canonical output laws, and permits different input/output types. The DEV59 rectangular loop applies the same formula while the finite state set changes. Labels represent states, not array positions whose meaning may silently change.

## Rounding and refusal contract

The new DEV59 interface accepts integer or rational-string scalar inputs, rejects Boolean and floating-point scalars, and uses the documented input/result bit limits. The legacy DEV54 parser retains its existing behavior; a binary floating-point representation and a decimal string are different exact rational inputs there. This change does not rewrite that historical contract.

The finite history keeps `Q` exact and rounds the TV allowance upward at the requested dyadic precision between operations. The checked inequality is

\[
d\le d_{\mathrm{out}}<d+2^{-b},
\]

with clipping at one for probability distances. The operation retains the exact pre-rounding value and rounding increase. The independent replay recomputes them. If exact arithmetic exceeds the configured resource limit, the result refuses; there is no silent denominator truncation or success record for an incomplete computation.

A missing positive lower evidence floor is an unresolved certificate. The claim is not that the true target evidence vanishes. A missing observation is an identity operation. Pruning all approximate mass refuses. These distinctions are material to composing the mathematical invariant.

## Executed finite correspondence evidence

| Check | Cases | Observation |
| --- | ---: | --- |
| Square transition comparisons | 4,096 | Returned law and sharp allowance equal independent Fraction calculations; every concrete target is enclosed |
| Rectangular transitions | 256 | Changing output dimension retains the same sound formula |
| Likelihood targets with integer-scale witnesses | 3,159 | Raw signed surpluses, evidence brackets and posterior TV are enclosed; runtime/formal scalar formulas agree |
| Missing-floor controls | 81 | The intended unresolved-evidence refusal occurs |
| Outward rounding | 2,240 | Allowance increases by less than one dyadic unit and never decreases |
| Common likelihood rescaling | 3 | Factors `10^-40`, `101/103`, `10^40` leave the normalized law and bound unchanged |
| Mixed three-epoch histories | 128 | 896 intermediate marginal and 768 event projections checked independently |

The square/rectangular cases include zero input distance, identical rows, maximally separated rows and zero-probability inputs. Compiled Lean witnesses also cover coefficient zero, coefficient one, exact `3/5` attainment and a five-hundredfold normalization amplification. These examples do not establish population performance or independent scientific validation.

Reproduce the deterministic witness receipt:

```bash
python3 -I -B verification/diagnostics/dev59_math_correspondence.py \
  --check verification/evidence/DEV59_CORRESPONDENCE.json
```

The record expressly retains `formal_python_equivalence=false`, `independent_acceptance=false`, `continuous_model_generalized=false` and `release_authorized=false`. Successful mathematical elaboration, exact executable comparisons, numerical enclosure verification and independent scientific acceptance remain distinct evidence categories.
