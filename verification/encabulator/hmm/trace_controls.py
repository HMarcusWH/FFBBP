"""Cross-check exact equivalence with complete hidden histories through the dimension bound."""
import argparse
from collections import Counter
from fractions import Fraction as Q
from itertools import combinations_with_replacement, product
import json
from pathlib import Path
import sys


def require(condition, message):
    if not condition:
        raise ValueError(message)


def exercise(source):
    sys.path.insert(0, str(source))
    from ffbbp import e7_s7_automaton as hmm
    from ffbbp import e7_s7_history_reference as oracle

    for module in (hmm, oracle):
        require(Path(module.__file__).resolve().is_relative_to(source), 'foreign runtime')
    symbols = ((None,), (0,), (1,))
    require(hmm.binary_symbols(1) == symbols, 'missing a fixed availability event')
    words = [w for n in (1, 2, 3) for w in product(symbols, repeat=n)]

    def law(p, q, ab, ba):
        return hmm.RationalObservationHMM(
            'two-state', 'binary', ('A', 'B'), (Q(1, 2), Q(1, 2)), ((1-ab, ab), (ba, 1-ba)),
            symbols, ((1, 1-p, p), (1, 1-q, q)))

    def check_history(model):
        values = [oracle.complete_history_probability(model, w) for w in words]
        require(values == [hmm.probability_forward(model, w) for w in words], 'history mismatch')
        return dict(zip(words, values, strict=True))

    def compare(a, b):
        # The signed pair has dimension four. Starting at rank one, the span
        # through successive lengths either stabilizes or gains a dimension.
        # Thus a nonzero output, if one exists, occurs by length three.
        first = next((w for w in words if rows[a][w] != rows[b][w]), None)
        result = hmm.equivalence_exact(a, b)
        if first is None:
            require(result['status'] == 'EXACT_EQUALITY' and result['all_finite_horizons'],
                    'expected all-horizon equality')
            return 0
        require(result['status'] == 'PROVED_DISTINCT_BY_OBSERVABLE_WITNESS',
                'missed distinguishing event')
        witness = tuple(map(tuple, result['word']))
        require(len(first) == len(witness) == result['length'], 'nonminimal horizon')
        require(rows[a][witness] - rows[b][witness] == Q(result['signed_gap']) != 0,
                'witness does not reproduce')
        return len(first)

    half = Q(1, 2)
    laws = [law(p, q, ab, ba) for p, q in product((0, half, 1), repeat=2)
            for ab, ba in ((0, 0), (1, 1), (half, half), (Q(1, 3), half))]
    rows = {m: check_history(m) for m in laws}
    counts = Counter(compare(a, b) for a, b in combinations_with_replacement(laws, 2))
    report = dict(grid=dict(laws=len(laws), words_per_law=len(words),
                            history_checks=len(rows)*len(words), pairs_including_self=counts.total(),
                            all_horizons=counts[0], first_difference_1=counts[1],
                            first_difference_2=counts[2], first_difference_3=counts[3]))

    # A switching noiseless bit versus a constant hidden bit read with error.
    # This pair attains the three-step bound on two-state models.
    a = law(0, 1, Q(3, 8), Q(3, 8))
    b = law(Q(1, 4), Q(3, 4), 0, 0)
    rows.update({m: check_history(m) for m in (a, b)})
    require(compare(a, b) == 3, 'expected a first difference at three epochs')
    report['two_state_limit'] = hmm.equivalence_exact(a, b)

    # A deterministic pulse first appears in state 12. Eleven unavailable
    # epochs still advance physical time. No exponential enumeration needed.
    n = 12
    a = hmm.RationalObservationHMM(
        'pulse', 'binary', tuple(map(str, range(n))), (1,)+(0,)*(n-1),
        tuple(tuple(int(j == min(i+1, n-1)) for j in range(n)) for i in range(n)),
        symbols, ((1, 1, 0),)*(n-1)+((1, 0, 1),))
    b = hmm.RationalObservationHMM('constant', 'binary', ('s',), (1,), ((1,),), symbols, ((1, 1, 0),))
    result = hmm.equivalence_exact(a, b)
    require(result['word'] == [[None]]*11+[[0]] and result['signed_gap'] == '-1',
            'wrong delayed witness')
    require(result['rank_before_witness'] == n, 'rank counts the witness itself')
    report['delayed_pulse'] = result
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, type=Path)
    actual = exercise(parser.parse_args().source.resolve())
    rendered = json.dumps(actual, indent=2, sort_keys=True) + '\n'
    sys.stdout.write(rendered)
    require(rendered == Path(__file__).with_name('trace-coverage.json').read_text(),
            'trace coverage drift')
