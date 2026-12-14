# DEV58 · Finite error transport

The [new Lean candidate](diagnostics/Dev58Transport.lean.in) supplies **12 theorems and two definitions** for normalized event bounds and the transport of finite approximation error. They use actual FFBBP weighted laws, canonical stochastic channels and the existing rational comparison relation. The candidate is assembled with the unchanged finite extension and partition candidates in the [DEV58 review edition](DEV58_EDITION.md).

The new source is outside the accepted `FFBBP` library. Its [14 expected reports](evidence/DEV58_TRANSPORT_EXPECTED.txt) are an inventory to compare against execution, not execution evidence. Native execution and the complete kernel comparison are performed by [the edition checker](diagnostics/check_dev58_math.py).

The [preserved native run](evidence/DEV58_MATHEMATICS.json) actually elaborated all 14 declarations with pinned Lean 4.35.0 and obtained the exact empty-axiom reports. The native inventory also checked all seven generated constants belonging to this module; all 21 transport-module constants have empty axiom lists. See [the edition execution record](DEV58_EDITION.md#observed-native-execution) for the full stock/candidate comparison.

## The new results

### Normalized event rectangles

For nonnegative integer event and complement weights `a,b`, the two elementary inequalities are:

\[
a\le u,\quad l\le b
\quad\Longrightarrow\quad
a(u+l)\le u(a+b),
\]

\[
l\le a,\quad b\le u
\quad\Longrightarrow\quad
l(a+b)\le a(l+u).
\]

`eventRectangle` applies them to the actual event count of a `Law X` and its complement. The existing complement-accounting theorem identifies their sum with the law's total mass. Both proposed endpoint denominators must be positive. The resulting bounds are the mixed endpoints of the nonnegative weight rectangle, rather than a division by an independently chosen total interval. A common positive integer scale represents arbitrary nonnegative rational weights.

This theorem supports the finite initialization used after bounding partition-cell evidence contributions. It does not prove the provenance of those contributions or remove the coupled constraints lost when replacing a partition calculation by a rectangle.

### Weighted kernel perturbation

Let `Q` be the actual input law, and let `K(x), R(x)` be actual finite row laws. Suppose all represented rows on the input support have a common positive integer mass `c`. For an integer row allowance `e(x)`, the premise is

\[
\operatorname{TV}(K(x),R(x))\le e(x)/c.
\]

`kernelPerturbation` proves

\[
\operatorname{TV}(QK,QR)
\le \mathbb E_Q[e(X)/c].
\]

The proof transports each row's event bound through the input weighted sum, then uses the finite event characterization of total variation. `commonCanonical` proves that the common-mass construction agrees with FFBBP's canonical channel law. The conclusion therefore concerns the actual channel output, rather than a separately supplied normalized vector. Duplicate labels and zero input weights are permitted. A changed row carrying zero input probability contributes zero to the allowance.

`kernelTransport` combines this result with the already proved stochastic-channel contraction and the triangle inequality:

\[
\operatorname{TV}(PK,QR)
\le d+\mathbb E_Q[e(X)/c],
\qquad \operatorname{TV}(P,Q)\le d.
\]

This is the conservative contraction coefficient **one**. DEV54's potentially smaller Dobrushin coefficient is not silently substituted into this theorem. The common-denominator representation and row allowance premises must be supplied for the represented finite kernels; the theorem does not validate an external matrix parser or a continuous process's cell-transition semantics.

### Pruning, events and finite histories

`pruneTransport` keeps the target law `P` fixed and conditions only the approximation `Q` on a retained event `B` of positive mass. With discarded approximate mass `r=Q(Bᶜ)`, it proves

\[
\operatorname{TV}(P,Q(\cdot\mid B))\le d+r.
\]

The proof uses the extension's exact discarded-mass identity. It makes no claim that conditioning both laws contracts TV. A regression example explicitly retains a pair for which that different operation amplifies TV by more than a factor of one hundred.

`eventTransport` gives the two subtraction-free event inequalities `P(A) ≤ Q(A)+d` and `Q(A) ≤ P(A)+d`. Together with the ordinary probability bounds, these are equivalent to clipping the interval around `Q(A)` to `[0,1]`.

`iterate` is actual recursive channel application, and `budget` adds per-step allowances. `historyTransport` proves the bound at **every finite horizon** by induction. Its per-step premise compares the two kernels at the current approximate marginal. `kernelPerturbation` can discharge that premise from the common-mass row bounds. `historyEvents` then transports any fixed event at the chosen horizon. These results concern marginals; they do not prove a joint path-law distance or an infinite-horizon limit.

## Coverage of the executable bounds

| Existing calculation | New formal coverage | Remaining distinction |
| --- | --- | --- |
| Normalized finite weight rectangle | Actual event/complement endpoint inequalities | Python implementation equivalence and exhaustive worst-case TV allocator are separate |
| Stochastic transition with changed rows | Actual common-mass row perturbations, weighted by the approximate law; coefficient-one transport | The sharper Dobrushin coefficient is not formalized here |
| Repeated stochastic transitions | All finite marginal horizons under the stated step premises | No full path-law or nonlinear-update theorem |
| Approximation-only pruning | Target-to-pruned-approximation budget using exact discarded mass | Retained approximate mass must be positive |
| Event reporting | Both event inequalities from the TV allowance | Input enclosures and model semantics remain premises |
| Perturbed-likelihood normalization | No new Lean theorem for DEV54's amplification formula | The existing finite derivation and executable regression evidence retain their prior status |

## Verification commands

Run the source/edition integrity controls and exact rational examples:

```bash
python3 -I -B verification/diagnostics/test_dev58_math.py -v
python3 -I -B verification/diagnostics/check_dev58_math.py
```

The nine test methods include source/report mutation refusals, changes to native types and axiom lists, unreviewed direct proof dependencies, finite rectangle extrema, weighted three-state kernel errors, **9,375 direct rational transition/history comparisons**, and the distinction between pruning and conditioning amplification. The synthetic native-record fixtures test only the comparator's refusal behavior; they are never counted as Lean execution.

After the pinned stock library has built, set `RUNNER_TEMP` to a writable temporary directory and run the isolated native edition check. Select the existing directories from Lake's search path explicitly: a minimal import cache can leave unused package library directories unbuilt.

```bash
lake env python3 -I -B - "$RUNNER_TEMP/dev58-mathematics" <<'PY'
import os
from pathlib import Path
import subprocess
import sys

dev58_paths = [
    str(Path(value).resolve())
    for value in os.environ["LEAN_PATH"].split(os.pathsep)
    if value and Path(value).is_dir()
]
if not dev58_paths:
    raise SystemExit("DEV58: no existing Lean library directories")
dev58_command = [
    sys.executable, "-I", "-B",
    "verification/diagnostics/check_dev58_math.py",
    "--native", "--output", sys.argv[1],
]
for dev58_path in dev58_paths:
    dev58_command.extend(["--dependency", dev58_path])
print("DEV58 existing Lean library directories: " + str(len(dev58_paths)), flush=True)
subprocess.run(dev58_command, check=True)
PY
```

The output directory must be unused. Preserve `result.json`, `strict-named.log`, both native inventories and the module logs. The wrapper refuses an empty directory selection; the native checker still requires exactly one built stock FFBBP library, and Lean still rejects any missing required import. The command refuses changed candidate source/report identities and unexpected compiler output. The strict library remains at its existing pin.

The new candidate is a finite mathematical result, not a proof of the Python implementation, continuous-to-atomic approximation, upstream enclosure provenance, scientific qualification or release authorization. Those fields remain false in the edition record.
