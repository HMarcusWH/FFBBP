# Proof map and verification instructions

[Specification](README.md) · [Programme register](../../runtime/records/programme.json) · [Mathematical obligations](MATHEMATICAL_OBLIGATION_CROSSWALK.json)

The numbered derivations in this specification include real-arithmetic arguments, finite executable comparisons and results supported by Lean. The links below identify which kind of support applies. **A proof of a bound given correct inputs still needs an argument for those inputs.**

## Formal statements

Read each declaration with its type, quantifiers and premises. The strict library begins at [FFBBP.lean](../../FFBBP.lean). The finite extensions below belong to a separately staged review edition. [The DEV59 source and witness crosswalk](../../verification/DEV59_CORRESPONDENCE.md) and [DEV60 joint contract](../../verification/DEV60_JOINT.md) describe their executable interpretation.

| Section and formal source | Named results | Required translation and residual obligation |
|---|---|---|
| [B1](bounds.md#b1) · [arithmetic](../../verification/diagnostics/Dev59Arithmetic.lean.in) | `vectorVariation`, `oscillationWeighted` | Distinct coordinates and a common positive integer mass. Translate rational vectors by clearing denominators. No claim about the floating-point filter. |
| [B1](bounds.md#b1) · [transport](../../verification/diagnostics/Dev58Transport.lean.in) | `eventRectangle`, `pruneTransport`, `eventTransport` | Actual finite weights lie inside the component bounds. Positive totals and retained mass. The Python worst-case vertex search is checked separately. |
| [B2](bounds.md#b2) · [contraction](../../verification/diagnostics/Dev59Contraction.lean.in) | `dobrushin`, `coefficientNecessary`, `perturbedTransition` | Cover both input supports by the declared distinct labels, use normalized rows and valid row errors. Caller-supplied matrices need a justification for any upstream model. |
| [B2](bounds.md#b2) · [normalization](../../verification/diagnostics/Dev59Normalization.lean.in) | `floorBound`, `ceilingBound`, `likelihoodSurplus`, `normalizationBound`, `likelihoodTransport` | Positive common scales for priors and likelihoods, actual extrema enclosures and positive evidence. Parsing, interval construction and implementation of normalization remain separate. |
| [B2](bounds.md#b2) · [composition](../../verification/diagnostics/Dev59Composition.lean.in) | `rectangleInitialization`, `stepSound`, `historySound`, `historyEvents` | A finite run starts from a sound allowance, each step meets its premises and enclosure may only increase the allowance. The invariant concerns the current law. |
| [B3](bounds.md#b3) · [path weights](../../verification/diagnostics/Dev60Joint.lean.in) | `pathEnvelope`, `eventBounds`, `omittedUpper`, `sparseVariation`, `jointVariation`, `smoothProjection`, `disjointPaths` | Common scale per factor stage, one factor per stage on the same path support, nonnegative ordered endpoints and a positive floor. Verify graph construction and the relation between sums and messages separately. |
| [B5](bounds.md#b5) · [partition](../../verification/diagnostics/Dev56Partition.lean.in) | `minimumCost`, `maximumCost`, `integralBounds`, `lowerMoment`, `upperMoment`, `posteriorBounds` | Supply feasible cell masses, lower and upper cell contributions and the pivot witnesses on common integer scales. Translate signed observables and thresholds together. [Witness construction](../../verification/DEV56_LEAN.md) remains distinct from proving real-model cell coverage. |

**Example of the translation.** For the B2 likelihood operation, choose $D>0$ making $DP_i,DQ_i,Dd$ integral and $C>0$ making $Cf_i,Cg_i,Cl_i,Cu_i$ integral. The signed unnormalized excesses and evidence denominators have scale $DC$. Cancel this common positive factor. An approximate likelihood at an arbitrary interior target still needs both directions of the surplus bound. The [witness runner](../../verification/diagnostics/dev59_math_correspondence.py) checks concrete calculations with independent rational arithmetic.

The [DEV59 native inventory](../../verification/DEV59_EDITION.md) records 58 review modules and 2,650 constants. Fifteen inherited generated records have conventional foundation dependencies. The [DEV60 kernel record](../../verification/evidence/DEV60_JOINT_KERNEL.json) compares all 2,650 inherited records and dependencies, adds one module and records 24 further native constants with empty axiom lists. There are 18 named additions, 13 theorems and five definitions. Generated constants count toward the native inventory. Neither the count nor the axiom audit proves Python equivalence or admits the extension to the strict library.

## Claims requiring other checks

| Question | Evidence to examine | Limit |
|---|---|---|
| Does the model give the stated law? | [Finite world and sensor tests](../../runtime/source/tests/test_multisensor_group_extension.py), [B016](../../runtime/source/tests/test_b016_variable_cardinality.py), [B017](../../runtime/source/tests/test_b017_continuous_influence.py), [U05](../../runtime/source/tests/test_u05_coupled_joint.py), [U07](../../runtime/source/tests/test_u07_count_operator.py) | M1–M5 describe particular generative models. These tests do not establish that an external sensor follows one. |
| Does inference use the intended conditional state? | [Cluster PMBM](../../runtime/source/tests/test_e3_cluster_pmbm.py), [joint smoothing](../../runtime/source/tests/test_b020_joint_group_smoothing.py), [dynamic field](../../runtime/tests/test_dynamic.py) | I1–I5 rely on the stated factorization and support. Small reference comparisons do not give a universal sampling or floating-point error bound. |
| Are the issued paths reproducible? | [Tiny count tails](../../verification/dev61/tests/test_tails.py), [complete posterior](../../verification/dev61/tests/test_posterior.py), [journal changes](../../runtime/source/tests/test_n30_durable_replay.py) | I6 and B6 concern a fixed model, source edition and supplied token. Independent custody and hardware authority remain open. |
| Is the scan approximation covered? | [Independent generative enumeration, interval targets and refusal controls](../../verification/dev61/tests/test_bounds.py) | B4 uses the finite inequalities above. The scan dynamic program, top-$K$ replacement argument, clock law and Poisson endpoint construction do not have a full Lean implementation proof. |
| Does the approximation transfer between models? | [Finite q2 reissues](../../verification/dev61/certificates/README.md), [quadrature counterexamples](../../verification/DEV58_QUADRATURE.md) | No general q2-to-continuum inference follows. A reported width or verified arithmetic identity is conditional on its target. |
| Does a physical mechanism follow? | [Rational examples](../../runtime/source/tests/test_e7_s7_identifiability.py), [study controls](../../verification/dev60/science/README.md) | The [nonidentification example](interpretation.md#identification) is synthetic. General claims need a discriminating experiment and independent review. |

## Reproduce the comparisons

Use the [installed environment](../INSTALL.md) and a full repository checkout. From the root, run the focused witnesses and original executable checks.

```bash
python -I -B docs/specification/check.py
python -I -B verification/dev61/tests/test_tails.py -v
python -I -B verification/dev61/tests/test_posterior.py -v
FFBBP_DEV61_SOURCE=$(python -I -c "import sysconfig; print(sysconfig.get_paths()['purelib'])") \
  python -I -B verification/dev61/tests/test_bounds.py -v
```

[`check.py`](check.py) compares the obligation links with the frozen programme, checks the installed version and evaluates the mathematical examples. It emits a JSON record on standard output and exits with an error on disagreement. It does not update the original register.

To retain the observations, use a **new** directory outside the checkout.

```bash
work=$(mktemp -d)
python -I -B docs/specification/check.py --out "$work/parity"
```

The `ALGORITHM_IMPLEMENTATION_PARITY_REVIEW.json` record identifies the specification and loaded Python modules by digest. Each file in `DERIVATION_REVIEW_RECEIPTS/` records the equations and observations from a focused synthetic comparison. These records cover the following cases. Independent derivation review remains open.

| Calculation | Expected observation |
|---|---|
| M3–M4 and I1 | 26 worlds. Two emission algorithms agree with closed forms for empty and single-zero counts at each of two sensors, giving 208 comparisons. |
| M2 and M4 | Unit-mean Poisson count selected on 0, 1 or 2 with reporting probabilities 1/4 at zero and 3/4 otherwise. Missing mass is 9/20. A symmetric selected Cauchy reading with 3/4 reporting has left-half reported mass 3/8. |
| I4 and I5 | Empty cluster scan matches the analytic PPP void and thinning. For one GP training point with variance 2, noise variance 1 and residual 3, at a scaled distance of one the posterior variance is $2-4/(3e)$. |
| Identification | Exact aliases for the original alphabet, a probe-event gap of 1/16 and one-epoch TV of 3/16 with all channels. Both a changed transition and a changed observation can invalidate the baseline quotient. |
| B1–B3 | The test checks a sharp rectangle bound, a row diameter of 3/5, refusal without a proved evidence floor, fair marginals on disjoint path laws and a smoothed omission of 100/101. |
| B4 | One object and one clutter return with equal deterministic marks. Keeping one origin list gives TV 1/2. Keeping both gives TV zero. |

For the saved formal evidence and the executable correspondence, run

```bash
python -I -B verification/diagnostics/dev59_mathematics.py --saved
python -I -B verification/diagnostics/dev59_math_correspondence.py \
  --check verification/evidence/DEV59_CORRESPONDENCE.json
python -I -B verification/diagnostics/dev60_mathematics.py
```

These commands verify preserved records or run arithmetic checks. For fresh elaboration use the [mathematics workflow](../../.github/workflows/mathematics.yml), including the exact Lean toolchain, inherited module builds and separately staged candidate directories. Record compiler, source identity, named reports and native inventory together. A saved check must never be reported as a new compiler run.

## Relation to the publication claims

Use the [claim register](../../verification/dev62/CLAIMS.md) for individual statements, evidence types and limitations. The following routes identify their mathematical premises. A recorded result also requires the named data and protocol in the register.

| Claims | Where to start |
|---|---|
| C01–C07 | [Model and measures](model.md), [computations](inference.md). Each contract has its own state and numerical scope. |
| C08–C11 | [Variational identity](inference.md#variational-alternative), [proposal correction](inference.md#i2), [disclosure](interpretation.md#disclosure-depends-on-the-output), [identification](interpretation.md#identification) and [revisions](inference.md#i6). |
| C12–C20 | [Precision](bounds.md#b6), [finite TV](bounds.md#b1), [transport](bounds.md#b2), [polynomial expectations](bounds.md#b5) and [allocation](interpretation.md#decisions-and-computation). |
| C21–C38 | The [formal map](#formal-statements) covers the kernel and arithmetic claims. The [verification guide](../../verification/dev62/README.md) locates the historical comparisons, performance records and controls. |
| C39–C45 | [Path laws](bounds.md#b3), [ordered origins](bounds.md#b4), [arithmetic](bounds.md#b6) and [reconstruction](inference.md#i6). Keep the performance comparison in its recorded environment. |
| C46–C50 | [Verification records](../../verification/dev62/README.md) for census, package and adverse outcomes. [M3](model.md#m3) gives the finite population normalization argument. |

## Original obligations

The [machine-readable crosswalk](MATHEMATICAL_OBLIGATION_CROSSWALK.json) derives membership from each original task's `math` tags. Its descriptions are reading aids for these task groups. They are separate from the independent decisions, all of which remain `OPEN_UNQUALIFIED`. The [earlier abstract inventory](../../verification/ABSTRACT_STATEMENT_INVENTORY.md) explicitly uses editorial statement numbers. Matching a numerical suffix across those registers is insufficient to identify a proposition.
