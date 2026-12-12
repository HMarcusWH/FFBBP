"""Independently organized, source-no-import full-discrete-joint P1P2-R1 oracle.

Reuses frozen W3 independent *physical* law and frozen N29 independent
Gaussian operator algebra. Does NOT import production P1P2-R1 or N29 update
functions or the production F001 factor/ledger implementation. The synthetic
law's parameter values are repeated rather than read from producer output.
Algorithmic independence only: same stipulated generative model, same host.
"""
from __future__ import annotations
from collections import defaultdict
import math
import numpy as np
from ffbbp_research_reference import w3_independent_oracle as phy
from ffbbp_research_reference import n29_independent_variable_oracle as op_ref

MODEL_ID = 'FFBBP_P1P2_R1_SHARED_REPORTING_HGCO_TWO_EPOCH_SYNTHETIC'
MODEL_SHA = '431f9a952db6d0b8ad4d50a4f5b442db08127a0a246b555016461347e27dab1f'
H_SENSOR = {'A':(.40,.77,.10,.65), 'B':(.52,.95,-.17,.70)}
C_SENSOR = {'A':(.60,.90,.25,.55), 'B':(.38,1.15,-.18,.70)}
W = {0:1.,1:.75,2:1.75}
# Local parameter repetition, explicitly NOT imported from producer code.
H_REPORT = {'A': {0:(.85,.90),1:(.53,.59)},
            'B': {0:(.81,.88),1:(.49,.55)}}
C_REPORT = {'A': {0:(.80,.90),1:(.51,.56)},
            'B': {0:(.77,.87),1:(.46,.52)}}


def gaussian(z,m,sd):
    return math.exp(-((z-m)/sd)**2/2.)/(math.sqrt(2.*math.pi)*sd)


def poisson_tail2(lam):
    return 1.-math.exp(-lam)*(1.+lam)


def report_law(lam, status, event, a, b, origin_terms=None):
    if status=='UNAVAILABLE':return [('UNOBSERVED',1.)]
    empty=math.exp(-lam)
    if status=='SCHEDULED_MISSING':return [('REPORT_MISSING',(1.-a)*empty+(1.-b)*(1.-empty))]
    if event=='EMPTY':return [('OBSERVED_EMPTY',a*empty)]
    if event=='OVERFLOW_2PLUS':return [('CENSORED_TWO_PLUS',b*poisson_tail2(lam))]
    if event!='SINGLE' or origin_terms is None:raise ValueError('invalid count outcome')
    return [(key,b*empty*r*density) for key,r,density in origin_terms]


def h_terms(x,op,d):
    if op['status']=='UNAVAILABLE':return [('UNOBSERVED',1.)]
    mask,field,group,w0,w1,u=x
    cl,tar,bias,noise=H_SENSOR[op['sensor']]
    z=1.+.12*u
    terms=[('CLUTTER',cl*z,bias+.04*u,.90)]
    for i,w in enumerate([w0,w1]):
        if mask & (1<<i):
            response=W[w]
            terms.append((f'ENTITY_{i}',tar*z*math.exp(.18*field*response+.06*group),
                          bias+.35*field*response+.04*u,noise))
    lam=sum(v[1] for v in terms)
    marks=[(key,rate,gaussian(op['mark'],mu,sd)) for key,rate,mu,sd in terms] if op['status']=='ACTIVE' and op['event']=='SINGLE' else None
    return report_law(lam,op['status'],op['event'],*H_REPORT[op['sensor']][d],marks)


def origin_joint(x,op,d):
    # Deliberately B-first enumeration; semantic keys are A-first.
    result=[]
    for b,pb in h_terms(x,op['B'],d):
        for a,pa in h_terms(x,op['A'],d):
            result.append(('A:'+a+'|B:'+b,pb*pa))
    return tuple(result)


def c_likelihood(x,op,d):
    if op['status']=='UNAVAILABLE':return 1.
    _,field,_,_,_,u=x
    base,effect,bias,std=C_SENSOR[op['sensor']]
    lam=op['exposure']*base*math.exp((.35 if field==1 else -.20)*effect+.08*u)
    origin=None
    if op['status']=='ACTIVE' and op['event']=='SINGLE':
        mu=bias+(.35 if field==1 else -.30)+.03*u
        origin=[('C_MARK',lam,gaussian(op['mark'],mu,std))]
    return report_law(lam,op['status'],op['event'],*C_REPORT[op['sensor']][d],origin)[0][1]


def initial_d_mass(x,d):
    p_yes=.30
    if x[1]>0:p_yes+=.10
    if x[-1]>0:p_yes+=.05
    return p_yes if d else 1.-p_yes


def propagated_d_mass(d0,y,d1):
    p_yes=.16+(.45 if d0 else 0.)
    if y[1]>0:p_yes+=.10
    if y[-1]>0:p_yes+=.05
    return p_yes if d1 else 1.-p_yes


def exhaustive(case):
    if case.get('model_id')!=MODEL_ID or case.get('model_sha256')!=MODEL_SHA or case.get('source_class')!='SYNTHETIC_OBSERVATION_ONLY' or case.get('physical_times')!=[100.,101.]:
        raise ValueError('independent model/clock/source mismatch')
    H=[{v['sensor']:v for v in group} for group in case['H']]
    C=[{v['sensor']:v for v in group} for group in case['C']]
    O={v['sensor']:v for v in case['O']}
    states=tuple(phy.enumerate_states())
    emissions={};counts={}
    for epoch in (0,1):
        for state in states:
            for d in (0,1):
                emissions[(epoch,state,d)]=origin_joint(state,H[epoch],d)
                counts[(epoch,state,d)]=c_likelihood(state,C[epoch]['B'],d)*c_likelihood(state,C[epoch]['A'],d)
    # O is handled by separate precision-matrix Gaussian conditioning.
    operators={(f,u):op_ref.O_posterior((0,f,0,-1,-1,u),O) for f in (-1,1) for u in (-1,1)}
    unnormalized={}
    # Terminal-state-first, then d1, initial-state, d0: different nesting
    # and origin-factor multiplication order from native source.
    for y in states:
        op_density=operators[(y[1],y[-1])][0]
        for d1 in (0,1):
            cy=counts[(1,y,d1)]*op_density
            for x in states:
                k=phy.step(x,y)
                if k<=0:continue
                w=phy.init(x)*k*cy
                if not w:continue
                for d0 in (0,1):
                    z=w*initial_d_mass(x,d0)*propagated_d_mass(d0,y,d1)*counts[(0,x,d0)]
                    for a1,q1 in emissions[(1,y,d1)]:
                        for a0,q0 in emissions[(0,x,d0)]:
                            v=z*q1*q0
                            if v>0:unnormalized[(x,y,d0,d1,a0,a1)]=v
    evidence=math.fsum(unnormalized.values())
    if evidence<=0 or not math.isfinite(evidence):raise ValueError('reference evidence invalid')
    joint={k:v/evidence for k,v in unnormalized.items()}
    if abs(math.fsum(joint.values())-1)>1e-11:raise ValueError('reference full joint unnormalized')
    return evidence,joint,operators


def independently_project(joint,operators):
    p=defaultdict(float);mixed=defaultdict(float)
    for (s0,s1,d0,d1,a0,a1),q in joint.items():
        p['N0:'+str(s0[0].bit_count())]+=q;p['N1:'+str(s1[0].bit_count())]+=q
        p['FIELD_1:'+str(s1[1])]+=q;p['GROUP_1:'+str(s1[2])]+=q
        p['NUISANCE_1:'+str(s1[5])]+=q
        p['D0:'+str(d0)]+=q;p['D1:'+str(d1)]+=q
        p['D_PATH:'+str((d0,d1))]+=q
        p['H_PATH:'+str((s0[0],s1[0]))]+=q
        p['W1:'+str((s1[3],s1[4]))]+=q
        p['H_ORIGIN_0:'+a0]+=q;p['H_ORIGIN_1:'+a1]+=q
        mixed[(s1[1],s1[5])]+=q
        if s1[0]==3:
            p['BOTH_EXIST']+=q
            if s1[2]==1:p['BOTH_EXIST_AND_GROUPED']+=q
    p['P_GROUP_GIVEN_BOTH']=p['BOTH_EXIST_AND_GROUPED']/p['BOTH_EXIST'] if p['BOTH_EXIST'] else None
    mean=sum((v*operators[k][1] for k,v in mixed.items()),np.zeros(2))
    cov=sum((v*(operators[k][2]+np.outer(operators[k][1],operators[k][1])) for k,v in mixed.items()),np.zeros((2,2)))-np.outer(mean,mean)
    components=[{'field':f,'nuisance':u,'weight':float(mixed[(f,u)]),
       'mean':operators[(f,u)][1].tolist(),'covariance':operators[(f,u)][2].tolist()}
       for f in (-1,1) for u in (-1,1)]
    return dict(p),mean,(cov+cov.T)*.5,components


def review(case,result,native_joint,tolerance=2e-12):
    """Exact full-key comparison, not just endpoint marginals."""
    ev,ref,operators=exhaustive(case)
    if set(native_joint)!=set(ref):raise ValueError('full discrete joint support mismatch')
    delta=max((abs(ref[k]-native_joint[k]) for k in ref),default=0.)
    mp,mu,cov,components=independently_project(ref,operators)
    if set(mp)!=set(result['marginals']):raise ValueError('projection key mismatch')
    metric={
       'evidence_abs_error':abs(ev-result['evidence_density']),
       'evidence_relative_error':abs(ev-result['evidence_density'])/ev,
       'max_full_joint_coordinate_abs_error':delta,
       'max_projection_abs_error':max(abs(v-result['marginals'][k]) for k,v in mp.items() if v is not None),
       'operator_mean_max_abs_error':float(np.max(np.abs(mu-np.array(result['operator_mean'])))),
       'operator_full_covariance_max_abs_error':float(np.max(np.abs(cov-np.array(result['operator_covariance'])))),
    }
    if len(result.get('operator_mixture_components',[]))!=4:
        raise ValueError('conditional Gaussian mixture table missing')
    for source,expected in zip(result['operator_mixture_components'],components):
        if (source['field'],source['nuisance'])!=(expected['field'],expected['nuisance']):
            raise ValueError('conditional Gaussian component mapping mismatch')
        if abs(source['weight']-expected['weight'])>tolerance or           np.max(np.abs(np.asarray(source['mean'])-np.asarray(expected['mean'])))>tolerance or           np.max(np.abs(np.asarray(source['covariance'])-np.asarray(expected['covariance'])))>tolerance:
            raise ValueError('conditional Gaussian component discrepancy')
    if any(not math.isfinite(x) or x>tolerance for k,x in metric.items() if k!='evidence_relative_error') or metric['evidence_relative_error']>1e-10:
        raise ValueError('independent full-joint discrepancy exceeded frozen tolerance '+str(metric))
    if result['full_discrete_joint_coordinates'] is not True or result['conditional_operator_X']!='ANALYTIC_GAUSSIAN_MIXTURE':
        raise ValueError('incorrect joint/exactness claim')
    return {'schema':'FFBBP_P1P2_R1_INDEPENDENT_FULL_JOINT_REVIEW_V1',
            'source_case_sha256':case['case_sha256'],
            'model_sha256':MODEL_SHA,'reference_full_joint_entries':len(ref),
            'reference_evidence_density':ev,'tolerance_predeclared':tolerance,
            'metrics':metric,'result':'PASS_SCOPED_FULL_DISCRETE_JOINT_REFERENCE',
            'external_scientific_qualification':False,'claim':'SOFT_ONLY'}
