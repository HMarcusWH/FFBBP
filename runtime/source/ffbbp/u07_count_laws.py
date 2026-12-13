"""U07: exposure-aware, marked Gamma-Poisson and finite-cell Cox observations.

New declared laws, not replacements for W4/N29/R8. Gamma multipliers are shared
within each marked opportunity, independent across opportunities given the field.
Selection conditions the count BEFORE reporting; missing is not observed zero.
"""
from __future__ import annotations
from dataclasses import dataclass
from fractions import Fraction
import math
from sys import float_info
import numpy as np
from scipy.special import betainc, logsumexp
from scipy.stats import nbinom, poisson
from ffbbp.common import Refusal, NumericInconclusive

COUNT_LAWS = ('GAMMA_POISSON', 'CELL_POISSON')
STATUSES = ('OBSERVED', 'SCHEDULED_MISSING', 'UNAVAILABLE', 'WITHDRAWN')
MAX_COUNT = 1000


def real(x, name, *, minimum=None, maximum=None, strict_min=False):
    if type(x) not in (int, float) or not math.isfinite(x):
        raise Refusal(name + ': finite real required')
    if minimum is not None and (x <= minimum if strict_min else x < minimum):
        raise Refusal(name + ': below admitted range')
    if maximum is not None and x > maximum:
        raise Refusal(name + ': above admitted range')
    return float(x)


def count_int(x, name='count'):
    if type(x) is not int or not 0 <= x <= MAX_COUNT:
        raise Refusal(name + ': integer in [0,1000] required')
    return x


def interval(lo, hi):
    count_int(lo, 'lower count')
    if hi is not None:
        count_int(hi, 'upper count')
        if hi < lo: raise Refusal('reversed count interval')


def logpmf(n: int, mu: float, dispersion: float | None) -> float:
    """Closed normalized PMF: r=dispersion, Var(N)=mu+mu**2/r."""
    count_int(n); real(mu, 'mean', minimum=0)
    if dispersion is not None: real(dispersion, 'dispersion', minimum=.05, maximum=1e6)
    if mu == 0: return 0. if n == 0 else -math.inf
    if dispersion is None:
        return n*math.log(mu)-mu-math.lgamma(n+1)
    r=dispersion
    return (math.lgamma(n+r)-math.lgamma(r)-math.lgamma(n+1)
            -r*math.log1p(mu/r)+n*(math.log(mu)-math.log(r)-math.log1p(mu/r)))


def logpmf_relative_zero(n: int, mu: float, dispersion: float | None) -> float:
    """Log P(N=n)/P(N=0), with the common normalizing factor removed.

    Finite count-selection windows use these relative masses so that a very
    large Poisson mean cannot erase all digits in log P(n)-log P(selection).
    """
    count_int(n);real(mu,'mean',minimum=0)
    if dispersion is not None:real(dispersion,'dispersion',minimum=.05,maximum=1e6)
    if mu==0:return 0. if n==0 else -math.inf
    if dispersion is None:return n*math.log(mu)-math.lgamma(n+1)
    r=dispersion
    return (math.lgamma(n+r)-math.lgamma(r)-math.lgamma(n+1)
            +n*(math.log(mu)-math.log(r)-math.log1p(mu/r)))


def log_count_interval(lo: int, hi: int | None, mu: float, dispersion: float | None) -> float:
    """Inclusive finite interval or right-censored tail; no support truncation."""
    interval(lo, hi); real(mu, 'mean', minimum=0)
    if dispersion is not None: real(dispersion, 'dispersion', minimum=.05, maximum=1e6)
    if hi is not None:
        return float(logsumexp([logpmf(k,mu,dispersion) for k in range(lo,hi+1)]))
    if lo == 0: return 0.
    if mu == 0: return -math.inf
    if lo == 1:
        # The second factorial moment bounds mu - P(N >= 1) by
        # (1 + 1/r) * mu**2 / 2, at most 10.5 * mu**2 here.
        if mu < 1e-18:
            return math.log(mu)
        if dispersion is not None and not math.isfinite(mu / dispersion):
            lp0 = -dispersion * (math.log(mu) - math.log(dispersion))
        else:
            lp0=logpmf(0,mu,dispersion)
        result=math.log(-math.expm1(lp0))
    elif dispersion is not None and mu < dispersion * min(1., lo / 128):
        # P(N >= lo) = I_q(lo, r). For small q the leading power q**lo
        # amplifies the rounding in 1-p by roughly lo*r/mu. Switch before
        # losing seven bits and form q directly from the smaller argument.
        q = mu / (mu + dispersion)
        tail = float(betainc(lo, dispersion, q))
        if not float_info.min <= tail <= 1.:
            raise NumericInconclusive('negative binomial tail below resolved range')
        result = math.log(tail)
    else:
        result=float(poisson.logsf(lo-1,mu) if dispersion is None
                     else nbinom.logsf(lo-1,dispersion,1/(1+mu/dispersion)))
    if not math.isfinite(result) or (lo > 1 and result < math.log(float_info.min)):
        raise NumericInconclusive('positive count-tail probability not resolved; no zero substitution')
    return result


def log_mark_allocation(counts: tuple[int,...], probabilities: tuple[float,...]) -> float:
    """Conditional multinomial allocation, not independent NB category factors."""
    if type(counts) is not tuple or type(probabilities) is not tuple or len(counts)!=len(probabilities) or not counts:
        raise Refusal('invalid mark allocation')
    for n in counts: count_int(n)
    for p in probabilities: real(p,'mark probability',minimum=0,maximum=1)
    if not math.isclose(math.fsum(probabilities),1.,abs_tol=1e-12,rel_tol=0):raise Refusal('mark probabilities must sum to one')
    n=sum(counts);count_int(n)
    if any(k and p==0 for k,p in zip(counts,probabilities)):return -math.inf
    return math.lgamma(n+1)-math.fsum(math.lgamma(k+1) for k in counts)+math.fsum(k*math.log(p) for k,p in zip(counts,probabilities) if k)


@dataclass(frozen=True)
class CountFactor:
    source_id: str
    revision: int
    axis: int
    cell_id: str
    law: str = 'GAMMA_POISSON'
    dispersion: float | None = 2.
    exposure: float = 1.
    cell_measure: float = 1.
    detection_probability: float = 1.
    log_rate_offset: float = 0.
    status: str = 'OBSERVED'
    lower: int | None = 0
    upper: int | None = 0
    selected_lower: int = 0
    selected_upper: int | None = None
    report_zero: float = 1.
    report_positive: float = 1.
    mark_probabilities: tuple[float,...] = ()
    mark_counts: tuple[int,...] | None = None
    exposure_unit: str = 'declared_effort'
    cell_measure_unit: str = 'declared_volume'

    def __post_init__(self):
        for v in (self.source_id,self.cell_id,self.exposure_unit,self.cell_measure_unit):
            if type(v) is not str or not v or len(v)>160:raise Refusal('source/cell/unit identifier required')
        if type(self.revision) is not int or self.revision<0:raise Refusal('revision')
        if type(self.axis) is not int or not 0<=self.axis<3:raise Refusal('axis')
        if self.law not in COUNT_LAWS or self.status not in STATUSES:raise Refusal('count model/status')
        if self.law=='CELL_POISSON' and self.dispersion is not None:raise Refusal('Poisson profile has no Gamma mixing parameter')
        if self.law=='GAMMA_POISSON':real(self.dispersion,'dispersion',minimum=.05,maximum=1e6)
        real(self.exposure,'exposure',minimum=0,maximum=1e4)
        real(self.cell_measure,'cell measure',minimum=0,maximum=1e4,strict_min=True)
        real(self.detection_probability,'detection probability',minimum=0,maximum=1)
        real(self.log_rate_offset,'log rate offset',minimum=-20,maximum=20)
        real(self.report_zero,'report zero',minimum=0,maximum=1)
        real(self.report_positive,'report positive',minimum=0,maximum=1)
        interval(self.selected_lower,self.selected_upper)
        if type(self.mark_probabilities) is not tuple or len(self.mark_probabilities)>8:raise Refusal('marks')
        if self.mark_probabilities:
            log_mark_allocation(tuple(0 for _ in self.mark_probabilities),self.mark_probabilities)
        if self.status=='OBSERVED':
            interval(self.lower,self.upper)
            if self.lower<self.selected_lower or (self.selected_upper is not None and (self.upper is None or self.upper>self.selected_upper)):
                raise Refusal('reported event must be contained in frozen selection window')
            if self.mark_counts is not None:
                if self.upper!=self.lower or not self.mark_probabilities:raise Refusal('marks require exact total')
                log_mark_allocation(self.mark_counts,self.mark_probabilities)
                if sum(self.mark_counts)!=self.lower:raise Refusal('marks/total mismatch')
        elif self.lower is not None or self.upper is not None or self.mark_counts is not None:
            raise Refusal('non-observed count opportunity has no fabricated observation')

    def mean(self, x) -> float:
        if len(x)<=self.axis:raise Refusal('latent dimension')
        u=float(x[self.axis])+self.log_rate_offset
        if not math.isfinite(u) or abs(u)>80:raise NumericInconclusive('count log intensity outside explicit numerical range')
        if self.exposure==0 or self.detection_probability==0:return 0.
        logmu=math.log(self.exposure)+math.log(self.cell_measure)+math.log(self.detection_probability)+u
        if not -700<=logmu<=700:raise NumericInconclusive('positive count intensity outside representable admitted range; not an exact zero')
        return math.exp(logmu)

    def log_likelihood(self, x) -> float:
        if self.status in ('UNAVAILABLE','WITHDRAWN'):return 0.
        mu=self.mean(x);r=self.dispersion
        if self.status=='SCHEDULED_MISSING':
            lo,hi=self.selected_lower,self.selected_upper;rz,rp=1-self.report_zero,1-self.report_positive
        else:
            lo,hi=self.lower,self.upper;rz,rp=self.report_zero,self.report_positive
        if self.selected_upper is not None:
            # Common-factor-free conditional law, including state-dependent
            # reporting and its missing complement on the same selected support.
            rel={n:logpmf_relative_zero(n,mu,r)
                 for n in range(self.selected_lower,self.selected_upper+1)}
            norm=float(logsumexp(list(rel.values())))
            if not math.isfinite(norm):raise NumericInconclusive('selection has zero or unresolved probability')
            terms=[rel[n]+math.log(rz if n==0 else rp)
                   for n in range(lo,hi+1) if (rz if n==0 else rp)>0]
            out=float(logsumexp(terms))-norm if terms else -math.inf
            if self.mark_counts is not None:out+=log_mark_allocation(self.mark_counts,self.mark_probabilities)
            if math.isnan(out) or out>1e-10:raise NumericInconclusive('invalid selected count/report probability')
            return min(out,0.)
        norm=log_count_interval(self.selected_lower,self.selected_upper,mu,r)
        if norm==-math.inf:raise NumericInconclusive('selection has zero probability')
        parts=[]
        if lo==0 and rz>0:parts.append(math.log(rz)+logpmf(0,mu,r))
        poslo=max(1,lo)
        if (hi is None or hi>=poslo) and rp>0:
            parts.append(math.log(rp)+log_count_interval(poslo,hi,mu,r))
        numerator=float(logsumexp(parts)) if parts else -math.inf
        if numerator==-math.inf:return numerator
        out=numerator-norm
        if self.mark_counts is not None:out+=log_mark_allocation(self.mark_counts,self.mark_probabilities)
        if math.isnan(out) or out>1e-10:raise NumericInconclusive('invalid count/report probability')
        return min(out,0.)


def _cox_psd(matrix):
    """Check all principal minors of a finite matrix of order at most three."""
    if not np.array_equal(matrix, matrix.T) or np.any(np.diag(matrix) < 0):
        return False
    # Exact binary64 ratios distinguish singular inputs from tiny negative
    # minors. A fixed tolerance can become a large error after exponentiation.
    a = [[Fraction(float(x)) for x in row] for row in matrix]
    for i in range(len(a)):
        for j in range(i):
            if a[i][i] * a[j][j] < a[i][j] ** 2:
                return False
    if len(a) == 3:
        (x, b, c), (_, y, d), (_, _, z) = a
        return x*y*z + 2*b*c*d >= x*d*d + y*c*c + z*b*b
    return True


def cox_count_moments(mean, covariance, efforts):
    """Exact moments for the DECLARED piecewise-constant Gaussian log-rate cells.

Counts conditionally independent Poisson. This is not a continuum mesh-error bound.
"""
    m=np.asarray(mean,dtype=float);K=np.asarray(covariance,dtype=float);e=np.asarray(efforts,dtype=float)
    if m.ndim != 1:
        raise Refusal('Cox mean must be a vector')
    d=len(m)
    if d<1 or d>3 or K.shape!=(d,d) or e.shape!=(d,) or not np.all(np.isfinite(m)) or not np.all(np.isfinite(K)) or not np.all(np.isfinite(e)) or np.any(e<0):raise Refusal('Cox moment dimensions/values')
    if not _cox_psd(K):raise Refusal('Cox covariance must be symmetric and PSD')
    with np.errstate(over='ignore',under='ignore',invalid='ignore'):
        avg=e*np.exp(m+.5*np.diag(K));cov=np.outer(avg,avg)*np.expm1(K)+np.diag(avg)
    if np.any((e>0)&(avg==0)):raise NumericInconclusive('positive Cox mean underflow')
    if not np.all(np.isfinite(avg)) or not np.all(np.isfinite(cov)):raise NumericInconclusive('Cox moment overflow')
    if not _cox_psd(cov):raise NumericInconclusive('invalid computed Cox count covariance')
    return avg,cov
