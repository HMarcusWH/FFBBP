# Batch 12.45B — residual structural correspondence (review candidate)

Date: 2026-12-09. Analytical parent `4bdf8649314605277ae4537bba89d7a2bfe88cb1`; current strict correspondence reference `18146e75d622a4a168682a155f38855cc33711b5`. This branch is based on the separate analytical review track, not main. The 96 earlier review candidates and their pinned reports remain byte-identical. No strict theorem, foundational policy, release or implementation scope is changed.

The exact outstanding abstract statements were reviewed against the historical M02, M09 and M12 notes and the [merged correspondence register](https://github.com/HMarcusWH/FFBBP/blob/18146e75d622a4a168682a155f38855cc33711b5/verification/register/BATCH12_43_44_CORRESPONDENCE.json). Private source texts and locators are omitted. Existing finite count marginalization, all-prefix uniqueness, fixed real r bound and common-limit minimax statements are retained; the new file supplies only the missing bridges.

| Item | Proposed correspondence | Boundary |
| --- | --- | --- |
| M02.01 | Restriction of one longer finite-dimensional marginal to a subset; shorter prefix; nesting of law fibers. | Existing measurable coordinate maps; equality of the one larger marginal, not a premise that all prefixes already agree. |
| M09.02 | Common measurable conditional prediction probability in [0,1] integrated under equal probability measures; two opposite-label errors sum to one and worst error is at least 1/2; fair constant rule attains the endpoint. Constant deterministic rule has worst error 1. | The randomization rule must be common to both models. The deterministic endpoint applies to a constant rule, not arbitrary nondegenerate observed data. |
| A18 / M12 §§1–2 | Actual normalized two-cell coin law, exact half-L1 TV, duplicate zero-bias sign labels with equal law, and unique neutral labeling with a label change inside every positive TV neighborhood on both sides. | Fixed stipulated coin families, not a claim about arbitrary models. Full independent-sequence equality is already addressed by the prior prefix/law evidence; no new infinite-product construction. |
| M11.01 | Full sign/bias parameter injectivity in the punctured positive-bias family. | Both magnitudes in (0,1/4]. |

The Lean file contains 20 proposed named declarations, all subject to the existing analytical review classification. The exact-arithmetic Python fixture was executed locally: three methods passed, including 729 common-rule cases, 128 boundary direction cases and the nested-prefix example. Local fixture SHA-256 dffbe76ee14ddaecba9dbc35f3519a56a062d72f3c40b053ac5a4acc85b758cf; Git blob 3d8914666ef3bfdb314c4a3415c8a7104f4779de. This is a finite fixture check, not a compiler or mathematical independence claim.

The new workflow checks actual ordered native declaration names and reports every dependency. It permits only the three conventional Lean foundations for this review track and refuses any additional dependency or unexpected native output. Native compilation and actual axiom sets are pending; expected names are not observed reports. The previous analytical workflow and its pinned inventory are untouched. No promotion into the 1,087 strict main declarations or the prior 96-candidate inventory is claimed.

## First native replay and repair

Run 48212335382 at the original PR head failed. The exact fixtures and pinned compiler/dependency checks passed. The native run reported an unfinished constant-rule arithmetic goal (and the resulting `sorryAx` dependency), an unused simp argument, unused tactic warnings and deprecated conditional rewrite names. The repair completes the arithmetic step and removes the warning causes without disabling lint, changing theorem statements or relaxing the allowed-axiom gate. The repaired revision requires a fresh native replay; the failed run is retained as negative evidence.
