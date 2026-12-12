"""Exact-rational validated enclosures of the *ideal real* exp/sigmoid law.

This does NOT certify binary64 `math.exp` implementations. Exact decimal literals
are interpreted as rationals; finite Taylor tails enclose the mathematical
real exponential and all subsequent interval arithmetic uses Fraction.
"""
from __future__ import annotations
from dataclasses import dataclass
from fractions import Fraction as Q
from math import floor, ceil

class CertificateRefusal(ValueError):
    pass


def rational_decimal(x):
    if isinstance(x, bool):
        raise CertificateRefusal('booleans are not rational model parameters')
    if isinstance(x, Q):
        return x
    if isinstance(x, int):
        return Q(x)
    if isinstance(x, str):
        return Q(x)
    # Never interpret a binary64 input as exact arithmetic; the caller must
    # deliberately use the canonical decimal representation in the source.
    raise CertificateRefusal('use explicitly pinned decimal-string rational parameters')


@dataclass(frozen=True)
class IR:
    low: Q
    high: Q
    def __post_init__(self):
        if self.low > self.high:
            raise CertificateRefusal('reversed interval')
    @staticmethod
    def exact(value):
        x = rational_decimal(value)
        return IR(x, x)
    def __add__(self, other):
        other = as_interval(other)
        return IR(self.low+other.low, self.high+other.high)
    __radd__ = __add__
    def __neg__(self):
        return IR(-self.high,-self.low)
    def __sub__(self, other):
        return self + (-as_interval(other))
    def __rsub__(self,other):
        return as_interval(other) + (-self)
    def __mul__(self,other):
        other = as_interval(other)
        vals = (self.low*other.low, self.low*other.high,
                self.high*other.low, self.high*other.high)
        return IR(min(vals),max(vals))
    __rmul__=__mul__
    def inverse(self):
        if self.low <= 0 <= self.high:
            raise CertificateRefusal('interval denominator straddles zero')
        return IR(1/self.high,1/self.low)
    def __truediv__(self,other):
        return self * as_interval(other).inverse()
    def __rtruediv__(self,other):
        return as_interval(other) * self.inverse()
    def width(self):
        return self.high-self.low


def as_interval(value):
    return value if isinstance(value,IR) else IR.exact(value)


def exp_enclosure(x, *, terms=36):
    """Proven exp(x) interval using positive Taylor series and geometric tail.

    For x>=0, the first omitted term t_(N+1) bounds the remainder below;
    subsequent term ratios <= x/(N+2), yielding upper R <= t_(N+1)/(1-r).
    For negative x, apply the strictly positive reciprocal enclosure.
    """
    x=rational_decimal(x)
    if type(terms) is not int or not 20<=terms<=80:
        raise CertificateRefusal('declared finite Taylor terms must be 20..80')
    if abs(x)>Q(6):
        raise CertificateRefusal('exp input outside certified small-parameter profile')
    if x<0:
        return exp_enclosure(-x,terms=terms).inverse()
    term=Q(1); partial=term
    for k in range(1,terms+1):
        term*=x/k
        partial+=term
    rem_first=term*x/(terms+1)
    ratio=x/(terms+2)
    if ratio>=1:
        raise CertificateRefusal('Taylor remainder ratio not bounded')
    return IR(partial,partial+rem_first/(1-ratio))


def sigmoid_enclosure(x, *, terms=36):
    x=rational_decimal(x)
    if x<0:
        return IR.exact(1)-sigmoid_enclosure(-x,terms=terms)
    ex=exp_enclosure(x,terms=terms)
    # x/(1+x) is strictly monotone for x>0.
    return IR(ex.low/(1+ex.low),ex.high/(1+ex.high))


def abs_enclosure(v):
    v=as_interval(v)
    if v.low>0:
        return v
    if v.high<0:
        return IR(-v.high,-v.low)
    return IR(Q(0),max(-v.low,v.high))


def outward_decimal(v, digits=12):
    """Produce exact coarse rational enclosure, rounding OUTWARDS."""
    v=as_interval(v)
    if type(digits) is not int or not 6<=digits<=18:
        raise CertificateRefusal('invalid decimal enclosure scale')
    factor=10**digits
    low=(v.low.numerator*factor)//v.low.denominator
    high=-((-v.high.numerator*factor)//v.high.denominator)
    return {'lower':f'{low}/{factor}','upper':f'{high}/{factor}',
            'lower_decimal':f'{low/factor:.{digits}f}',
            'upper_decimal':f'{high/factor:.{digits}f}',
            'outward_rounded':True,'decimal_places':digits}
