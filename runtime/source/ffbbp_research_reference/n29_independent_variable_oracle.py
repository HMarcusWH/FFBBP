"""Independent exhaustive N29 new-law oracle. Does not import ffbbp.n29_variable_hgco.

Uses the pre-existing *independent W3* physical law and rederives H censored
marked PPP, C marked count and O precision-form Gaussian likelihood and
posterior. This is independent algorithmic checking under the same stipulated
synthetic law, NOT physical science validation.
"""
from __future__ import annotations
import math
from collections import defaultdict
import numpy as np
from ffbbp_research_reference import w3_independent_oracle as w3

H_SPECS={'A':(.4,.77,.10,.65),'B':(.52,.95,-.17,.70)}
C_SPECS={'A':(.6,.9,.25,.55),'B':(.38,1.15,-.18,.7)}
VALUES={0:1.,1:.75,2:1.75}
O_MEAN=np.array([.25,-.5]);O_COV=np.array([[1.2,.3],[.3,.8]])
O_H={'A':np.array([1.,.35]),'B':np.array([-.2,1.1])}
O_VAR={'A':.12,'B':.2};O_COMMON=.09;O_DROP=.12
O_SHIFT={'A':(.17,.05),'B':(-.11,.03)}


def _phi(x,mu,std):return math.exp(-.5*((x-mu)/std)**2)/(std*math.sqrt(2*math.pi))


def _tail(lam):
    return max(0.,-math.expm1(-lam)-lam*math.exp(-lam))


def H_parts(x,op):
    status=op['status']; sensor=op['sensor']
    if status=='UNAVAILABLE':return [('UNOBSERVED',1.)]
    mask,f,g,w0,w1,u=x;cl,tar,bias,noise=H_SPECS[sensor]
    nu=1+.12*u
    comps=[('CLUTTER',cl*nu,bias+.04*u,.90)]
    for i,w in enumerate((w0,w1)):
        if mask&(1<<i):
            response=VALUES[w];lam=tar*nu*math.exp(.18*f*response+.06*g)
            comps.append((f'ENTITY_{i}',lam,bias+.35*f*response+.04*u,noise))
    lam=sum(v[1] for v in comps);p0=math.exp(-lam)
    if status=='SCHEDULED_MISSING':return [('REPORT_MISSING',.15*p0+.10*(1-p0))]
    event=op['event']
    if event=='EMPTY':return [('OBSERVED_EMPTY',.85*p0)]
    if event=='OVERFLOW_2PLUS':return [('CENSORED_TWO_PLUS',.90*_tail(lam))]
    yy=op['mark']
    return [(name,.9*p0*rate*_phi(yy,mean,std)) for name,rate,mean,std in comps]


def timed_H(x,ops):
    # Sensor order deliberately B then A, canonicalize origin tokens afterward.
    out=[]
    for b,lb in H_parts(x,ops['B']):
        for a,la in H_parts(x,ops['A']):
            out.append(('A:'+a+'|B:'+b,lb*la))
    return out


def C_part(x,op):
    if op['status']=='UNAVAILABLE':return 1.
    _,f,_,_,_,u=x
    base,effect,bias,std=C_SPECS[op['sensor']]
    lam=op['exposure']*base*math.exp((.35 if f==1 else -.20)*effect+.08*u)
    p0=math.exp(-lam)
    if op['status']=='SCHEDULED_MISSING':return .20*p0+.10*(1-p0)
    event=op['event']
    if event=='EMPTY':return .80*p0
    if event=='OVERFLOW_2PLUS':return .90*_tail(lam)
    mu=bias+(.35 if f==1 else -.30)+.03*u
    return .90*p0*lam*_phi(op['mark'],mu,std)


def O_posterior(x,ops):
    _,f,_,_,_,u=x
    keys=['A']+(['B'] if ops['B']['status']=='ACTIVE' else [])
    hh=np.array([O_H[k] for k in keys]);ys=np.array([ops[k]['reading'] for k in keys])
    shift=np.array([O_SHIFT[k][0]*f+O_SHIFT[k][1]*u for k in keys])
    rr=np.diag([O_VAR[k] for k in keys])+O_COMMON*np.ones((len(keys),len(keys)))
    invR=np.linalg.inv(rr);invP=np.linalg.inv(O_COV)
    prec=invP+hh.T@invR@hh
    cov=np.linalg.inv(prec)
    mean=cov@(invP@O_MEAN+hh.T@invR@(ys-shift))
    s=hh@O_COV@hh.T+rr
    residual=ys-(hh@O_MEAN+shift)
    sign,ldet=np.linalg.slogdet(s)
    assert sign>0
    evidence=math.exp(-.5*(len(keys)*math.log(2*math.pi)+ldet+float(residual@np.linalg.inv(s)@residual)))
    ostatus=ops['B']['status']
    return evidence*(1. if ostatus=='UNAVAILABLE' else (O_DROP if ostatus=='SCHEDULED_MISSING' else 1-O_DROP)),mean,cov


def exhaustive(case):
    states=list(w3.enumerate_states())
    h_rows=[{v['sensor']:v for v in row} for row in case['H']]
    c_rows=[{v['sensor']:v for v in row} for row in case['C']]
    o_rows={v['sensor']:v for v in case['O']}
    H0={x:timed_H(x,h_rows[0]) for x in states}
    H1={x:timed_H(x,h_rows[1]) for x in states}
    C0={x:C_part(x,c_rows[0]['A'])*C_part(x,c_rows[0]['B']) for x in states}
    C1={x:C_part(x,c_rows[1]['A'])*C_part(x,c_rows[1]['B']) for x in states}
    O={(f,u):O_posterior((0,f,0,-1,-1,u),o_rows) for f in (-1,1) for u in (-1,1)}
    weights={}
    # Different order to reference main summation: t-state then s-state.
    for y in states:
        b=C1[y]*O[(y[1],y[5])][0]
        for x in states:
            tr=w3.step(x,y)
            if not tr:continue
            initial=w3.init(x)*tr*C0[x]*b
            for orig1,e1 in H1[y]:
                for orig0,e0 in H0[x]:
                    k=(x,y,orig0,orig1);m=initial*e1*e0
                    if m>0:weights[k]=m
    evidence=math.fsum(weights.values());assert evidence>0
    joint={key:v/evidence for key,v in weights.items()}
    return evidence,joint,O


def review(case,report,source_joint=None):
    evidence,ref,operator=exhaustive(case)
    delta_ev=abs(evidence-report['evidence_density'])
    p=defaultdict(float);mix=defaultdict(float)
    for (s,t,a,b),q in ref.items():
        p['COUNT_1:'+str(t[0].bit_count())]+=q
        p['FIELD_1:'+str(t[1])]+=q
        p['GROUP_1:'+str(t[2])]+=q
        p['NUISANCE_1:'+str(t[5])]+=q
        p['ORIGIN_0:'+a]+=q
        p['ORIGIN_1:'+b]+=q
        p['HISTORY:'+str((s[0],t[0]))]+=q
        p['OVERLAP_WEIGHT:'+str((t[3],t[4]))]+=q
        if t[0]==3:p['BOTH_EXIST']+=q
        if t[0]==3 and t[2]==1:p['BOTH_EXIST_AND_GROUPED']+=q
        mix[(t[1],t[5])]+=q
    p['P_GROUP_GIVEN_BOTH']=p['BOTH_EXIST_AND_GROUPED']/p['BOTH_EXIST'] if p['BOTH_EXIST']>0 else None
    mean=sum((v*operator[fu][1] for fu,v in mix.items()),np.zeros(2))
    cov=sum((v*(operator[fu][2]+np.outer(operator[fu][1],operator[fu][1])) for fu,v in mix.items()),np.zeros((2,2)))-np.outer(mean,mean)
    cov=(cov+cov.T)*.5
    assert set(p)==set(report['marginals'])
    deltas=[abs(v-report['marginals'][key]) for key,v in p.items() if v is not None]
    delta_mu=float(np.max(np.abs(mean-np.array(report['operator_mean']))))
    delta_cov=float(np.max(np.abs(cov-np.array(report['operator_covariance']))))
    if source_joint is not None:
        assert set(source_joint)==set(ref)
        delta_joint=max(abs(ref[k]-source_joint[k]) for k in ref)
    else:delta_joint=None
    assert abs(math.fsum(ref.values())-1)<1e-12
    assert delta_ev<1e-12 and max(deltas)<1e-12 and delta_mu<1e-12 and delta_cov<1e-12
    if delta_joint is not None:assert delta_joint<1e-12
    return {'schema':'FFBBP_N29_INDEPENDENT_FULL_JOINT_REVIEW_V1',
       'source_sha256':case['case_sha256'],'independent_evidence':evidence,
       'full_joint_entries':len(ref),'max_joint_coordinate_abs_difference':delta_joint,
       'evidence_abs_difference':delta_ev,'max_projection_abs_difference':max(deltas),
       'operator_mean_abs_difference':delta_mu,'operator_covariance_abs_difference':delta_cov,
       'result':'PASS_SCOPED_ONLY','claim':'SOFT_ONLY'}
