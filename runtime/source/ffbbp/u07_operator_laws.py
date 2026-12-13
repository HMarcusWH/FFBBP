"""U07 static nonlinear inverse observations with normalized Student-t noise.

Maps are declared quadratic polynomials of a shared latent scientific vector.
An output unit is part of the operator identity. There is no synthetic time axis.
"""
from __future__ import annotations
from dataclasses import dataclass
import math
from sys import float_info
import numpy as np
from scipy.stats import t
from ffbbp.common import Refusal,NumericInconclusive
from ffbbp.u07_count_laws import real,STATUSES


def student_logpdf(y: float, location: float, scale: float, df: float) -> float:
    for v,n in ((y,'reading'),(location,'location')):real(v,n)
    real(scale,'scale',minimum=0,strict_min=True);real(df,'df',minimum=0,strict_min=True)
    z=(y-location)/scale
    if not math.isfinite(z):raise NumericInconclusive('standardized operator residual overflow')
    # log(1+z*z/df) without squaring overflow.
    logq=float(np.logaddexp(0.,2*math.log(abs(z)) - math.log(df))) if z else 0.
    return math.lgamma((df+1)/2)-math.lgamma(df/2)-.5*math.log(df*math.pi)-math.log(scale)-(df+1)/2*logq


def _logdiff(a,b):
    if a < math.log(float_info.min):
        raise NumericInconclusive('operator tail below resolved range')
    if b==-math.inf:return a
    if a<=b:raise NumericInconclusive('unresolved positive interval mass')
    return a+math.log(-math.expm1(b-a))


def _finite_log_interval(lo, hi, location, scale, df):
    width = hi - lo
    distance = max(lo - location, location - hi, 0.)
    radius = math.hypot(distance, math.sqrt(df) * scale)
    if not math.isfinite(radius) or radius == 0:
        raise NumericInconclusive('operator interval scale unresolved')
    # Avoid cancellation between CDFs on short intervals. Factoring the
    # Student density into its two complex powers gives |f^(k)|/f at most
    # (df+1)...(df+k)/radius**k. Thus two-point Gauss-Legendre has relative
    # truncation error <= exp(u)*u**4/4320, u=(df+4)*width/radius. This
    # bounds the integration error only, before binary64 rounding.
    if (df + 4) * (width / radius) <= .005:
        offset = lo - location
        a = student_logpdf(offset + width * (.5 - math.sqrt(3)/6), 0., scale, df)
        b = student_logpdf(offset + width * (.5 + math.sqrt(3)/6), 0., scale, df)
        return math.log(width) + float(np.logaddexp(a, b)) - math.log(2.)
    if lo >= location:
        return _logdiff(float(t.logsf(lo,df,loc=location,scale=scale)),
                        float(t.logsf(hi,df,loc=location,scale=scale)))
    return _logdiff(float(t.logcdf(hi,df,loc=location,scale=scale)),
                    float(t.logcdf(lo,df,loc=location,scale=scale)))


def student_log_interval(lo: float | None, hi: float | None, location: float, scale: float, df: float) -> float:
    if lo is not None:real(lo,'operator lower')
    if hi is not None:real(hi,'operator upper')
    if lo is not None and hi is not None and not lo<hi:raise Refusal('operator censoring interval must have positive width')
    real(location,'location');real(scale,'scale',minimum=0,strict_min=True);real(df,'df',minimum=0,strict_min=True)
    if lo is None and hi is None:return 0.
    if lo is None:ans=float(t.logcdf(hi,df,loc=location,scale=scale))
    elif hi is None:ans=float(t.logsf(lo,df,loc=location,scale=scale))
    else:ans=_finite_log_interval(lo,hi,location,scale,df)
    if not math.isfinite(ans):raise NumericInconclusive('operator interval probability unresolved')
    return min(ans,0.)


@dataclass(frozen=True)
class OperatorFactor:
    source_id: str
    revision: int
    linear: tuple[float,...]
    quadratic: tuple[tuple[float,...],...]
    offset: float = 0.
    scale: float = 1.
    df: float = 5.
    status: str = 'OBSERVED'
    event: str = 'EXACT'
    reading: float | None = 0.
    lower: float | None = None
    upper: float | None = None
    selected_lower: float | None = None
    selected_upper: float | None = None
    reporting_probability: float = 1.
    output_unit: str = 'declared_reading_unit'
    operator_id: str = 'QUADRATIC_STUDENT_T_V1'

    def __post_init__(self):
        if type(self.source_id) is not str or not self.source_id or len(self.source_id)>160:raise Refusal('operator source')
        if type(self.revision) is not int or self.revision<0:raise Refusal('operator revision')
        if type(self.linear) is not tuple or not 1<=len(self.linear)<=3 or type(self.quadratic) is not tuple:raise Refusal('operator dimensions')
        d=len(self.linear)
        if len(self.quadratic)!=d or any(type(row)is not tuple or len(row)!=d for row in self.quadratic):raise Refusal('quadratic dimensions')
        for v in (*self.linear,*(v for row in self.quadratic for v in row),self.offset):real(v,'operator coefficient',minimum=-100,maximum=100)
        if any(self.quadratic[i][j]!=self.quadratic[j][i] for i in range(d) for j in range(d)):raise Refusal('quadratic must be explicitly symmetric')
        real(self.scale,'scale',minimum=.01,maximum=100)
        real(self.df,'df',minimum=.5,maximum=1000)
        real(self.reporting_probability,'reporting probability',minimum=0,maximum=1)
        if self.status not in STATUSES or self.event not in ('EXACT','INTERVAL'):raise Refusal('operator status/event')
        if self.operator_id!='QUADRATIC_STUDENT_T_V1' or type(self.output_unit)is not str or not self.output_unit:raise Refusal('operator identity/unit')
        for v in (self.lower,self.upper,self.selected_lower,self.selected_upper):
            if v is not None:real(v,'operator bound')
        if self.selected_lower is not None and self.selected_upper is not None and self.selected_lower>=self.selected_upper:raise Refusal('selection interval')
        if self.status=='OBSERVED':
            if self.event=='EXACT':
                real(self.reading,'reading')
                if self.lower is not None or self.upper is not None:raise Refusal('exact observation cannot also be interval')
                lo=hi=self.reading
            else:
                if self.reading is not None or (self.lower is not None and self.upper is not None and self.lower>=self.upper):raise Refusal('censor interval')
                lo,hi=self.lower,self.upper
            if self.selected_lower is not None and (lo is None or lo<self.selected_lower):raise Refusal('observation below selected support')
            if self.selected_upper is not None and (hi is None or hi>self.selected_upper):raise Refusal('observation above selected support')
        elif self.reading is not None or self.lower is not None or self.upper is not None:raise Refusal('non-observed operator carries a reading')

    def location(self,x):
        x=np.asarray(x,dtype=float)
        if x.shape!=(len(self.linear),) or not np.all(np.isfinite(x)):raise Refusal('operator latent vector')
        result=float(self.offset+np.dot(self.linear,x)+x@np.asarray(self.quadratic)@x)
        if not math.isfinite(result):raise NumericInconclusive('operator evaluation overflow')
        return result

    def log_likelihood(self,x):
        if self.status in ('UNAVAILABLE','WITHDRAWN'):return 0.
        if self.status=='SCHEDULED_MISSING':
            return math.log1p(-self.reporting_probability) if self.reporting_probability<1 else -math.inf
        if self.reporting_probability==0:return -math.inf
        loc=self.location(x)
        numerator=student_logpdf(self.reading,loc,self.scale,self.df) if self.event=='EXACT' else student_log_interval(self.lower,self.upper,loc,self.scale,self.df)
        selection=student_log_interval(self.selected_lower,self.selected_upper,loc,self.scale,self.df)
        return math.log(self.reporting_probability)+numerator-selection
