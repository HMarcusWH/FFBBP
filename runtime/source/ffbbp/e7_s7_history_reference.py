"""Independently structured complete-history oracle for small rational HMMs.

This source does not import, call, or reuse the forward/automaton algorithms.
It accepts the typed law coefficients only, enumerates every hidden path,
and sums the joint mass exactly. It is not independent empirical sensor truth.
"""
from __future__ import annotations
from fractions import Fraction
from itertools import product


def complete_history_probability(model, observations, *, max_paths=4096):
    if not observations:
        raise ValueError('nonempty history required')
    n = len(model.initial)
    horizon = len(observations)
    if type(max_paths) is not int or max_paths < 1 or n**horizon > max_paths:
        raise ValueError('HISTORY_WORK_BUDGET_REFUSAL')
    lookup = {symbol: j for j, symbol in enumerate(model.symbols)}
    words = []
    for x in observations:
        key = tuple(x)
        if key not in lookup:
            raise ValueError('observation not in the declared finite law')
        words.append(lookup[key])
    total = Fraction(0)
    for hidden_history in product(range(n), repeat=horizon):
        mass = model.initial[hidden_history[0]]
        for t, s in enumerate(hidden_history):
            mass *= model.emissions[s][words[t]]
            if t:
                mass *= model.transition[hidden_history[t-1]][s]
        total += mass
    return total
