"""Reproduce the exact S7 quotient, mask audit and sub-ULP regression offline."""
import argparse
from collections import defaultdict
from dataclasses import replace
from fractions import Fraction as Q
from hashlib import sha256
from itertools import product
import json
from math import lcm
from pathlib import Path
import subprocess
import sys
from time import perf_counter

RE2 = 'd5c6fc410671c50657682a88e606fdebc527e5db'
RE3 = 'aeeec0fb397c9024d988d3e2b786302a06c00d27'
FILES = {
    'companions/discovery/discover.py': '163c05ac8d31b93261c0d9a2c884bd989cb9e1061d59d590e65302efd8429399',
    'companions/discovery/verify.py': 'bb6b89b96df24b1ee022c48ee5f8480b40cb3464704359f838e3ca521232aba4',
    'v3/__init__.py': '61bed927a5d82dcc2eaccf0cef676f2b3baa982aee258bf29acfd73730881245',
    'v3/atlas/__init__.py': '60b03dceaa11417c0b05bbb87724dc0d0096216ad5d9726659e5153b9ba65515',
    'v3/atlas/audit.py': 'd94107a13180420dd78ed34bde6c9610e7529cf7c2e2662cadfe6ea05d92d5ee',
    'v3/atlas/canonical.py': '82966e0ff5f2abb1c10a1357117bf05f9249af2f3a509c4a1b258c146fb14ebf',
    'v3/atlas/sealed.py': '73bc828b8bc244b4ec9b54a22da202e2648d5ffecc21f700ed29c14158dcaf67',
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def independent(pivots, values):
    """Retain a subset of the original vectors, using only exact rationals."""
    v = list(map(Q, values))
    for j in sorted(pivots):
        v = [x - v[j]*y for x, y in zip(v, pivots[j], strict=True)]
    for j, x in enumerate(v):
        if x:
            pivots[j] = [y / x for y in v]
            return True
    return False


def operators(a, b):
    # A row after a word has mass P_a(word) - P_b(word) because T 1 = 1.
    require(a.symbols == b.symbols and a.measure == b.measure, 'incompatible laws')
    ops = []
    for j in range(len(a.symbols)):
        rows = []
        for model, before, after in ((a, 0, len(b.initial)), (b, len(a.initial), 0)):
            for transition, emissions in zip(model.transition, model.emissions, strict=True):
                values = [Q(emissions[j]) * value for value in transition]
                rows.append([Q(0)]*before + values + [Q(0)]*after)
        ops.append(rows)
    return ops


def quotient(args, label, a, b, timing):
    from ffbbp.e7_s7_automaton import equivalence_exact
    from ffbbp.e7_s7_history_reference import complete_history_probability as history

    ops = operators(a, b)
    start = [*a.initial, *(-v for v in b.initial)]
    pivots = {}
    subset = [j for j, op in enumerate(ops) if independent(pivots, sum(op, []))]
    require(0 < len(subset) <= 6, 'operator basis outside RE2 limit')
    problem = dict(kind='quotient', dimension=len(start), outputs=[list(map(str, start))],
                   operators=[[list(map(str, row)) for row in ops[j]] for j in subset])
    p, q = (args.out / (label + suffix) for suffix in ('.problem.json', '.proof.json'))
    p.write_text(json.dumps(problem, sort_keys=True) + '\n')
    for tool, rest, goal in (('discover', ['--write-evidence', q], 'candidate'), ('verify', [q], 'accepted')):
        begin = perf_counter()
        run = subprocess.run([sys.executable, '-I', '-B', args.re2 / 'companions/discovery' / (tool + '.py'),
                              p, *rest], capture_output=True, check=True, timeout=60)
        timing[tool] += perf_counter() - begin
        require(json.loads(run.stdout)['status'] == goal, f'{tool} failed on {label}')

    # Verify the application-specific reduction as well as RE2's smaller problem.
    proof = json.loads(q.read_text())
    cert = proof['certificate']
    basis = [list(map(Q, row)) for row in cert['basis']]
    span, words = {}, []
    for row, origin in zip(basis, cert['origins'], strict=True):
        require(independent(span, row), 'dependent rows')
        word = () if origin[0] == 'output' else words[origin[1]] + (a.symbols[subset[origin[2]]],)
        words.append(word)
        gap = history(a, word) - history(b, word) if word else 0
        require(sum(row) == gap, 'complete history disagrees with basis')
    require(not independent(span, start), 'initial row outside quotient')
    for op, row in product(ops, basis):
        child = [sum(x*y for x, y in zip(row, col, strict=True)) for col in zip(*op)]
        require(not independent(span, child), 'uncovered original symbol')
    witness = next((w for w, row in zip(words, basis) if sum(row)), None)
    comparison = equivalence_exact(a, b)
    equal = comparison['status'] == 'EXACT_EQUALITY'
    if label == 'tiny-gap' and args.expect == 'original':
        require(equal and witness is not None, 'expected original false equality')
    else:
        require(equal == (witness is None), f'unexpected FFBBP decision for {label}')
    if not equal:
        require(comparison['status'] == 'PROVED_DISTINCT_BY_OBSERVABLE_WITNESS', 'incomplete comparison')
        word = comparison['word']
        require(history(a, word) - history(b, word) == Q(comparison['signed_gap']) != 0,
                'FFBBP witness did not reproduce')
    return dict(symbols=len(ops), operators=len(subset), rank=len(basis),
                problem_sha256=proof['problem_sha256'], certificate_sha256=digest(q),
                first_gap=str(history(a, witness)-history(b, witness)) if witness else None,
                witness_length=len(witness) if witness else None,
                runtime_status=comparison['status'])


def mask_key(mask):
    return (sum(mask[:2]), sum(mask[2:]), sum(x*y for x, y in zip(mask[:2], mask[2:])))


def swap(symbol):
    return symbol[1], symbol[0], symbol[3], symbol[2]


def exact_schedules(a, b):
    """Enumerate all words up to length three. Carry integer numerators between steps."""
    ops = operators(a, b)
    scale = lcm(*(x.denominator for m in ops for row in m for x in row))
    require(a.initial == b.initial == (Q(1, 2), Q(1, 2)), 'unexpected S7 prior')
    blocks = []
    for y, matrix in zip(a.symbols, ops, strict=True):
        mask = ''.join('0' if x is None else '1' for x in y)
        entries = [int(matrix[i][j]*scale) for i in range(4) for j in range(4) if i//2 == j//2]
        blocks.append((mask, *entries))
    sums = defaultdict(lambda: [0, 0, 0, 0])

    def visit(prefix, x, y, u, v):
        for key, aa, ab, ba, bb, cc, cd, dc, dd in blocks:
            word = prefix + (key,)
            i, j, k, l = x*aa+y*ba, x*ab+y*bb, u*cc+v*dc, u*cd+v*dd
            item = sums[word]
            item[0] += i+j
            item[1] += k+l
            item[2] += abs(i+j-k-l)
            item[3] += 1
            if len(word) < 3:
                visit(word, i, j, k, l)

    visit((), 1, 1, 1, 1)
    tv = {}
    for word, (ma, mb, gap, count) in sums.items():
        require(ma == mb == 2*scale**len(word), 'fixed-mask normalization failed')
        require(count == 2**sum(m.count('1') for m in word), 'missing events')
        tv[word] = Q(gap, 2*ma)
    return tv


def masks(a, b, timing):
    from v3.atlas.audit import audit
    from ffbbp.e7_s7_automaton import exact_one_epoch_tv, probability_forward, binary_symbols

    available = {''.join(map(str, bits)): tuple(map(bool, bits)) for bits in product(range(2), repeat=4)}
    for m, n in product(available.values(), repeat=2):
        require((mask_key(m) == mask_key(n)) == (m == n or m == swap(n)), 'key does not identify an orbit')
    for model in (a, b):
        for row in model.emissions:
            table = dict(zip(model.symbols, row, strict=True))
            require(all(table[y] == table[swap(y)] for y in table), 'emission symmetry broken')
    begin = perf_counter()
    tv = exact_schedules(a, b)
    timing['integer_enumeration'] += perf_counter() - begin
    symbols = {k: binary_symbols(4, (m,)) for k, m in available.items()}
    for word, value in tv.items():
        if len(word) == 1:
            require(exact_one_epoch_tv(a, b, available[word[0]]) == value, 'one-epoch discrepancy')
        if len(word) == 2:
            forward = sum(abs(probability_forward(a, w)-probability_forward(b, w))
                          for w in product(*(symbols[m] for m in word))) / 2
            require(forward == value, 'two-epoch discrepancy')
    results = {}
    for horizon in (1, 2, 3):
        records = [dict(id='/'.join(word), keys=[mask_key(available[m]) for m in word], tv=str(value))
                   for word, value in sorted(tv.items()) if len(word) == horizon]
        require(len(records) == 16**horizon, 'schedule coverage')
        results[horizon] = dict(schedules=len(records), events=81**horizon)
        for key, project in [('active', lambda k: sum(k[:2])), ('counts', lambda k: list(k[:2])),
                             ('paired', list), ('unordered', list)]:
            def group(record):
                seq = [project(k) for k in record['keys']]
                return sorted(seq) if key == 'unordered' else seq

            begin = perf_counter()
            result = audit(records, group, lambda r: r['tv'])
            timing['atlas'] += perf_counter() - begin
            results[horizon][key] = {k: result[k] for k in ('groups', 'colliding_groups')}
        require(results[horizon]['paired'] == dict(groups=10**horizon, colliding_groups=0),
                'symmetry key lost a distinction')
    require(tv[('1010',)] == Q(1, 16) and tv[('1001',)] == Q(1, 8), 'probe example changed')
    unordered = {}
    for seq, value in sorted(tv.items()):
        key = tuple(sorted(seq))
        if key in unordered and unordered[key]['tv'] != str(value):
            order_witness = [unordered[key], dict(schedule=seq, tv=str(value))]
            break
        unordered[key] = dict(schedule=seq, tv=str(value))
    else:
        raise ValueError('missing temporal counterexample')
    return dict(horizons=results, swap_entries=4*len(a.symbols), order_witness=order_witness,
                one_epoch={k: str(tv[(k,)]) for k in sorted(available)})


def run(args):
    for rel, expected in FILES.items():
        path = (args.re3 if rel.startswith('v3/') else args.re2) / rel
        require(digest(path) == expected, 'tool changed: ' + rel)
    sys.path[:0] = [str(args.source), str(args.re3)]
    from ffbbp import e7_s7_automaton as hmm
    from ffbbp.e7_s7_causal_counterexample import construct_worlds
    from v3.atlas import audit
    require(Path(hmm.__file__).resolve().is_relative_to(args.source), 'foreign runtime')
    require(Path(audit.__file__).resolve().is_relative_to(args.re3), 'foreign RE3')
    timing = defaultdict(float)
    start = perf_counter()
    a, b = construct_worlds(True)
    cases = {'Y': construct_worlds(False), 'YZ': (a, b)}
    for bits in product(range(2), repeat=4):
        m = tuple(map(bool, bits))
        ys = hmm.binary_symbols(4, (m,))
        def restrict(model):
            rows = tuple(tuple(row[model.symbols.index(y)] for y in ys) for row in model.emissions)
            return replace(model, symbols=ys, emissions=rows)
        cases[''.join(map(str, bits))] = (restrict(a), restrict(b))

    def coin(p):
        return hmm.RationalObservationHMM('coin', 'binary', ('s',), (1,), ((1,),), ((0,), (1,)), ((1-p, p),))

    cases['tiny-gap'] = (coin(Q(1, 2)), coin(Q(1, 2) + Q(1, 2**60)))
    quotients = {name: quotient(args, name, *pair, timing) for name, pair in cases.items()}
    require(quotients['tiny-gap']['first_gap'] == str(Q(1, 2**60)), 'wrong sub-ULP witness')
    result = dict(re2=RE2, re3=RE3, quotients=quotients, masks=masks(a, b, timing))
    timing['after_imports'] = perf_counter() - start
    path = args.out / 'results.json'
    path.write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    expected = Path(__file__).with_name('expected.json')
    if args.expect == 'corrected':
        require(path.read_bytes() == expected.read_bytes(), 'corrected receipt drift')
    else:
        require(digest(path) == '23b27ac711253e5f3591e1193d153e7b158e57ab040b789ea0609dde81a1bba5',
                'original receipt drift')
    for suffix in ('problem', 'proof'):
        receipt = f'tiny-gap.{suffix}.json'
        require((args.out / receipt).read_bytes() == (expected.parent / receipt).read_bytes(),
                'sub-ULP counterexample changed')
    print(json.dumps(dict(profile=args.expect, result_sha256=digest(path), seconds=dict(timing)), sort_keys=True))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('re2', 're3', 'source', 'out'):
        parser.add_argument('--'+name, type=lambda s: Path(s).resolve(), required=True)
    parser.add_argument('--expect', choices=['original', 'corrected'], default='corrected')
    options = parser.parse_args()
    options.out.mkdir(parents=True, exist_ok=False)
    run(options)
