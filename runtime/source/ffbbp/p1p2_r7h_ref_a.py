"""R7.0 Ref A: origin-first enumeration plus sequential Joseph Kalman integration.

No imports from Ref B. The exact marked-set likelihood keeps undetected
PPP and detected PPP/Bernoulli origins as disjoint categories.
"""
from __future__ import annotations
import json
import math
import numpy as np
from ffbbp import p1p2_r7h_contract as C


def _opts(v, d):
    n0=len(v['observations']['H0'] or [])
    n1=len(v['observations']['H1'] or [])
    b=[([],set(),set())]
    b += [([('B',((0,i),))],{i},set()) for i in range(n0)]
    b += [([('B',((1,j),))],set(),{j}) for j in range(n1)]
    b += [([('B',((0,i),(1,j)))],{i},{j}) for i in range(n0) for j in range(n1)]
    for fixed, used0, used1 in b:
        free0=[i for i in range(n0) if i not in used0]
        free1=set(j for j in range(n1) if j not in used1)
        def assign0(k, unused1, groups):
            if k==len(free0):
                remain=sorted(unused1)
                def assign1(t, result):
                    if t==len(remain):
                        yield fixed+groups+result
                    else:
                        j=remain[t]
                        yield from assign1(t+1,result+[('C',((1,j),))])
                        yield from assign1(t+1,result+[('P',((1,j),))])
                yield from assign1(0,[])
                return
            i=free0[k]
            yield from assign0(k+1,unused1,groups+[('C',((0,i),))])
            yield from assign0(k+1,unused1,groups+[('P',((0,i),))])
            for j in sorted(unused1):
                yield from assign0(k+1,unused1-{j},groups+[('P',((0,i),(1,j)))])
        yield from assign0(0,free1,[])


def _term_id(groups, fi):
    arr=[[kind,[[s,i] for s,i in inds]] for kind,inds in sorted(groups)]
    return str(fi)+'|'+json.dumps(arr,separators=(',',':'))


def _logpdf(y,mu,var):
    return -.5*(math.log(2*math.pi*var)+(y-mu)**2/var)


def _component(v, d, groups, fi):
    # The Gaussian state is Z together with one continuous X for each distinct
    # observed prior-Bernoulli or PPP target. Unobserved PPP remains a process.
    ss=[v['sensors'][x] for x in C.SENSORS]
    ps=v['parameters'];f=v['field_prior'][fi]['value']
    ordered=sorted(groups)
    obj=[g for g in ordered if g[0] in ('P','B')]
    n=1+len(obj)
    mean=np.zeros(n,dtype=float)
    mean[1:]=[ps['bernoulli_state_mean'] if g[0]=='B' else ps['ppp_state_mean'] for g in obj]
    var=np.zeros(n,dtype=float)
    var[0]=ps['shared_nuisance_sd']**2
    var[1:]=[(ps['bernoulli_state_sd'] if g[0]=='B' else ps['ppp_state_sd'])**2 for g in obj]
    P=np.diag(var)
    mapping={record:(kind, k+1) for k,(kind,records) in enumerate(obj) for record in records}
    logw=float(d['void_exponent'])+math.log(v['field_prior'][fi]['prob'])
    bgroups=[g for g in groups if g[0]=='B']
    if len(bgroups)>1:raise AssertionError('impossible duplicate Bernoulli')
    if bgroups:
        k=len(bgroups[0][1]);
        q=d['q11'] if k==2 else (d['q10'] if bgroups[0][1][0][0]==0 else d['q01'])
        factor=d['r']*q
    else:
        factor=d['bernoulli_no_report_mass']
    if factor<=0:return None
    logw+=math.log(factor)
    for kind,inds in groups:
        if kind=='B':continue
        if kind=='C':
            s,i=inds[0]; rate=d['kappa'][s]
            if rate<=0:return None
            logw+=math.log(rate)
            sensor=ss[s]
            y=v['observations'][C.SENSORS[s]][i]
            logw+=_logpdf(y,sensor['clutter_mean'],sensor['clutter_sd']**2)
        elif kind=='P':
            q=d['q11'] if len(inds)==2 else (d['q10'] if inds[0][0]==0 else d['q01'])
            rate=d['lambda']*q
            if rate<=0:return None
            logw+=math.log(rate)
    # Independent scalar Kalman innovations integrate each target X and the
    # shared Z only ONCE. Joseph covariance update avoids subtraction drift.
    I=np.eye(n)
    for s,i in sorted(mapping):
        sensor=ss[s]
        y=v['observations'][C.SENSORS[s]][i]
        kind, state_col=mapping[(s,i)]
        H=np.zeros(n); H[0]=sensor['nuisance_gain'];H[state_col]=sensor['state_gain']
        residual=y-sensor['field_gain']*f-float(H@mean)
        noise=sensor['mark_sd']**2
        innovation=float(H@P@H+noise)
        if not math.isfinite(innovation) or innovation<=0:raise C.Refusal('R7_BAD_KALMAN_INNOVATION')
        logw+=_logpdf(residual,0,innovation)
        gain=(P@H)/innovation
        mean=mean+gain*residual
        J=I-np.outer(gain,H)
        P=J@P@J.T+noise*np.outer(gain,gain)
        P=(P+P.T)/2
    if not np.isfinite(P).all() or float(np.linalg.eigvalsh(P).min())<-1e-12:
        raise C.Refusal('R7_KALMAN_COVARIANCE_INVALID')
    bprob=1. if bgroups else ((d['r']*d['q00'])/d['bernoulli_no_report_mass'])
    return {'id':_term_id(groups,fi),'field_index':fi,'groups':ordered,'log_mass':float(logw),
            'mean':mean.tolist(),'covariance':P.tolist(),
            'bernoulli_existence_conditional':bprob,
            'detected_ppp_count':sum(g[0]=='P' for g in groups)}


def solve(raw):
    v=C.validate(raw);d=C.opportunity_rates(v)
    comps=[]
    for groups in _opts(v,d):
        for fi in range(len(v['field_prior'])):
            term=_component(v,d,groups,fi)
            if term is not None:comps.append(term)
    if not comps:raise C.Refusal('R7_ZERO_SUPPORT_EVIDENCE')
    x=max(t['log_mass'] for t in comps)
    if not math.isfinite(x) or x<-700:raise C.Refusal('R7_INCONCLUSIVE_TINY_EVIDENCE')
    denom=sum(math.exp(t['log_mass']-x) for t in comps)
    if not math.isfinite(denom) or denom<=0:raise C.Refusal('R7_BAD_EVIDENCE_NORMALIZER')
    lne=x+math.log(denom)
    for t in comps:t['probability']=math.exp(t['log_mass']-lne)
    comps.sort(key=lambda t:t['id'])
    return {'schema':C.SCHEMA,'profile_id':C.PROFILE_ID,'model_identity':C.model_identity(v),
            'observation_identity':C.observation_identity(v),
            'algorithm':'A_FIRST_ORIGIN_SEQUENTIAL_JOSEPH',
            'log_evidence_density':lne,'evidence_density':math.exp(lne),
            'components':comps,'undetected_ppp_mean_count':d['undetected_ppp_rate'],
            'programme_release':C.RELEASE,'runtime_registered':False}
