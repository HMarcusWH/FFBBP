"""Replay FFBBP covariance, finite-quotient and conditioning checks with RE2."""
import argparse
import ast
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
import json
import math
from pathlib import Path
import subprocess
import sys

import numpy as np


ROOT = Path(__file__).resolve().parents[3]
RE2 = 'd5c6fc410671c50657682a88e606fdebc527e5db'
MODULES = {
    'discover.py': '163c05ac8d31b93261c0d9a2c884bd989cb9e1061d59d590e65302efd8429399',
    'verify.py': 'bb6b89b96df24b1ee022c48ee5f8480b40cb3464704359f838e3ca521232aba4',
    'analysis/spectral.py': 'ac8b4547cace3eb5407604e7cd309046f70713af8210a319481b3700ab87b0e0',
}


def literals(path, content):
    """Read only finite, nonempty rectangular list/tuple numeric literals."""
    for node in ast.walk(ast.parse(content, filename=str(path))):
        if not isinstance(node, (ast.List, ast.Tuple)) or not node.elts:
            continue
        if not all(isinstance(row, (ast.List, ast.Tuple)) and row.elts
                   and len(row.elts) == len(node.elts[0].elts) for row in node.elts):
            continue
        try:
            rows = ast.literal_eval(node)
        except ValueError:
            continue
        if all(type(x) in (int, float) and math.isfinite(x) for row in rows for x in row):
            yield tuple(tuple(map(float, row)) for row in rows)


def inventory(source):
    names = subprocess.check_output(['git', 'ls-files', '-coz', '--exclude-standard', '--', '*.py'],
                                    cwd=ROOT).decode().split('\0')
    repository = [ROOT / x for x in names if x and not x.startswith('verification/encabulator/')]
    cache, matrices, counts = {}, set(), {}
    for label, files in [('repository', repository), ('stage', sorted(source.rglob('*.py')))]:
        occurrences, matches = 0, 0
        for path in files:
            content = path.read_bytes()
            key = sha256(content).digest()
            if key not in cache:
                cache[key] = list(literals(path, content))
            occurrences += len(cache[key])
            matches += bool(cache[key])
            matrices.update(cache[key])
        counts[label] = dict(python_files=len(files), files_with_literals=matches,
                             occurrences=occurrences)
    counts['unique_python_contents'] = len(cache)
    counts['distinct_matrices'] = len(matrices)
    counts['matrices_sha256'] = sha256(json.dumps(sorted(matrices)).encode()).hexdigest()
    return sorted(matrices), counts


def spectral_check(goal, proofs):
    import spectral
    receipt = spectral.propose(goal)
    result = spectral.verify(goal, receipt)
    proofs.append((goal, receipt))
    return result


def inertia(matrix, proofs):
    # A common positive power of two preserves inertia exactly. Keep the
    # reduced numerator and denominator inside RE2's 96-bit input cap.
    exponent = math.frexp(float(np.max(np.abs(matrix))))[1]
    scale = Q(2) ** (40 - exponent)
    exact = [[Q(float(x)) * scale for x in row] for row in matrix]
    if any(max(x.numerator.bit_length(), x.denominator.bit_length()) > 96
           for row in exact for x in row):
        # The extreme cluster controls give a nearly diagonal 2 x 2 product.
        # Avoid rounding its tiny off-diagonal to zero. Prove a whole pencil
        # and check exact membership, with no change to RE2's width limit.
        if len(exact) != 2 or exact[0][0] != exact[1][1] or exact[0][0] <= 0:
            raise ValueError('unsupported wide inertia input')
        t = exact[0][1] / exact[0][0]
        if exact[0][1] != exact[1][0] or abs(t) > Q(1, 2):
            raise ValueError('outside certified pencil')
        result = spectral_check(dict(
            kind='spectral-inertia', interval=['-1/2', '1/2'],
            coefficients=[[['1', '0'], ['0', '1']], [['0', '1'], ['1', '0']]]), proofs)
        if (result['exceptional'] or len(result['openCells']) != 1
                or any(row['inertia'] != [2, 0, 0] for row in result['endpoints'] + result['openCells'])):
            raise ValueError('unresolved pencil inertia')
        return [2, 0, 0]
    values = [[str(x) for x in row] for row in exact]
    goal = dict(kind='spectral-inertia', interval=['0', '1'], coefficients=[values])
    return spectral_check(goal, proofs)['endpoints'][0]['inertia']


def covariance(rows, proofs, counts, failures):
    from ffbbp.common import Refusal
    from ffbbp.observations import checked_psd
    from ffbbp.u07_count_laws import _cox_psd

    matrix = np.asarray(rows)
    symmetric = np.array_equal(matrix, matrix.T)
    valid = symmetric and inertia(matrix, proofs)[1] == 0
    counts['symmetric' if symmetric else 'asymmetric'] += 1
    counts['valid' if valid else 'invalid'] += 1
    try:
        checked_psd(matrix, 'literal')
        admitted = True
    except Refusal:
        admitted = False
    if admitted != valid:
        failures.append(('checked_psd', rows))
    if len(rows) <= 3:
        counts['cox'] += 1
        if _cox_psd(matrix) != valid:
            failures.append(('_cox_psd', rows))


def projections(rows, proofs, counts, failures):
    from ffbbp.common import NumericInconclusive
    from ffbbp.geometry import SignatureMap

    # Synthetic Jacobians use each matrix, with one bounded output per row.
    j = np.asarray(rows)
    if len(j) > len(j[0]):
        j = j.T
    scale = np.max(np.abs(j), axis=1, keepdims=True)
    j = j / np.where(scale == 0, 1, scale)
    d = j.shape[1]
    signature = SignatureMap((0.,)*d, (1.,)*d, tuple(map(tuple, j)), (1.,)*d, 5., 'audit')
    for label, noise in [('identity', np.eye(d)), ('common', np.ones((d, d)))]:
        # Use the covariance represented by the actual binary64 products.
        # Rank deficiency of an exact Gram matrix can make the rounded
        # product indefinite. Such a result must be inconclusive.
        expected = j @ noise @ j.T
        different = expected != expected.T
        expected[different] = .5 * expected[different] + .5 * expected.T[different]
        valid = inertia(expected, proofs)[1] == 0
        counts[label + ('_psd' if valid else '_indefinite')] += 1
        try:
            _, answer = signature.transform([0.]*d, noise)
            agrees = valid and np.array_equal(answer, expected)
        except NumericInconclusive:
            agrees = not valid
        if not agrees:
            failures.append(('signature_' + label, rows))


def partitions(n):
    if n == 1:
        yield (0,)
    else:
        for prefix in partitions(n-1):
            for block in range(max(prefix)+2):
                yield (*prefix, block)


def quotients(rows, proofs, counts, failures):
    import discover
    import verify
    from ffbbp.finite_quotient import check_quotient

    # Build rational test kernels from nonnegative rows with nonzero mass.
    n = len(rows)
    states = range(n)
    kernel = {}
    for i, row in enumerate(rows):
        values = list(map(Q, row))
        total = sum(values)
        if min(values) < 0 or not total:
            return
        kernel[i] = {k: v / total for k, v in enumerate(values)}
    counts['kernels'] += 1
    transpose = [[kernel[k][i] for k in states] for i in states]
    for labels in partitions(n):
        blocks = range(max(labels)+1)
        # One output per block. The transposed action gives each state's
        # probability of reaching that block. Closure preserves lumpability.
        outputs = [[Q(label == block) for label in labels] for block in blocks]
        problem = dict(kind='quotient', dimension=n, operators=[[list(map(str, r)) for r in transpose]],
                       outputs=[list(map(str, r)) for r in outputs])
        receipt = discover.quotient(outputs, [transpose], n, discover.Work(1_000_000, 16384), [])
        proof = discover.pack(problem, receipt)
        if verify.verify(problem, proof)['status'] != 'accepted':
            raise ValueError('unverified quotient')
        proofs.append((problem, proof))
        valid = len(receipt['basis']) == len(blocks)
        counts['lumpable' if valid else 'not_lumpable'] += 1
        report = check_quotient(states, kernel, {i: {'constant': 1} for i in states},
                                dict(enumerate(labels)))['baseline']
        # The RE2 action is the transpose of the reduced Markov kernel.
        expected = None
        if valid:
            action = receipt['actions'][0]
            expected = {str(i): {str(k): str(action[k][i]) for k in blocks} for i in blocks}
        if report['passes'] != valid or report['reduced_transition_if_valid'] != expected:
            failures.append(('finite_quotient', rows, labels))


def condition(proofs, failures):
    from ffbbp.kalman import filter_smooth

    cases = []
    for power in (32, 54, 60, 90):
        prior, noise = 2**power, Q(1, 2**power)
        # Joint covariance of (observation, state). The Schur complement
        # is the posterior variance and the solve gives the gain.
        joint = [[str(1 + noise), '1'], ['1', '1']]
        goal = dict(kind='spectral-schur-germ', base='0', coefficients=[joint])
        point = spectral_check(goal, proofs)['point']
        mean = float(prior * (1 - Q(point['vector'][0])))
        variance = float(Q(point['schur']))
        result = filter_smooth([[np.nan], [0.]], [[1.]], [[0.]], [[1.]],
                               [[float(noise)]], [prior], [[1.]])
        ok = (np.array_equal(result['mean'][:, 0], [mean, mean]) and
              np.allclose(result['covariance'][:, 0, 0], variance, rtol=2e-15, atol=0))
        cases.append(dict(power=power, exact_variance=point['schur'], expected_mean=mean,
                          observed_means=result['mean'][:, 0].tolist(),
                          observed_variances=result['covariance'][:, 0, 0].tolist(),
                          agrees=bool(ok)))
        if not ok:
            failures.append(('kalman', power))
    return cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, type=Path)
    parser.add_argument('--re2', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    parser.add_argument('--proofs', type=Path, help='optional full RE2 input/receipt pairs, JSON lines')
    args = parser.parse_args()
    tool = args.re2.resolve() / 'companions/discovery'
    for name, digest in MODULES.items():
        if sha256((tool / name).read_bytes()).hexdigest() != digest:
            raise ValueError('RE2 input mismatch for ' + name)
    source = args.source.resolve()
    if not (source / 'ffbbp/__init__.py').is_file():
        raise ValueError('supply the staged FFBBP source directory')
    sys.path[:0] = [str(tool), str(tool / 'analysis'), str(source)]
    import ffbbp
    if Path(ffbbp.__file__).resolve().parent != source / 'ffbbp':
        raise ValueError('wrong FFBBP import path')
    matrices, counts = inventory(source)
    proofs, failures = [], []
    cov, transforms, kernels = Counter(), Counter(), Counter()
    for rows in matrices:
        projections(rows, proofs, transforms, failures)
        if len(rows) == len(rows[0]):
            covariance(rows, proofs, cov, failures)
            if len(rows) > 1:
                quotients(rows, proofs, kernels, failures)
    cases = condition(proofs, failures)
    payload = ''.join(json.dumps(p, sort_keys=True, separators=(',', ':')) + '\n' for p in proofs)
    if args.proofs:
        args.proofs.write_text(payload, encoding='utf-8')
    implementations = {name: sha256((source / 'ffbbp' / (name + '.py')).read_bytes()).hexdigest()
                       for name in ('geometry', 'kalman', 'finite_quotient', 'observations', 'u07_count_laws')}
    results = dict(re2=RE2, runtime=ffbbp.__version__, implementations=implementations,
                   inventory=counts, covariance=cov, projections=transforms,
                   finite_quotient=kernels, kalman=cases, verified=len(proofs),
                   proofs_sha256=sha256(payload.encode()).hexdigest(),
                   mismatches=Counter(f[0] for f in failures), examples=failures[:3])
    args.out.write_text(json.dumps(results, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    if failures:
        raise SystemExit(f'{len(failures)} mismatches, see {args.out}')


if __name__ == '__main__':
    main()
