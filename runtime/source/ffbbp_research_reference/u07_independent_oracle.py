"""Independent formulas and adaptive integration for the U07 bounded law.

Does not call production PMF, likelihood, quadrature or moment functions.
Reuses validated immutable model descriptors only. Local algorithmic cross-check,
not external replication or a rigorous floating-point error enclosure.
"""
from __future__ import annotations
import math
import numpy as np
from scipy.integrate import quad
from scipy.special import gammaln
from scipy.stats import nbinom,poisson,t
from ffbbp.common import Refusal


def gamma_poisson_mixture(n,mu,r):
    if mu==0:return (1. if n==0 else 0.,0.)
    # Integrate over unit-scale Gamma t=r*lambda. Distinct from closed NB formula.
    def integrand(v):
        if v<=0:return 0.
        return math.exp(n*math.log(mu/r)+(n+r-1)*math.log(v)-(1+mu/r)*v-gammaln(n+1)-gammaln(r))
    return quad(integrand,0.,np.inf,epsabs=2e-12,epsrel=2e-11,limit=300)


def _count(f,x):
    if f.status in ('UNAVAILABLE','WITHDRAWN'):return 1.
    mu=f.exposure*f.cell_measure*f.detection_probability*math.exp(float(x[f.axis])+f.log_rate_offset)
    rv=poisson(mu) if f.dispersion is None else nbinom(f.dispersion,f.dispersion/(f.dispersion+mu))
    def mass(lo,hi):
        if hi is None:return float(rv.sf(lo-1)) if lo else 1.
        return math.fsum(float(rv.pmf(k)) for k in range(lo,hi+1))
    den=mass(f.selected_lower,f.selected_upper)
    if den<=0:raise Refusal('oracle selection unresolved')
    if f.status=='SCHEDULED_MISSING':lo,hi=f.selected_lower,f.selected_upper;rz,rp=1-f.report_zero,1-f.report_positive
    else:lo,hi=f.lower,f.upper;rz,rp=f.report_zero,f.report_positive
    p=rz*float(rv.pmf(0)) if lo==0 else 0.
    lo2=max(1,lo)
    if hi is None or hi>=lo2:p+=rp*mass(lo2,hi)
    ans=p/den
    if f.mark_counts is not None:
        ans*=math.factorial(sum(f.mark_counts))/math.prod(math.factorial(k) for k in f.mark_counts)
        ans*=math.prod(q**n for n,q in zip(f.mark_counts,f.mark_probabilities))
    return ans


def _operator(f,x):
    if f.status in ('UNAVAILABLE','WITHDRAWN'):return 1.
    if f.status=='SCHEDULED_MISSING':return 1-f.reporting_probability
    loc=f.offset+math.fsum(a*float(v) for a,v in zip(f.linear,x))+math.fsum(f.quadratic[i][j]*float(x[i])*float(x[j]) for i in range(len(x)) for j in range(len(x)))
    rv=t(f.df,loc=loc,scale=f.scale)
    def prob(lo,hi):
        if lo is None:return float(rv.cdf(hi)) if hi is not None else 1.
        if hi is None:return float(rv.sf(lo))
        return float(rv.sf(lo)-rv.sf(hi)) if lo>=loc else float(rv.cdf(hi)-rv.cdf(lo))
    num=float(rv.pdf(f.reading)) if f.event=='EXACT' else prob(f.lower,f.upper)
    den=prob(f.selected_lower,f.selected_upper)
    if den<=0:raise Refusal('oracle operator selection unresolved')
    return f.reporting_probability*num/den


def likelihood(model,x):
    return math.prod(_count(f,x) if hasattr(f,'cell_id') else _operator(f,x) for f in model.factors)


def adaptive_reference(model,cutoff=9.,epsabs=2e-8):
    """Adaptive integration on standard-normal coordinates, dimensions one/two.

Truncation is explicit. For unselected observations a likelihood supremum yields
an analytic tail bound on EVIDENCE only; QUADPACK error estimates are not proofs.
"""
    d=len(model.mean)
    if d not in (1,2):raise Refusal('adaptive oracle supports one/two dimensions')
    vals,vec=np.linalg.eigh(np.asarray(model.covariance));transform=vec@np.diag(np.sqrt(vals));m=np.asarray(model.mean)
    evaluations=0
    def eval_at(v,kind):
        nonlocal evaluations
        evaluations+=1;x=m+transform@np.asarray(v)
        base=likelihood(model,x)*math.exp(-.5*sum(y*y for y in v))/(2*math.pi)**(d/2)
        if kind==():return base
        if len(kind)==1:return base*x[kind[0]]
        return base*x[kind[0]]*x[kind[1]]
    def integrate(kind):
        if d==1:return quad(lambda a:eval_at((a,),kind),-cutoff,cutoff,epsabs=epsabs,epsrel=epsabs,limit=200)
        inner_errors=[]
        def outer(b):
            v,e=quad(lambda a:eval_at((a,b),kind),-cutoff,cutoff,epsabs=epsabs/4,epsrel=epsabs/4,limit=100)
            inner_errors.append(e);return v
        v,e=quad(outer,-cutoff,cutoff,epsabs=epsabs,epsrel=epsabs,limit=100)
        return v,e+2*cutoff*max(inner_errors,default=0.)
    z,ze=integrate(());means=[integrate((i,)) for i in range(d)];seconds=[[integrate((i,j)) for j in range(d)] for i in range(d)]
    mu=np.array([v/z for v,e in means]);cov=np.array([[v/z for v,e in row] for row in seconds])-np.outer(mu,mu)
    upper=1.;bounded=True
    for f in model.factors:
        if (hasattr(f,'cell_id') and (f.selected_lower!=0 or f.selected_upper is not None)) or (not hasattr(f,'cell_id') and (f.selected_lower is not None or f.selected_upper is not None)):bounded=False
        if not hasattr(f,'cell_id') and f.status=='OBSERVED' and f.event=='EXACT':
            upper*=math.exp(gammaln((f.df+1)/2)-gammaln(f.df/2))/(f.scale*math.sqrt(f.df*math.pi))
    tail=upper*d*math.erfc(cutoff/math.sqrt(2)) if bounded else None
    return {'method':'INDEPENDENT_SCIPY_PMF_PDF_AND_ADAPTIVE_EIGEN_COORDINATES','dimension':d,
            'cutoff_standard_deviations':cutoff,'evidence_estimate':z,'log_evidence_estimate':math.log(z),
            'mean_estimate':mu.tolist(),'covariance_estimate':cov.tolist(),'estimated_integration_error_evidence':ze,
            'analytic_evidence_truncation_bound':tail,'evaluations':evaluations,'certified_total_error':False}


def legendre_reference(model,order=120,cutoff=8.):
    """Independent dense Legendre integration on Gaussian eigen-coordinates.

All distribution evaluations below use SciPy, not the implementation's log laws.
This is a finite-domain quadrature estimate, not a certified total-error bound.
"""
    from numpy.polynomial.legendre import leggauss
    from itertools import product
    d=len(model.mean)
    if d not in (1,2) or type(order)is not int or not 16<=order<=200:raise Refusal('oracle work limits')
    a,w=leggauss(order);a=a*cutoff;w=w*cutoff
    ix=np.array(list(product(range(order),repeat=d)));z=a[ix]
    vals,vec=np.linalg.eigh(np.asarray(model.covariance));x=np.asarray(model.mean)+z@(vec@np.diag(np.sqrt(vals))).T
    base=np.prod(w[ix],axis=1)*np.exp(-.5*np.sum(z*z,axis=1))/(2*math.pi)**(d/2)
    L=np.ones(len(x))
    for f in model.factors:
        if f.status in ('UNAVAILABLE','WITHDRAWN'):continue
        if hasattr(f,'cell_id'):
            mu=f.exposure*f.cell_measure*f.detection_probability*np.exp(x[:,f.axis]+f.log_rate_offset)
            def pmf(k):return poisson.pmf(k,mu) if f.dispersion is None else nbinom.pmf(k,f.dispersion,f.dispersion/(f.dispersion+mu))
            def mass(lo,hi):
                if hi is None:
                    if lo==0:return np.ones(len(x))
                    return poisson.sf(lo-1,mu) if f.dispersion is None else nbinom.sf(lo-1,f.dispersion,f.dispersion/(f.dispersion+mu))
                return sum(pmf(k) for k in range(lo,hi+1))
            den=mass(f.selected_lower,f.selected_upper)
            if f.status=='SCHEDULED_MISSING':lo,hi=f.selected_lower,f.selected_upper;rz,rp=1-f.report_zero,1-f.report_positive
            else:lo,hi=f.lower,f.upper;rz,rp=f.report_zero,f.report_positive
            num=rz*pmf(0) if lo==0 else np.zeros(len(x))
            if hi is None or hi>=max(lo,1):num=num+rp*mass(max(lo,1),hi)
            term=num/den
            if f.mark_counts is not None:
                term*=math.factorial(sum(f.mark_counts))/math.prod(math.factorial(k) for k in f.mark_counts)*math.prod(q**n for n,q in zip(f.mark_counts,f.mark_probabilities))
        else:
            if f.status=='SCHEDULED_MISSING':L*=1-f.reporting_probability;continue
            loc=f.offset+x@np.asarray(f.linear)+np.einsum('ni,ij,nj->n',x,np.asarray(f.quadratic),x)
            def prob(lo,hi):
                if lo is None and hi is None:return np.ones(len(x))
                if lo is None:return t.cdf(hi,f.df,loc=loc,scale=f.scale)
                if hi is None:return t.sf(lo,f.df,loc=loc,scale=f.scale)
                return np.where(lo>=loc,t.sf(lo,f.df,loc=loc,scale=f.scale)-t.sf(hi,f.df,loc=loc,scale=f.scale),t.cdf(hi,f.df,loc=loc,scale=f.scale)-t.cdf(lo,f.df,loc=loc,scale=f.scale))
            num=t.pdf(f.reading,f.df,loc=loc,scale=f.scale) if f.event=='EXACT' else prob(f.lower,f.upper)
            term=f.reporting_probability*num/prob(f.selected_lower,f.selected_upper)
        if not np.all(np.isfinite(term)) or np.any(term<0):raise Refusal('oracle unresolved likelihood')
        L*=term
    masses=base*L;ev=float(masses.sum())
    if ev<=0:raise Refusal('oracle zero evidence')
    weights=masses/ev;mean=weights@x;dx=x-mean;cov=(dx*weights[:,None]).T@dx
    return {'method':'INDEPENDENT_SCIPY_LAWS_LEGENDRE_EIGEN_COORDINATES','order':order,'cutoff_standard_deviations':cutoff,
            'evaluations':len(x),'log_evidence_estimate':math.log(ev),'mean_estimate':mean.tolist(),
            'covariance_estimate':cov.tolist(),'certified_total_error':False,'continuum_error_bound':False}
