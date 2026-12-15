"""Independent, pure Fraction elementary enclosures for R55A.

Mathematical implementation is independent of the R54B evaluator:
 * pi/4 = 2*atan(1/3)+atan(1/7) (not R54B's Machin identity);
 * exp(-x) is the RECIPROCAL of an upper/lower positive exp(+x) Taylor sum,
   not R54B's alternating exp(-x) series;
 * Phi(t) uses a POSITIVE series for the Gaussian antiderivative
   exp(-t²/2) * sum[t^(2n+1)/(2n+1)!!], not the alternating erf series.
All inequalities are exact-rational, with explicitly bounded remainders.
"""
from fractions import Fraction as F
from functools import lru_cache
from math import isqrt

BITS=192
TWO=1<<BITS

def floor_dyadic(x):
    x=F(x)
    return F((x.numerator*TWO)//x.denominator,TWO)

def ceil_dyadic(x):
    x=F(x)
    return F(-((-x.numerator*TWO)//x.denominator),TWO)

def enclosure(lo,hi):
    lo=F(lo);hi=F(hi)
    assert lo<=hi
    return floor_dyadic(lo),ceil_dyadic(hi)

def interval_mul(A,B):
    t=[a*b for a in A for b in B]
    return enclosure(min(t),max(t))

def interval_add(A,B):
    return enclosure(A[0]+B[0],A[1]+B[1])

def atan_interval(x,N=110):
    x=F(x)
    assert 0<x<1 and N>0
    s=F(0);t=x
    for k in range(N):
        s+=t/(2*k+1)
        t*=-x*x
    rem=abs(t)/(2*N+1)
    return (s,s+rem) if N%2==0 else (s-rem,s)

@lru_cache(maxsize=1)
def pi_bounds():
    # tan(2atan(1/3))=3/4; then tan(2atan(1/3)+atan(1/7))=1.
    # All terms positive and the angle lies strictly between 0 and pi/2.
    a=atan_interval(F(1,3),115); b=atan_interval(F(1,7),110)
    return enclosure(4*(2*a[0]+b[0]),4*(2*a[1]+b[1]))

def sqrt_bounds(x,bits=192):
    x=F(x)
    if x<0:raise ValueError('R55_SQRT_NEGATIVE')
    scale=1<<bits
    k=isqrt((x.numerator*scale*scale)//x.denominator)
    lo=F(k,scale);hi=F(k+1,scale)
    assert lo*lo<=x<=hi*hi
    return lo,hi

@lru_cache(maxsize=1)
def normal_const_bounds():
    plo,phi=pi_bounds()
    a=sqrt_bounds(F(1,2*phi));b=sqrt_bounds(F(1,2*plo))
    return enclosure(a[0],b[1])

@lru_cache(maxsize=20000)
def expneg_bounds(x,degree=72):
    x=F(x)
    if x<0:raise ValueError('R55_EXPNEG_DOMAIN')
    if x==0:return F(1),F(1)
    # Reciprocal of a strictly POSITIVE Taylor expansion for exp(x/2^h).
    u=x;h=0
    while u>1:
        u/=2;h+=1
    S=F(1);term=F(1)
    for k in range(1,degree+1):
        term=term*u/k
        S+=term
    next_term=term*u/(degree+1)
    ratio=u/(degree+2)
    assert 0<=ratio<1
    R=next_term/(1-ratio)
    lo,hi=enclosure(1/(S+R),1/S)
    for _ in range(h):
        lo,hi=enclosure(lo*lo,hi*hi)
    return lo,hi

@lru_cache(maxsize=20000)
def phi_bounds(x):
    x=F(x)
    if x<0:
        a,b=phi_bounds(-x)
        return enclosure(1-b,1-a)
    if x==0:return F(1,2),F(1,2)
    norm=normal_const_bounds()
    if x>9:
        # Derived from Gaussian integration-by-parts/Mills, with positive bounds
        density=interval_mul(norm,expneg_bounds(x*x/2))
        lower_tail=density[0]*x/(1+x*x)
        upper_tail=density[1]/x
        return enclosure(max(F(0),1-upper_tail),min(F(1),1-lower_tail))
    N=max(190,3*int(x*x)+70)
    # Positive series: int_0^x exp(-u²/2)du = exp(-x²/2)*
    # sum_{k>=0} x^{2k+1}/(2k+1)!!. No alternating cancellation.
    term=x;S=F(0)
    for k in range(N):
        S+=term
        term=term*x*x/(2*k+3)
    rho=x*x/(2*N+3)
    assert 0<=rho<1
    tail=term/(1-rho)
    integral=interval_mul(expneg_bounds(x*x/2),(S,S+tail))
    normalized=interval_mul(norm,integral)
    return enclosure(max(F(0),F(1,2)+normalized[0]),min(F(1),F(1,2)+normalized[1]))

def pdf_bounds(x,sigma=1):
    x=F(x);sigma=F(sigma)
    if sigma<=0:raise ValueError('R55_PDF_SIGMA_DOMAIN')
    return interval_mul(normal_const_bounds(),expneg_bounds(x*x/2)) if sigma==1 else interval_mul(interval_mul(normal_const_bounds(),expneg_bounds(x*x/2)),(1/sigma,1/sigma))

def overlaps(a,b):return max(a[0],b[0])<=min(a[1],b[1])
