"""E7-S5 finite calibration + fallible-standards integrity reference subprofile.

Exact normalized HMM over (physical hidden state, two Markov sensor gains,
Markov reference-integrity state). Nominal standard labels are fallible.
Independent synthetic witness marks measure the *actual* standard, not a field.
Reference-only evidence determines conservative abstention diagnostics.
No import of synthetic generator or oracle. No physical calibration certificate.
"""
from __future__ import annotations
import math
import numpy as np
from .common import Refusal
from .e7_mechanism_reference import FAMILIES, default_bank, hidden_states, initial_distribution,transition_matrix,sha,sigmoid
from .e7_s2_probe import emission
from .e7_s4_drifting_calibration import validate_s4

S5_MEASURE='E7_S5_BINARY_PHYSICAL_PROBES_PLUS_FALLIBLE_REFERENCE_AND_SYNTHETIC_WITNESS_V1'
# Wider finite support than S4, not unrestricted continuous sensor reliability.
PROBE_GAINS=(.15,1.10,2.65)
ENV_GAINS=(.12,.65,1.80)
PG_PRIOR=(.25,.40,.35)
EG_PRIOR=(.25,.40,.35)
PROBE_STAY=.80
ENV_STAY=.80
# Reference labels may be corrupt for a period, and may recover independently
# of sensor gain and physical field. 0=nominal valid, 1=potential label flip.
TRUST_PRIOR=(.90,.10)
TRUST_TRANSITION=((.96,.04),(.25,.75))
FLIP_PROB=(0.,.40)
# Independent witness accuracy is *assumed*, not externally verified.
WITNESS_ACCURACY=.94
GRID=tuple((float(p),float(e),z) for p in PROBE_GAINS for e in ENV_GAINS for z in (0,1))
PRIOR=np.asarray([PG_PRIOR[i]*EG_PRIOR[j]*TRUST_PRIOR[z] for i in range(3) for j in range(3) for z in (0,1)],dtype=float)
THRESHOLD=.85
MIN_REFERENCES=8
MIN_WITNESSES=8
MAX_REFERENCE_CORRUPT_PROB=.35
MAX_BOUNDARY_PROB=.94


def _axis(stay):
    return np.asarray([[stay,(1-stay)/2,(1-stay)/2],[(1-stay)/2,stay,(1-stay)/2],[(1-stay)/2,(1-stay)/2,stay]],dtype=float)


def gain_integrity_transition(p_stay=PROBE_STAY,e_stay=ENV_STAY):
    for p in (p_stay,e_stay):
        if type(p) not in (int,float) or not math.isfinite(p) or not 0<=p<=1:raise Refusal('invalid S5 Markov gain stay')
    matrix=np.kron(np.kron(_axis(p_stay),_axis(e_stay)),np.asarray(TRUST_TRANSITION))
    if matrix.shape!=(18,18) or np.min(matrix)<0 or not np.allclose(matrix.sum(axis=1),1,atol=1e-13):
        raise Refusal('S5 calibration-integrity transition not normalized')
    return matrix


def validate_s5(records):
    if not isinstance(records,(list,tuple)) or not 1<=len(records)<=32:raise Refusal('S5 requires 1..32 epochs')
    s4=[];audits=[]
    for t,r in enumerate(records):
        if not isinstance(r,dict) or set(r)!={'epoch','channels','physical_probes','environment_probe','calibration_checks','reference_audits'}:
            raise Refusal('S5 exact observation-only schema required: no oracle or unknown fields')
        a=r['reference_audits']
        if not isinstance(a,dict) or set(a)!={'physical_probe','environment_probe'}:raise Refusal('S5 independent witness roles missing')
        for role in ('physical_probe','environment_probe'):
            marks=a[role]
            if not isinstance(marks,(list,tuple)) or len(marks)!=2 or any(v is not None and (type(v) is not int or v not in (0,1)) for v in marks):
                raise Refusal('S5 witness marks must be explicit 0,1,null')
        s4.append({k:r[k] for k in ('epoch','channels','physical_probes','environment_probe','calibration_checks')})
        audits.append((tuple(a['physical_probe']),tuple(a['environment_probe'])))
    rows,refs=validate_s4(s4)
    return rows,refs,tuple(audits)


def _bernoulli(x,p):
    return 1. if x is None else p if x==1 else 1-p


def reference_and_witness_probability(ref,audit,pg,eg,trust):
    """Marginalize each actual standard once for joint reference/witness marks.

    Conditional on true standard v, instrument reference result y and separate
    witness a are independent; marginally they are NOT independent when nominal
    standard labels can be wrong. This joint sum avoids false certainty.
    """
    q=FLIP_PROB[trust];prob=1.
    for i,(pair,marks,g) in enumerate(zip(ref,audit,(pg,eg))):
        for nominal,(observed,witness) in enumerate(zip(pair,marks)):
            if observed is None and witness is None:continue
            p=0.
            for actual in (0,1):
                pa=(1-q) if actual==nominal else q
                pi=sigmoid(g*(2*actual-1))
                pw=WITNESS_ACCURACY if actual==1 else 1-WITNESS_ACCURACY
                p+=pa*_bernoulli(observed,pi)*_bernoulli(witness,pw)
            prob*=p
    return prob


def _logsumexp(xs):
    mx=max(xs)
    if not math.isfinite(mx):raise Refusal('S5 invalid model normalizer')
    return mx+math.log(math.fsum(math.exp(x-mx) for x in xs))


def _ref_rates(refs,audits):
    a=np.asarray([[reference_and_witness_probability(r,w,pg,eg,z) for pg,eg,z in GRID]
                  for r,w in zip(refs,audits)],dtype=float)
    if a.shape[1]!=18 or not np.all(np.isfinite(a)) or np.any(a<=0):raise Refusal('S5 invalid reference+witness likelihood')
    return a


def _reference_only_summary(refs,audits,transition,ref_rates):
    a=PRIOR.copy()
    for t in range(len(refs)):
        if t:a=a@transition
        a*=ref_rates[t];denom=float(np.sum(a))
        if not denom>0 or not math.isfinite(denom):raise Refusal('S5 reference-only evidence nonpositive')
        a/=denom
    counts=[0,0];wcounts=[0,0];conflicts=[0,0]
    for r,w in zip(refs,audits):
        for i in (0,1):
            for x,y in zip(r[i],w[i]):
                if x is not None:counts[i]+=1
                if y is not None:wcounts[i]+=1
                if x is not None and y is not None and x!=y:conflicts[i]+=1
    p_corrupt=float(math.fsum(a[i] for i,(_,_,z) in enumerate(GRID) if z==1))
    p_minp=float(math.fsum(a[i] for i,(p,e,z) in enumerate(GRID) if p==min(PROBE_GAINS)))
    p_mine=float(math.fsum(a[i] for i,(p,e,z) in enumerate(GRID) if e==min(ENV_GAINS)))
    if min(counts)<MIN_REFERENCES or min(wcounts)<MIN_WITNESSES:
        status='ABSTAIN_INSUFFICIENT_INDEPENDENT_REFERENCE'
    elif p_corrupt>MAX_REFERENCE_CORRUPT_PROB:
        status='ABSTAIN_REFERENCE_INTEGRITY_AMBIGUOUS'
    elif max(p_minp,p_mine)>MAX_BOUNDARY_PROB:
        status='ABSTAIN_CALIBRATION_AT_SUPPORT_BOUNDARY'
    else:status='NOT_REJECTED_FINITE_REFERENCE_MODEL'
    return {'status':status,'reference_marks_per_instrument':counts,
            'independent_witness_marks_per_instrument':wcounts,
            'reference_witness_conflicts':conflicts,
            'reference_only_last_corrupt_probability':p_corrupt,
            'reference_only_last_minimum_probe_gain_probability':p_minp,
            'reference_only_last_minimum_environment_gain_probability':p_mine,
            'abstention_thresholds':{'corrupt_probability':MAX_REFERENCE_CORRUPT_PROB,
                                     'minimum_gain_boundary_probability':MAX_BOUNDARY_PROB,
                                     'reference_count':MIN_REFERENCES,'witness_count':MIN_WITNESSES},
            'witness_authenticity_independently_established':False,
            'passing_is_not_correct_calibration_certificate':True}


def likelihoods(records):
    rows,refs,audits=validate_s5(records)
    tcal=gain_integrity_transition()
    reference_rates=_ref_rates(refs,audits)
    model_logs=[];final_cal=[]
    for model in default_bank():
        states=hidden_states(model)
        trans=np.asarray(transition_matrix(model),dtype=float)
        a=np.outer(np.asarray(initial_distribution(model),dtype=float),PRIOR)
        zsum=0.
        for t,row in enumerate(rows):
            if t:a=trans.T@(a@tcal)
            e=np.asarray([[emission(model,s,row,pg,eg) for pg,eg,z in GRID] for s in states],dtype=float)
            a*=e*reference_rates[t][None,:]
            z=float(np.sum(a))
            if not z>0 or not math.isfinite(z):raise Refusal('S5 zero or invalid likelihood')
            a/=z;zsum+=math.log(z)
        model_logs.append(zsum)
        final_cal.append(np.sum(a,axis=0))
    guard=_reference_only_summary(refs,audits,tcal,reference_rates)
    return model_logs,final_cal,guard,rows


def compare_s5(records,*,holdout_start=None,threshold=THRESHOLD):
    if type(threshold) not in (float,int) or not 0<threshold<1:raise Refusal('S5 invalid threshold')
    logs,cals,guard,rows=likelihoods(records)
    z=_logsumexp([math.log(1/7)+l for l in logs])
    probs=[math.exp(math.log(1/7)+l-z) for l in logs]
    if abs(math.fsum(probs)-1)>1e-11:raise Refusal('S5 normalized model posterior violated')
    if abs(logs[5]-logs[6])>1e-12:raise Refusal('S5 alias differs unexpectedly')
    pf=probs[1]+probs[4];pa=probs[5]+probs[6]
    if guard['status']!='NOT_REJECTED_FINITE_REFERENCE_MODEL':decision=guard['status']
    elif pf>=threshold:decision='DETECT_FIELD_WITHIN_S5_FINITE_MODEL'
    elif pf<=1-threshold:decision='NO_STRONG_FIELD_EVIDENCE'
    else:decision='ABSTAIN_INSUFFICIENT_DISCRIMINATION'
    cal_end=[float(math.fsum(p*c[i] for p,c in zip(probs,cals))) for i in range(18)]
    out={'status':'E7_S5_FINITE_GAIN_DRIFT_AND_REFERENCE_INTEGRITY',
         'claim':'SOFT_ONLY','reference_measure':S5_MEASURE,
         'observation_digest':sha(records),
         'bank_digest':sha([m.to_dict() for m in default_bank()]),
         'mechanism_log_evidence':dict(zip(FAMILIES,logs)),
         'model_posterior':dict(zip(FAMILIES,probs)),
         'physical_field_class_probability':pf,
         'decision_threshold':float(threshold),'selective_decision':decision,
         'reference_guard':guard,
         'calibration_posterior_last':[{'probe_gain':pg,'environment_gain':eg,
                 'reference_corruption_state':trust,'probability':cal_end[i]}
                 for i,(pg,eg,trust) in enumerate(GRID)],
         'equivalent_alias_conditional':[probs[5]/pa,probs[6]/pa],
         'equivalent_alias_attribution':'NOT_IDENTIFIABLE',
         'calibration_support_bounded':True,'reference_witness_fidelity_externally_certified':False,
         'real_world_causal_identification':False,
         'unqualified_E3G_and_real_domain':True}
    if holdout_start is not None:
        if type(holdout_start) is not int or not 1<=holdout_start<len(rows):raise Refusal('S5 invalid holdout epoch')
        pre=likelihoods(records[:holdout_start])[0]
        out['heldout_mixture_log_score']=z-_logsumexp([math.log(1/7)+l for l in pre])
        out['heldout_independent_null_log_score']=logs[0]-pre[0]
        out['holdout_start']=holdout_start
    return out
