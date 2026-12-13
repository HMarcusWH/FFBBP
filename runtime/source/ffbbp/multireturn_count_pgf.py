"""Independent analytic count-law check for one-epoch IID-Poisson return targets.

With N~Pois(beta) physical targets, each emits Pois(lambda) returns; clutter
emits Pois(kappa) returns. The observation count PGF is
G(z)=exp(beta*(exp(lambda*(z-1))-1)+kappa*(z-1)).

This module deliberately uses only scalar count laws, not FFBBP Gaussian
likelihoods or any target-block enumeration code. It is a validation oracle,
not evidence for arbitrary multi-epoch / non-Poisson extended-target models.
"""
from __future__ import annotations
import math
from .common import Refusal


def count_pmf_prefix(beta:float,lam:float,kappa:float,nmax:int=8):
    for label,v in [('birth intensity',beta),('target return mean',lam),('clutter intensity',kappa)]:
        if type(v) not in (int,float) or not math.isfinite(v) or v<0 or v>100:
            raise Refusal(label+' outside finite nonnegative count-law profile')
    if type(nmax) is not int or not 0<=nmax<=40:
        raise Refusal('count PGF expansion budget')
    # log G(z) = a0 + sum_{j>=1} a_j z^j.
    a0=beta*math.expm1(-lam)-kappa
    c=beta*math.exp(-lam)
    coeff=[0.]*(nmax+1)
    if nmax:
        coeff[1]=c*lam+kappa
        term=c*lam
        for j in range(2,nmax+1):
            term*=lam/j
            coeff[j]=term
    p=[math.exp(a0)]
    for n in range(1,nmax+1):
        p.append(math.fsum(j*coeff[j]*p[n-j] for j in range(1,n+1))/n)
    return p


def integrated_janossy_count_pmf(beta:float,lam:float,kappa:float,nmax:int=8):
    """Independent partition-polynomial expansion of the integrated Janossy.

    This is intentionally NOT the generating-function coefficient recurrence
    above and NOT the Gaussian source's `assemble` dynamic program.
    """
    from functools import lru_cache
    for name,v in [('beta',beta),('lambda',lam),('kappa',kappa)]:
        if type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=100:
            raise Refusal(name+' invalid count parameter')
    if type(nmax) is not int or not 0<=nmax<=10:
        raise Refusal('count partition expansion budget')
    block_by_card=[0.]+[beta*math.exp(-lam)*lam**j for j in range(1,nmax+1)]
    @lru_cache(None)
    def partitions(n):
        if n==0:return 1.
        # Distinguished first mark: clutter singleton or a target cluster
        # of size j including that first mark; choose its j-1 partners.
        return (kappa*partitions(n-1) +
                math.fsum(math.comb(n-1,j-1)*block_by_card[j]*partitions(n-j)
                          for j in range(1,n+1)))
    void=math.exp(-beta*(-math.expm1(-lam))-kappa)
    return [void*partitions(n)/math.factorial(n) for n in range(nmax+1)]
