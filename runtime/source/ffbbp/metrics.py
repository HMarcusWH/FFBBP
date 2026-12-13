"""Declared probabilistic and object-set metrics; no hidden truth in inference."""
import math
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.stats import norm,beta
from .common import Refusal


def gospa(truth,estimate,cutoff=2.,order=2.,alpha=2.):
    """GOSPA finite sets with Euclidean localization, 0<alpha<=2."""
    if cutoff<=0 or order<1 or not 0<alpha<=2:raise Refusal('GOSPA parameters')
    x=np.asarray(truth,float);y=np.asarray(estimate,float);n=len(x);m=len(y)
    if not n or not m:return (cutoff**order/alpha*(n+m))**(1/order)
    if x.ndim!=2 or y.ndim!=2 or x.shape[1]!=y.shape[1]:raise Refusal('GOSPA shape')
    cost=np.minimum(np.linalg.norm(x[:,None,:]-y[None,:,:],axis=2),cutoff)**order
    a,b=linear_sum_assignment(cost)
    return float((cost[a,b].sum()+cutoff**order/alpha*abs(n-m))**(1/order))


def gaussian_crps(mean,sigma,truth):
    if sigma<=0:return abs(truth-mean)
    z=(truth-mean)/sigma
    return float(sigma*(z*(2*norm.cdf(z)-1)+2*norm.pdf(z)-1/math.sqrt(math.pi)))


def brier(probabilities,labels):
    p=np.asarray(probabilities,float);y=np.asarray(labels,float)
    if p.shape!=y.shape or p.size==0 or np.any((p<0)|(p>1)) or not np.all(np.isfinite(p)) or not np.all((y==0)|(y==1)):raise Refusal('Brier inputs')
    return float(np.mean((p-y)**2))


def binomial_interval(successes,trials,alpha=.05):
    if type(successes) is not int or type(trials) is not int or not 0<=successes<=trials or trials<1 or not 0<alpha<1:raise Refusal('binomial inputs')
    return [0. if successes==0 else float(beta.ppf(alpha/2,successes,trials-successes+1)),
            1. if successes==trials else float(beta.ppf(1-alpha/2,successes+1,trials-successes))]


def score_oracle(result,truth,model):
    F=np.asarray(truth['field_path']);mu=np.asarray(result['field']['mean']);lo=np.asarray(result['field']['quantile_025']);hi=np.asarray(result['field']['quantile_975'])
    if F.shape!=mu.shape:raise Refusal('oracle field dimension')
    actual=len(truth['scans'][-1]['live_objects']);pmf=result['tracking']['cardinality_pmf'];p=pmf[actual] if actual<len(pmf) else 0.
    est=[]
    continuous=getattr(model,'object_space','finite')=='continuous_gaussian'
    for tr in result['tracking']['tracks']:
        if tr['alive_probability']>=.5:
            if continuous:
                live=[c for c in tr['trajectory_components'] if c['alive']];mass=sum(c['probability_mass'] for c in live)
                est.append(sum(c['probability_mass']*np.asarray(c['mean'][-model.X:]) for c in live)/mass)
            else:
                weights=np.asarray(tr['state_probability_mass']);weights/=weights.sum();est.append(weights@model.means)
    target=list(truth['scans'][-1]['live_objects'].values()) if continuous else [model.means[x] for x in truth['scans'][-1]['live_objects'].values()]
    return {'field_rmse':float(np.sqrt(np.mean((F-mu)**2))),'field_quantile_coverage_descriptive':float(np.mean((F>=lo)&(F<=hi))),
      'live_count_absolute_error':abs(result['tracking']['expected_live_count']-actual),'cardinality_log_score':math.log(max(p,1e-300)),
      'gospa_terminal_physical_states':gospa(target,est),'oracle_used_for_scoring_only':True}
