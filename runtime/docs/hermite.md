# G127 · Exact standard-normal quadrature moments

The six distinct one-dimensional orders used by the eleven U07 campaign cases are 24, 36, 48, 72, 80 and 120. The records cover 760 exact moment matches and 6 signed first deficits. The 2D tensor cases use the one-dimensional identity on each standard Gaussian coordinate before the affine map.

## Proof

Let \(X\sim N(0,1)\). Use monic probabilists’ Hermite polynomials \(H_0=1\), \(H_1=x\), \(H_{j+1}=xH_j-jH_{j-1}\). By differentiating the recurrence, \(H'_j=jH_{j-1}\). Gaussian integration by parts gives \(E[H_{j+1}(X)P(X)]=E[H_j(X)P'(X)]\) for any polynomial \(P\). Hence \(H_j\) is orthogonal to lower degrees and has squared norm \(j!\).

Truncate multiplication by \(x\) to the span of \(H_0,\ldots,H_{q-1}\). In the orthonormal basis the matrix \(J\) has zero diagonal and off-diagonal entries \(\sqrt{j}\), \(1\le j<q\). Its characteristic polynomial is \(H_q\) by the tridiagonal determinant recurrence. A nonzero eigenvector must have a nonzero first coordinate, since the first and successive rows would otherwise force all coordinates to vanish. Symmetry and this recurrence imply simple real eigenvalues. The squares of normalized eigenvectors' first coordinates are positive weights summing to one. The spectral theorem gives the mathematical quadrature moments \(Q_q(x^k)=e_0^T J^k e_0\).

In the monic basis one upward step has weight 1 and a downward step from height \(j\) has weight \(j\). The coefficient of \(H_0\) remains unchanged by the basis normalization. Without truncation that coefficient is \(E[X^k]\). A walk from height 0 back to 0 needs at least \(2q\) steps to visit the omitted height \(q\). At exactly \(2q\), only the walk with all upward steps first reaches that height and returns. Its weight is \(q!\). Therefore

\[
E[X^k]-Q_q(x^k)=
\begin{cases}
0 & 0\le k<2q,\\
q! & k=2q.
\end{cases}
\]

The sign is Gaussian minus rule. No rule on at most \(q\) points can match every degree through \(2q\). The square of the product of linear factors for the distinct nodes has degree at most \(2q\), vanishes at every node and has strictly positive Gaussian integral.

## Finite computational evidence

The integer core uses two calculations. One propagates the monic-basis walks. The other reduces powers modulo \(H_q\) and integrates the remainders using the standard-normal moment recurrence. These remainders agree with the original powers at every quadrature node, and have degree below \(q\). The checker verifies orthogonality coefficient by coefficient and rejects a different normalization, changed degree, reversed deficit or altered witness. Large integers are written as decimal strings. The SHA-256 digests cover compact JSON integer arrays in ascending degree order. Recompute from the package root with

```sh
PYTHONPATH=source python3 source/scripts/advance_hermite.py --output /tmp/hermite.json
PYTHONPATH=source python3 -m unittest discover -s tests -p test_hermite.py -v
```

The integer core uses only the Python standard library. The campaign binding imports the real U07 policies and their existing dependencies. This evidence concerns exact mathematical nodes and weights. Floating-point nodes, weights, evaluation error and the remainder for nonpolynomial likelihoods require separate bounds. The code is a finite integer check with an accompanying derivation, outside the Lean proof inventory.
