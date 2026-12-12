"""R7.0 Ref B: source-index dynamic placement and batch precision Gaussian oracle.

Independent enumerator and independent Gaussian calculation; never calls Ref A.
The shared Z induces off-diagonal covariance across distinct physical origins.
"""
from __future__ import annotations
import json
import math
import numpy as np
from ffbbp import p1p2_r7h_contract as C


def _partitions(v):
    n0=len(v['observations']['H0'] or [])
    n1=len(v['observations']['H1'] or [])
    def walk0(i, taken1, used_b, groups):
        if i==n0:
            remaining=[j for j in range(n1) if j not in taken1]
            yield from walk1(0,remaining,used_b,groups)
            return
        rec=((0,i),)
        yield from walk0(i+1,taken1,used_b,groups+[('C',rec)])
        yield from walk0(i+1,taken1,used_b,groups+[('P',rec)])
        if not used_b:
            yield from walk0(i+1,taken1,True,groups+[('B',rec)])
        for j in range(n1):
            if j in taken1:continue
            pair=((0,i),(1,j))
            yield from walk0(i+1,taken1|{j},used_b,groups+[('P',pair)])
            if not used_b:
                yield from walk0(i+1,taken1|{j},True,groups+[('B',pair)])
    def walk1(i,remaining,used_b,groups):
        if i==len(remaining):
            yield groups
            return
        rec=((1,remaining[i]),)
        yield from walk1(i+1,remaining,used_b,groups+[('C',rec)])
        yield from walk1(i+1,remaining,used_b,groups+[('P',rec)])
        if not used_b:
            yield from walk1(i+1,remaining,True,groups+[('B',rec)])
    yield from walk0(0,set(),False,[])


def _label(groups,fi):
    arr=[[t,[[s,j] for s,j in pts]] for t,pts in sorted(groups)]
    return str(fi)+'|'+json.dumps(arr,separators=(',',':'))


def _get(v, d, groups, fi):
    q=v['parameters'];ss=[v['sensors'][x] for x in C.SENSORS]
    fields=v['field_prior'];f=fields[fi]['value']
    logweight=float(d['void_exponent'])+math.log(fields[fi]['prob'])
    bern=[g for g in groups if g[0]=='B']
    if bern:
        pts=bern[0][1]
        pat='q11' if len(pts)==2 else ('q10' if pts[0][0]==0 else 'q01')
        r_weight=d['r']*d[pat]
    else:r_weight=d['bernoulli_no_report_mass']
    if r_weight<=0:return None
    logweight+=math.log(r_weight)
    obj=sorted(g for g in groups if g[0] in ('P','B'))
    for k,pts in groups:
        if k=='B':continue
        if k=='P':
            which='q11' if len(pts)==2 else ('q10' if pts[0][0]==0 else 'q01')
            rate=d['lambda']*d[which]
        else: rate=d['kappa'][pts[0][0]]
        if rate<=0:return None
        logweight+=math.log(rate)
        if k=='C':
            s,i=pts[0];sensor=ss[s];y=v['observations'][C.SENSORS[s]][i]
            logweight-=.5*(math.log(2*math.pi*sensor['clutter_sd']**2)+
                           (y-sensor['clutter_mean'])**2/sensor['clutter_sd']**2)
    # One batch Gaussian model in precision form, not sequential filtering.
    obj_records=[]
    for ix,(typ,pts) in enumerate(obj):
        for s,i in pts:obj_records.append((s,i,ix+1))
    obj_records.sort()
    dimension=len(obj)+1
    mean0=np.array([0.]+[q['bernoulli_state_mean'] if typ=='B' else q['ppp_state_mean'] for typ,pts in obj])
    variances=np.array([q['shared_nuisance_sd']**2]+[
        (q['bernoulli_state_sd'] if typ=='B' else q['ppp_state_sd'])**2 for typ,pts in obj])
    P0=np.diag(variances)
    if obj_records:
        H=np.zeros((len(obj_records),dimension))
        Y=np.zeros(len(obj_records))
        obs_noise=np.zeros(len(obj_records))
        offsets=np.zeros(len(obj_records))
        for row,(s,i,k) in enumerate(obj_records):
            sensor=ss[s]
            H[row,0]=sensor['nuisance_gain']
            H[row,k]=sensor['state_gain']
            Y[row]=v['observations'][C.SENSORS[s]][i]
            obs_noise[row]=sensor['mark_sd']**2
            offsets[row]=sensor['field_gain']*f
        S=H@P0@H.T+np.diag(obs_noise)
        sign,logdet=np.linalg.slogdet(S)
        if sign<=0:raise C.Refusal('R7_BATCH_COVARIANCE_NONPOSITIVE')
        residual=Y-offsets-H@mean0
        logweight-=.5*(len(Y)*math.log(2*math.pi)+logdet+float(residual@np.linalg.solve(S,residual)))
        # Information form, independent from A's Joseph recursion.
        prior_precision=np.diag(1./variances)
        precision=prior_precision+H.T@(H/obs_noise[:,None])
        cov=np.linalg.inv(precision)
        rhs=prior_precision@mean0+H.T@((Y-offsets)/obs_noise)
        post_mean=cov@rhs
        cov=(cov+cov.T)/2
    else:post_mean=mean0;cov=P0
    if not np.isfinite(cov).all() or np.linalg.eigvalsh(cov).min()<-1e-12:
        raise C.Refusal('R7_BATCH_POSTERIOR_NONPOSITIVE')
    bprob=1. if bern else d['r']*d['q00']/d['bernoulli_no_report_mass']
    return {'id':_label(groups,fi),'field_index':fi,'groups':sorted(groups),
            'log_mass':float(logweight),'mean':post_mean.tolist(),
            'covariance':cov.tolist(),
            'bernoulli_existence_conditional':bprob,
            'detected_ppp_count':sum(g[0]=='P' for g in groups)}


def solve(raw):
    v=C.validate(raw);d=C.opportunity_rates(v)
    all_terms=[]
    for source_assignments in _partitions(v):
        for f_id in range(2):
            t=_get(v,d,source_assignments,f_id)
            if t is not None:all_terms.append(t)
    if not all_terms:raise C.Refusal('R7_ZERO_SUPPORT_EVIDENCE')
    mx=max(z['log_mass'] for z in all_terms)
    if not math.isfinite(mx) or mx<-700:raise C.Refusal('R7_INCONCLUSIVE_TINY_EVIDENCE')
    logs=math.fsum(math.exp(x['log_mass']-mx) for x in all_terms)
    if not math.isfinite(logs) or logs<=0:raise C.Refusal('R7_BAD_EVIDENCE_NORMALIZER')
    total=mx+math.log(logs)
    for t in all_terms:t['probability']=math.exp(t['log_mass']-total)
    all_terms.sort(key=lambda x:x['id'])
    return {'schema':C.SCHEMA,'profile_id':C.PROFILE_ID,'model_identity':C.model_identity(v),
            'observation_identity':C.observation_identity(v),
            'algorithm':'B_SOURCE_PLACEMENT_BATCH_PRECISION',
            'log_evidence_density':total,'evidence_density':math.exp(total),
            'components':all_terms,'undetected_ppp_mean_count':d['undetected_ppp_rate'],
            'programme_release':C.RELEASE,'runtime_registered':False}
