"""The witness row is independent of every preceding zero-mass row."""
from ffbbp.e7_s7_automaton import RationalObservationHMM, binary_symbols, equivalence_exact


def test_rank_before_witness_excludes_the_distinguishing_row():
    # A pulse arrives only in state 12. First come the initial row and
    # eleven shifted rows. None of the first eleven masks need to be active.
    n = 12
    a = RationalObservationHMM(
        'pulse', 'single', tuple(map(str, range(n))), (1,)+(0,)*(n-1),
        tuple(tuple(int(j == min(i+1, n-1)) for j in range(n)) for i in range(n)),
        binary_symbols(1), ((1, 1, 0),)*(n-1)+((1, 0, 1),))
    b = RationalObservationHMM(
        'constant', 'single', ('s',), (1,), ((1,),), binary_symbols(1), ((1, 1, 0),))
    result = equivalence_exact(a, b)
    assert result['word'] == [[None]]*11+[[0]]
    assert result['signed_gap'] == '-1'
    assert result['rank_before_witness'] == n
