"""Binary64 reports for the already-computed exact R4 pair (Q, V).

Only the display arithmetic is shared. Each solver still obtains its rational
likelihood polynomial, Poisson void rate and posterior by its original route.
"""
from decimal import Context, Decimal, MAX_EMAX, MIN_EMIN, ROUND_CEILING, ROUND_FLOOR
from fractions import Fraction
from math import isfinite

from .model import ModelError


def _divide(ctx: Context, x: Fraction) -> Decimal:
    return ctx.divide(Decimal(x.numerator), Decimal(x.denominator))


def _log_bounds(q: Fraction, v: Fraction, down: Context, up: Context):
    a, b = _divide(down, q), _divide(up, q)
    # Decimal ln and exp round to nearest even independently of the context's
    # rounding mode. Widen each endpoint by one decimal step. log(1) is exact.
    lo = down.next_minus(down.ln(a)) if a != 1 else Decimal(0)
    hi = up.next_plus(up.ln(b)) if b != 1 else Decimal(0)
    return (down.subtract(lo, _divide(up, v)), up.subtract(hi, _divide(down, v)))


def displays(q: Fraction, v: Fraction) -> tuple[float, float]:
    """Enclose log(Q) - V before converting either output to binary64."""
    if q <= 0:
        raise ModelError('ZERO_EVIDENCE_REFUSE')
    if q == 1 and not v:
        return 1.0, 0.0
    for digits in (48, 96, 192, 384, 768, 1536):
        down = Context(prec=digits, Emin=MIN_EMIN, Emax=MAX_EMAX, rounding=ROUND_FLOOR)
        up = down.copy()
        up.rounding = ROUND_CEILING
        lo, hi = _log_bounds(q, v, down, up)
        log_value = float(lo)
        if log_value != float(hi):
            continue
        if not isfinite(log_value):
            raise ModelError('EVIDENCE_LOG_OUT_OF_RANGE')
        if not v:
            # Keep exact binary midpoint ties. With no clutter the R4
            # polynomial is itself a probability.
            return float(q), log_value
        # exp(-800) < 2**-1075, half the least positive binary64 number.
        if hi < -800:
            return 0.0, log_value
        lower = float(down.next_minus(down.exp(lo)))
        upper = float(up.next_plus(up.exp(hi)))
        if lower == upper:
            return lower, log_value
    raise ModelError('EVIDENCE_ROUNDING_BUDGET_EXCEEDED')
