"""Poisson overflow atom for finite, positive N29 count rates."""
import math
import sys


def poisson_two_or_more(rate: float) -> float:
    """Return P(N >= 2), refusing loss of the positive binary64 mass.

    For 0 < r <= 1, factor out exp(-r)*r²/2 and sum the remaining positive
    series backwards. After k=20 the omitted fraction relative to the first
    term is at most (2/21!) / (1 - 1/22) < 4.2e-20. This bounds truncation
    alone. For r > 1 the complement is at least 1 - 2/e.
    """
    if not math.isfinite(rate) or rate <= 0:
        raise ValueError("invalid count rate")
    if rate <= 1:
        series = 1.0
        for k in range(20, 2, -1):
            series = 1.0 + (rate / k) * series
        probability = (rate * rate) * (0.5 * math.exp(-rate) * series)
    else:
        probability = 1.0 - (1.0 + rate) * math.exp(-rate)
    if not sys.float_info.min <= probability < 1:
        raise ValueError("unresolved censored count tail")
    return probability
