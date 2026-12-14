# DEV58 — broader synthetic quadrature evaluation

The four DEV56 B017 examples did not establish that half-cell reweighting is a
general replacement for Q2. DEV58 evaluates a fixed, broader synthetic family
with exact polynomial integrals. **The results reject a blanket replacement.**

The [protocol](evidence/DEV58_QUADRATURE_PROTOCOL.json) was written before the
first campaign execution. It is a locally frozen coverage protocol, not an
external preregistration or a held-out scientific study. The
[reproducer](diagnostics/dev58_quadrature.py) checks its exact contents before
running and records the protocol and implementation digests in the
[complete result](evidence/DEV58_QUADRATURE.json).

## Coverage and result

The axes independently use Beta(1,1), Beta(2,2), Beta(2,3), Beta(3,2),
Beta(2,5) and Beta(5,2). All 36 ordered prior pairs are combined with 12
positive polynomial likelihoods and three events: x≥1/2, y≥1/2 and their
intersection. That gives **432 scenarios and 1,296 event comparisons**.
Likelihoods include flat, increasing, decreasing, coupled, quartic,
opposite-corner and rare-corner cases. No outcome was removed after execution.

| Disposition | Event comparisons | Meaning |
| --- | ---: | --- |
| Half-cell rule provably better on this input | 336 | Its absolute-error upper bound is below Q2's absolute-error lower bound. |
| Half-cell rule provably worse on this input | 40 | Q2's absolute-error upper bound is below the half-cell rule's lower bound. |
| Identical computed rule intervals | 200 | The two calculated posterior intervals match exactly. |
| Half-cell rule ineligible | 720 | The four original Q2 nodes do not occupy four distinct spatial half-cells. |

The first three rows describe the **576 eligible comparisons**. The remaining
720 remain visible as ineligible. Reassigning an upper-half mass to a node
that actually lies in the lower half would change the proposed rule's meaning;
the code refuses that interpretation.

For a concrete counterexample, take x~Beta(1,1), y~Beta(2,3),
L(x,y)=1+20x⁴y⁴ and the event x≥1/2. The exact posterior probability is
29/48, approximately 0.604166667. Q2 is enclosed around 0.587415999, giving an
absolute error of approximately **1.6751 percentage points**. The reweighted
rule is enclosed around 0.559807805, an error of approximately **4.4359
percentage points**. Both methods use the same four likelihood nodes.

## What makes the comparison checkable

The reference evidence and event numerator are integrated exactly using
integer-Beta normalizers and binomial expansion. Ideal Q2 quantiles are
bracketed with exact CDF comparisons; the uniform quadrature nodes use an
integer-square-root enclosure of √(1/3). Positive polynomial terms are bounded
throughout each quantile bracket. This gives posterior intervals for each
four-node rule, rather than treating a floating-point estimate as exact truth.

Each scenario also supplies actual four-cell prior masses and pointwise
likelihood bounds to the new runtime partition calculator. Its evidence and
event intervals must contain the independent exact integrals. Its independent
supporting-pivot checker validates the finite arithmetic. This does not turn
synthetic coverage into a proof of arbitrary upstream enclosures.

## Admission decision

The existing runtime quadrature remains the default. Half-cell weighting
remains an explicitly scoped diagnostic. It has useful cases, genuine
counterexamples and a node-placement prerequisite. This study does not cover
arbitrary priors, tails, multiple newborns, surviving objects, complete
histories or general observation operators. It grants no continuous-to-atomic
total-variation guarantee, scientific acceptance or release authorization.

Recompute every result, including all refusals and counterexamples:

```bash
python3 -I -B verification/diagnostics/dev58_quadrature.py --check
```

This command actually reruns the exact synthetic calculations and requires
byte-for-byte agreement with the saved report. It is distinct from a checker
that only validates saved evidence.
