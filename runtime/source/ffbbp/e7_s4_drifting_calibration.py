"""E7-S4 bounded Markov-drifting sensor gains with exogenous calibration checks.

Exact finite HMM over (mechanism-specific hidden physical state, 3x3 gain state).
Calibration checks are synthetic known-reference measurements of the INSTRUMENT,
not a view of the world's hidden physical field or a certification of standards.
No generator/oracle imports. No observational alias attribution or E3/G transfer.
"""
from __future__ import annotations
import math
import numpy as np
from .common import Refusal
from .e7_mechanism_reference import FAMILIES,default_bank,hidden_states,initial_distribution,transition_matrix,sha,sigmoid
from .e7_s2_probe import emission,validate_s2
from .e7_s3_calibration import PROBE_GAINS,ENV_GAINS,PROBE_PRIOR,ENV_PRIOR

S4_MEASURE='E7_S4_BINARY_OPPORTUNITIES_WITH_EXOGENOUS_INSTRUMENT_REFERENCES_V1'
THRESHOLD=.85
MIN_REFERENCE_BY_INSTRUMENT=8
OOD_LOWER_TAIL_ALPHA=.01
PROBE_STAY=.82
ENV_STAY=.82
GRID=tuple((float(p),float(e)) for p in PROBE_GAINS for e in ENV_GAINS)
GRID_PRIOR=np.asarray([a*b for a in PROBE_PRIOR for b in ENV_PRIOR],dtype=float)


def calibration_transition(p_stay=PROBE_STAY,e_stay=ENV_STAY):
    if any(type(p) not in (int,float) or not math.isfinite(p) or not 0<=p<=1 for p in (p_stay,e_stay)):
        raise Refusal('invalid S4 gain drift probability')
    def axis(n,stay):
        # symmetric reversible kernel, marginal stationary uniform (not a claim about real instruments)
        return np.full((n,n),(1.-stay)/(n-1))+np.eye(n)*(stay-(1.-stay)/(n-1))
    t=np.kron(axis(len(PROBE_GAINS),p_stay),axis(len(ENV_GAINS),e_stay))
    if not np.allclose(t.sum(axis=1),1,atol=1e-14):raise Refusal('calibration transition not normalized')
    return t


def validate_s4(records):
    if not isinstance(records,(list,tuple)) or not 1<=len(records)<=32:raise Refusal('S4 requires 1..32 epochs')
    old=[];reference=[]
    for t,r in enumerate(records):
        if not isinstance(r,dict) or set(r)!={'epoch','channels','physical_probes','environment_probe','calibration_checks'}:
            raise Refusal('S4 exact source schema (no oracle fields) required')
        c=r['calibration_checks']
        if not isinstance(c,dict) or set(c)!={'physical_probe','environment_probe'}:
            raise Refusal('S4 explicit independent calibration-reference roles required')
        for role in ('physical_probe','environment_probe'):
            a=c[role]
            if not isinstance(a,(list,tuple)) or len(a)!=2 or any(x is not None and (type(x) is not int or x not in (0,1)) for x in a):
                raise Refusal('S4 reference marks binary or explicit null')
        old.append({k:r[k] for k in ('epoch','channels','physical_probes','environment_probe')})
        reference.append((tuple(c['physical_probe']),tuple(c['environment_probe'])))
    rows=validate_s2(old)
    return rows,tuple(reference)


def reference_probability(ref,pg,eg):
    # Two known standards 0,1 per instrument; reference outcomes are independent of hidden physical field.
    p=1.
    for pair,g in ((ref[0],pg),(ref[1],eg)):
        for stimulus,out in enumerate(pair):
            if out is None:continue
            success=sigmoid(g*(2*stimulus-1))
            p*=success if out==1 else (1-success)
    return p


def reference_counts(refs):
    nums=[0,0];correct=[0,0]
    for r in refs:
        for i,arr in enumerate(r):
            for stimulus,val in enumerate(arr):
                if val is None:continue
                nums[i]+=1;correct[i]+=int(val==stimulus)
    return nums,correct


def _lower_binomial_tail(k,n,p):
    if n==0:return 1.
    return min(1.,math.fsum(math.comb(n,i)*p**i*(1-p)**(n-i) for i in range(k+1)))


def calibration_reference_guard(refs,min_by_instrument=MIN_REFERENCE_BY_INSTRUMENT,alpha=OOD_LOWER_TAIL_ALPHA):
    if type(min_by_instrument) is not int or not 1<=min_by_instrument<=64:raise Refusal('invalid S4 calibration count gate')
    if type(alpha) not in (float,int) or not 0<alpha<1:raise Refusal('invalid S4 lower-tail alpha')
    counts,correct=reference_counts(refs)
    conservative_p=[sigmoid(min(PROBE_GAINS)),sigmoid(min(ENV_GAINS))]
    lows=[_lower_binomial_tail(k,n,p) for k,n,p in zip(correct,counts,conservative_p)]
    status=('ABSTAIN_REFERENCE_UNAVAILABLE' if min(counts)<min_by_instrument else
            'ABSTAIN_REFERENCE_OUT_OF_SUPPORT' if min(lows)<alpha else 'NOT_REJECTED_WITHIN_DECLARED_REFERENCE_RANGE')
    return {'status':status,'reference_checks_per_instrument':counts,
            'reference_correct_per_instrument':correct,'conservative_lower_tail_probability':lows,
            'minimum_admitted_reference_success':conservative_p,'alpha':float(alpha),
            'non_rejection_is_not_calibration_certification':True}


def _logsumexp(xs):
    m=max(xs)
    if not math.isfinite(m):raise Refusal('invalid evidence normalizer')
    return m+math.log(math.fsum(math.exp(x-m) for x in xs))


def likelihoods(records,*,p_stay=PROBE_STAY,e_stay=ENV_STAY):
    rows,refs=validate_s4(records)
    tcal=calibration_transition(p_stay,e_stay)
    calibration_rates=np.asarray([[reference_probability(r,pg,eg) for pg,eg in GRID] for r in refs])
    if not np.all(np.isfinite(calibration_rates)) or np.any(calibration_rates<=0):
        raise Refusal('invalid reference likelihood')
    model_logs=[];final_cal=[]
    for model in default_bank():
        states=hidden_states(model); tstate=np.asarray(transition_matrix(model),dtype=float)
        a=np.outer(np.asarray(initial_distribution(model),dtype=float),GRID_PRIOR)
        logz=0.
        for t,row in enumerate(rows):
            if t:
                a=tstate.T@(a@tcal)
            # Gaussian-free finite categorical emissions; reference checks apply only to gain.
            e=np.asarray([[emission(model,s,row,pg,eg) for pg,eg in GRID] for s in states],dtype=float)
            a*=e*calibration_rates[t][None,:]
            z=float(np.sum(a))
            if not math.isfinite(z) or z<=0:raise Refusal('S4 nonpositive normalizer')
            a/=z;logz+=math.log(z)
        model_logs.append(logz)
        final_cal.append(np.sum(a,axis=0))
    return model_logs,final_cal,rows,refs


def compare_s4(observations,*,holdout_start=None,p_stay=PROBE_STAY,e_stay=ENV_STAY,
               threshold=THRESHOLD,min_reference=MIN_REFERENCE_BY_INSTRUMENT,
               ood_alpha=OOD_LOWER_TAIL_ALPHA):
    if type(threshold) not in (int,float) or not 0<threshold<1:raise Refusal('invalid field threshold')
    logs,cals,rows,refs=likelihoods(observations,p_stay=p_stay,e_stay=e_stay)
    z=_logsumexp([math.log(1/7)+x for x in logs])
    probs=[math.exp(math.log(1/7)+x-z) for x in logs]
    if abs(math.fsum(probs)-1)>1e-11:raise Refusal('S4 model posterior fails normalization')
    if abs(logs[5]-logs[6])>1e-12:raise Refusal('S4 observational alias likelihood differs')
    pfield=probs[1]+probs[4];alias=probs[5]+probs[6]
    guard=calibration_reference_guard(refs,min_reference,ood_alpha)
    if pfield>=threshold:
        decision='DETECT_FIELD_WITHIN_S4_FINITE_MODEL' if guard['status']=='NOT_REJECTED_WITHIN_DECLARED_REFERENCE_RANGE' else guard['status']
    elif pfield<=1-threshold:
        decision='NO_STRONG_FIELD_EVIDENCE' if guard['status']=='NOT_REJECTED_WITHIN_DECLARED_REFERENCE_RANGE' else guard['status']
    else:
        decision='ABSTAIN_INSUFFICIENT_DISCRIMINATION' if guard['status']=='NOT_REJECTED_WITHIN_DECLARED_REFERENCE_RANGE' else guard['status']
    calibration_end=[math.fsum(p*c[i] for p,c in zip(probs,cals)) for i in range(len(GRID))]
    result={'status':'E7_S4_DRIFTING_CALIBRATION_WITH_EXOGENOUS_REFERENCE',
        'claim':'SOFT_ONLY','reference_measure':S4_MEASURE,
        'observation_digest':sha(observations),
        'bank_digest':sha([m.to_dict() for m in default_bank()]),
        'gain_states':[{'probe_gain':pg,'environment_gain':eg,'last_epoch_probability':float(calibration_end[i])} for i,(pg,eg) in enumerate(GRID)],
        'gain_transitions':{'probe_stay':p_stay,'environment_stay':e_stay,'evolving_not_global':True},
        'model_log_marginal_evidence':dict(zip(FAMILIES,logs)),
        'model_posterior':dict(zip(FAMILIES,probs)),
        'physical_field_class_probability':pfield,
        'selective_decision':decision,
        'reference_guard':guard,
        'decision_threshold':float(threshold),
        'equivalent_alias_conditional':[probs[5]/alias,probs[6]/alias],
        'equivalent_alias_attribution':'NOT_IDENTIFIABLE',
        'calibration_standards_external_authenticity_established':False,
        'out_of_support_non_rejection_not_proof':True,
        'not_a_general_calibration_robustness_guarantee':True,
        'unqualified_E3G_and_real_domain':True}
    if holdout_start is not None:
        if type(holdout_start) is not int or not 1<=holdout_start<len(rows):raise Refusal('invalid S4 holdout')
        prelogs=likelihoods(observations[:holdout_start],p_stay=p_stay,e_stay=e_stay)[0]
        result['heldout_mixture_log_score']=z-_logsumexp([math.log(1/7)+x for x in prelogs])
        result['heldout_independent_null_log_score']=logs[0]-prelogs[0]
        result['holdout_start']=holdout_start
    return result
