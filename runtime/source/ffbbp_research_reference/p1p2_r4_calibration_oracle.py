"""P1/P2-R4 independently organized exhaustive H/G/C/O calibration reference.

No import of the producer R4, R1, N29 or transaction code. Physical W3
law comes from its independently authored reference implementation, and
operator conditioning uses independent Gaussian *precision-form* algebra.
Independent algorithms under identical stipulated synthetic assumptions are
NOT evidence of independent physical measurement/calibration or custody.
"""
from __future__ import annotations
from collections import defaultdict
from copy import deepcopy
import math
import numpy as np
from ffbbp_research_reference import w3_independent_oracle as phy
from ffbbp_research_reference import n29_independent_variable_oracle as scalar

MODEL_ID='FFBBP_P1P2_R4_SHARED_CALIBRATION_HO_TWO_EPOCH_SYNTHETIC'
MODEL_SHA='99c9d3082ac1c5c8ef6b4c15720f1f8e21fe4a5309239d10b1635e514838c3a8'
H_SENSORS={'A':(.40,.77,.10,.65),'B':(.52,.95,-.17,.70)}
W_INDEX={0:1.,1:.75,2:1.75}
H_MSHIFT={'A':.22,'B':-.19}
O_MSHIFT={'A':.26,'B':-.13}


def normal(x,m,s):return math.exp(-.5*((x-m)/s)**2)/(s*math.sqrt(2*math.pi))


def tail_two(x):return max(0.,-math.expm1(-x)-x*math.exp(-x))


def calibration_initial(s,k):
    odds=.39+(.08 if s[-1]==1 else 0.)+(.05 if s[1]==1 else 0.)
    return odds if k==1 else 1.-odds


def calibration_transition(k0,s1,k1):
    odds=.19+(.48 if k0==1 else 0.)+(.07 if s1[2]==1 else 0.)
    return odds if k1==1 else 1.-odds


def h_components(s,op,k):
    if op['status']=='UNAVAILABLE':return [('UNOBSERVED',1.)]
    sn=op['sensor'];clutter,tar,bias,std=H_SENSORS[sn]
    mask,f,grp,w0,w1,u=s
    sig=2*k-1
    nu=1.+.12*u
    components=[('CLUTTER',clutter*nu*math.exp(.105*sig),bias+.04*u+.0, .90)]
    for i,w in enumerate((w0,w1)):
        if mask&(1<<i):
            amp=W_INDEX[w]
            rate=tar*nu*math.exp(.18*f*amp+.06*grp)*math.exp(.045*sig)
            components.append((f'ENTITY_{i}',rate,bias+.35*f*amp+.04*u,std))
    total=sum(row[1] for row in components)
    zero=math.exp(-total)
    st=op['status']
    if st=='SCHEDULED_MISSING':return [('REPORT_MISSING',.15*zero+.10*(1.-zero))]
    event=op['event']
    if event=='EMPTY':return [('OBSERVED_EMPTY',.85*zero)]
    if event=='OVERFLOW_2PLUS':return [('CENSORED_TWO_PLUS',.90*tail_two(total))]
    return [(name,.90*zero*rate*normal(op['mark'],mu+H_MSHIFT[sn]*sig,sd))
            for name,rate,mu,sd in components]


def h_origins(s,row,k):
    # Enumerate B first, then A, preserving the labelled origin identity.
    out=[]
    for b,lb in h_components(s,row['B'],k):
        for a,la in h_components(s,row['A'],k):
            out.append(('A:'+a+'|B:'+b,lb*la))
    return out


def c_weight(s,op):
    # From separately derived N29 scalar count reference, with independent code.
    return scalar.C_part(s,op)


def o_precision(s,ops,k):
    local=deepcopy(ops)
    for sn in ('A','B'):
        if local[sn]['status']=='ACTIVE':
            local[sn]['reading']=local[sn]['reading']-O_MSHIFT[sn]*(2*k-1)
    return scalar.O_posterior(s,local)


def exhaustive(case):
    if (case.get('model_id')!=MODEL_ID or case.get('model_sha256')!=MODEL_SHA
        or case.get('schema')!='FFBBP_P1P2_R4_CALIBRATION_CASE_V1'
        or case.get('source_class')!='SYNTHETIC_OBSERVATION_ONLY'
        or case.get('physical_times')!=[100.,101.]):
        raise ValueError('R4 reference source/model/clock mismatch')
    H=[{row['sensor']:row for row in epoch} for epoch in case['H']]
    C=[{row['sensor']:row for row in epoch} for epoch in case['C']]
    O={row['sensor']:row for row in case['O']}
    states=tuple(phy.enumerate_states())
    hobs={(t,s,k):h_origins(s,H[t],k)
          for t in (0,1) for s in states for k in (0,1)}
    counts={(t,s):c_weight(s,C[t]['B'])*c_weight(s,C[t]['A'])
            for t in (0,1) for s in states}
    Ocomponent={(f,u,k):o_precision((0,f,0,-1,-1,u),O,k)
                for f in (-1,1) for u in (-1,1) for k in (0,1)}
    unnorm={}
    # Deliberately opposite nesting to production: terminal state first,
    # K1 next, source state, K0, sensor origins in B->A order.
    for y in states:
        for k1 in (0,1):
            evidence=counts[(1,y)]*Ocomponent[(y[1],y[-1],k1)][0]
            for x in states:
                step=phy.step(x,y)
                if step<=0:continue
                prior=evidence*phy.init(x)*step*counts[(0,x)]
                for k0 in (0,1):
                    z=prior*calibration_initial(x,k0)*calibration_transition(k0,y,k1)
                    for a1,p1 in hobs[(1,y,k1)]:
                        for a0,p0 in hobs[(0,x,k0)]:
                            p=z*p1*p0
                            if p>0:unnorm[(x,y,k0,k1,a0,a1)]=p
    density=math.fsum(unnorm.values())
    if not math.isfinite(density) or density<=0:raise ValueError('no positive evidence')
    joint={key:p/density for key,p in unnorm.items()}
    if abs(math.fsum(joint.values())-1)>2e-11:raise ValueError('reference normalization')
    return density,joint,Ocomponent


def project(joint,gaussian):
    marg=defaultdict(float);mixed=defaultdict(float)
    for (s0,s1,k0,k1,o0,o1),p in joint.items():
        marg['N0:'+str(s0[0].bit_count())]+=p;marg['N1:'+str(s1[0].bit_count())]+=p
        marg['FIELD_1:'+str(s1[1])]+=p;marg['GROUP_1:'+str(s1[2])]+=p
        marg['NUISANCE_1:'+str(s1[5])]+=p
        marg['K0:'+str(k0)]+=p;marg['K1:'+str(k1)]+=p
        marg['K_PATH:'+str((k0,k1))]+=p
        marg['H_PATH:'+str((s0[0],s1[0]))]+=p
        marg['W1:'+str((s1[3],s1[4]))]+=p
        marg['H_ORIGIN_0:'+o0]+=p;marg['H_ORIGIN_1:'+o1]+=p
        mixed[(s1[1],s1[5],k1)]+=p
        if s1[0]==3:
            marg['BOTH_EXIST']+=p
            if s1[2]==1:marg['BOTH_EXIST_AND_GROUPED']+=p
    marg['P_GROUP_GIVEN_BOTH']=marg['BOTH_EXIST_AND_GROUPED']/marg['BOTH_EXIST'] if marg['BOTH_EXIST'] else None
    components=[]
    for f in (-1,1):
        for u in (-1,1):
            for k in (0,1):
                _,mu,cov=gaussian[(f,u,k)]
                components.append({'field':f,'nuisance':u,'calibration_K1':k,
                                   'weight':float(mixed[(f,u,k)]),'mean':mu.tolist(),
                                   'covariance':cov.tolist()})
    mu=sum((c['weight']*np.asarray(c['mean']) for c in components),np.zeros(2))
    cov=sum((c['weight']*(np.asarray(c['covariance'])+np.outer(c['mean'],c['mean']))
              for c in components),np.zeros((2,2)))-np.outer(mu,mu)
    return dict(marg),mu,(cov+cov.T)*.5,components


def review(case,result,native_joint,tolerance=2e-12):
    evidence,ref,operators=exhaustive(case)
    if set(ref)!=set(native_joint):raise ValueError('R4_FULL_COORDINATE_SUPPORT_MISMATCH')
    if len(result.get('operator_mixture_components',[]))!=8:
        raise ValueError('R4_MISSING_8_COMPONENTS')
    marg,mean,cov,components=project(ref,operators)
    if set(marg)!=set(result['marginals']):raise ValueError('R4_MARGINAL_KEYS_MISMATCH')
    err=max((abs(ref[k]-native_joint[k]) for k in ref),default=0.)
    metrics={'evidence_abs_error':abs(evidence-result['evidence_density']),
             'evidence_relative_error':abs(evidence-result['evidence_density'])/evidence,
             'full_coordinate_max_abs_error':err,
             'projection_max_abs_error':max((abs(v-result['marginals'][k]) for k,v in marg.items() if v is not None),default=0.),
             'O_mean_max_abs_error':float(np.max(np.abs(mean-np.asarray(result['operator_mean'])))),
             'O_full_cov_max_abs_error':float(np.max(np.abs(cov-np.asarray(result['operator_covariance']))))}
    if any(v>tolerance or not math.isfinite(v) for k,v in metrics.items() if k!='evidence_relative_error') or metrics['evidence_relative_error']>1e-10:
        raise ValueError('R4_DIFFERENTIAL_LIMIT_EXCEEDED:'+str(metrics))
    for expected,actual in zip(components,result['operator_mixture_components']):
        if (expected['field'],expected['nuisance'],expected['calibration_K1']) != (actual['field'],actual['nuisance'],actual['calibration_K1']):
            raise ValueError('R4_GAUSSIAN_COMPONENT_IDENTITY')
        if (abs(expected['weight']-actual['weight'])>tolerance or
            np.max(np.abs(np.asarray(expected['mean'])-np.asarray(actual['mean'])))>tolerance or
            np.max(np.abs(np.asarray(expected['covariance'])-np.asarray(actual['covariance'])))>tolerance):
            raise ValueError('R4_GAUSSIAN_COMPONENT_BYTES_CHANGED')
    if result['full_discrete_joint_coordinates'] is not True or result['conditional_operator_X']!='ANALYTIC_EIGHT_COMPONENT_GAUSSIAN_MIXTURE':
        raise ValueError('R4_FULL_POSTERIOR_CLAIM_MISMATCH')
    return {'schema':'FFBBP_P1P2_R4_INDEPENDENT_COMPLETE_JOINT_REVIEW_V1',
            'model_sha256':MODEL_SHA,'source_case_sha256':case['case_sha256'],
            'reference_evidence_density':evidence,'reference_full_joint_entries':len(ref),
            'tolerance_predeclared':tolerance,'metrics':metrics,
            'result':'PASS_SCOPED_SYNTHETIC_FULL_DISCRETE_JOINT',
            'real_physical_calibration':False,'external_scientific_qualification':False,
            'full_programme_release':'DENY_FULL_RELEASE'}
