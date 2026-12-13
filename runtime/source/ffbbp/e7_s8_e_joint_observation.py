"""E7-S8-E: explicitly normalized joint calibration response/selection model.

Research-only *alternative* S5 observation measure. Never silently substitute
for S5, S8-A/B/C/D custody/calibration, or action/causal authority. The
physical S5 transition, probe/channel emission and 18-state calibration
Markov chain are retained without change. Actual standards are summed ONCE.

Four per-epoch nominal standard opportunities are each observed through two
conditionally dependent instruments. `None` is *not scheduled*, 'M' means
*scheduled but outcome missing*, 0/1 are scheduled reported outcomes.
Selection is conditional on the latent correctness indicator, so M is evidence.
Correlation is a mixture of independent correctness bits and a common-uniform
(comonotone) correctness-bit coupling. Both arms have identical single-sensor
conditional marginal accuracy; shared correctness changes only their joint law.
"""
from __future__ import annotations
from dataclasses import dataclass
from itertools import product
import math
import numpy as np
from .common import Refusal
from .e7_mechanism_reference import FAMILIES,default_bank,hidden_states,initial_distribution,transition_matrix,sha,sigmoid
from .e7_s2_probe import emission
from .e7_s5_reference_integrity import (GRID,PRIOR,FLIP_PROB,WITNESS_ACCURACY,
                                         gain_integrity_transition,validate_s5)

MEASURE = 'E7_S8_E_JOINT_REFERENCE_WITNESS_CORRECTNESS_CORRELATION_AND_MNAR_REPORTING_V1'
MISSING = 'M'  # explicitly scheduled and unobserved; never interchangeable with None
PROFILE_KEYS = frozenset(('rho','reference_report_if_correct','reference_report_if_wrong',
                          'witness_report_if_correct','witness_report_if_wrong'))

@dataclass(frozen=True)
class SelectionProfile:
    rho:float
    reference_report_if_correct:float
    reference_report_if_wrong:float
    witness_report_if_correct:float
    witness_report_if_wrong:float

    def __post_init__(self):
        if any(type(getattr(self,k)) not in (float,int) or
               not math.isfinite(getattr(self,k)) or not 0<=getattr(self,k)<=1
               for k in self.__dataclass_fields__):
            raise Refusal('S8E directly constructed profile invalid')

    @classmethod
    def from_dict(cls,obj):
        if type(obj) is not dict or set(obj)!=PROFILE_KEYS:
            raise Refusal('S8E exact five-parameter selection profile required')
        if any(type(v) not in (float,int) or not math.isfinite(v) or not 0<=v<=1
               for v in obj.values()):
            raise Refusal('S8E selection/correlation parameters must be finite probabilities in [0,1]')
        return cls(**{k:float(obj[k]) for k in cls.__dataclass_fields__})

    def to_dict(self):return {k:getattr(self,k) for k in self.__dataclass_fields__}


def _mark(value):
    return value is None or value=='M' or (type(value) is int and value in (0,1))


def _observed_factor(mark, actual, correct, probability_report):
    if mark is None: return 1.0 # exogenous not scheduled
    if mark=='M': return 1.0-probability_report
    return probability_report if mark==(actual if correct else 1-actual) else 0.0


def correctness_joint(prob_reference,prob_witness,rho):
    """Four joint correctness outcomes (c_ref,c_witness), same marginals.

    With probability rho, both correctness flags share one U~Unif(0,1).
    With probability 1-rho flags are independent. Nonnegative all [0,1].
    """
    if any(type(v) not in (float,int) or not math.isfinite(v) or v<0 or v>1
           for v in (prob_reference,prob_witness,rho)):
        raise Refusal('S8E invalid joint Bernoulli parameters')
    p11=(1-rho)*prob_reference*prob_witness+rho*min(prob_reference,prob_witness)
    return {(True,True):p11,
            (True,False):(1-rho)*prob_reference*(1-prob_witness)+rho*max(0.,prob_reference-prob_witness),
            (False,True):(1-rho)*(1-prob_reference)*prob_witness+rho*max(0.,prob_witness-prob_reference),
            (False,False):(1-rho)*(1-prob_reference)*(1-prob_witness)+rho*(1-max(prob_reference,prob_witness))}


def pair_observation_probability(nominal, measured,witness,gain,trust, profile):
    """One normalized *scheduled/reporting* pair; actual standard summed once.

    Under (rho=0, all reporting propensities=1), agrees numerically with
    original S5 reference-and-witness factor for binary/None observations.
    """
    if type(nominal) is not int or nominal not in (0,1) or not _mark(measured) or not _mark(witness):
        raise Refusal('S8E nominal and observation marks invalid')
    if not isinstance(profile,SelectionProfile) or type(trust) is not int or trust not in (0,1) or \
       type(gain) not in (float,int) or not math.isfinite(gain) or gain<0 or gain>6:
        raise Refusal('S8E invalid gain, reference integrity, or profile')
    if measured is None and witness is None:return 1.0
    q=FLIP_PROB[trust]
    r=sigmoid(float(gain)); w=WITNESS_ACCURACY
    flags=correctness_joint(r,w,profile.rho)
    total=0.0
    for actual in (0,1):
        pa=(1-q) if actual==nominal else q
        conditional=0.0
        for (cr,cw),mass in flags.items():
            ar=profile.reference_report_if_correct if cr else profile.reference_report_if_wrong
            aw=profile.witness_report_if_correct if cw else profile.witness_report_if_wrong
            conditional+=mass*_observed_factor(measured,actual,cr,ar)*_observed_factor(witness,actual,cw,aw)
        total+=pa*conditional
    if not math.isfinite(total) or not -1e-13<=total<=1+1e-13:
        raise Refusal('S8E joint likelihood outside probability bounds')
    return min(1.,max(0.,total))


def validate_s8e(records,profiles):
    if type(records) not in (list,tuple) or not 1<=len(records)<=16:
        raise Refusal('S8E supports 1..16 physical epochs in its bounded research profile')
    if type(profiles) is not list or len(profiles)!=len(records):
        raise Refusal('S8E one precommitted explicit profile per epoch required')
    parsed=tuple(SelectionProfile.from_dict(p) for p in profiles)
    cleaned=[];raw=[]
    for record in records:
        if type(record) is not dict or set(record)!={'epoch','channels','physical_probes','environment_probe','calibration_checks','reference_audits'}:
            raise Refusal('S8E requires exact S5 schema with explicit M selection events')
        clone=dict(record)
        refs={}; audits={}
        for key,container in (('calibration_checks',refs),('reference_audits',audits)):
            v=record[key]
            if type(v) is not dict or set(v)!={'physical_probe','environment_probe'}:raise Refusal('S8E both standard roles required')
            for sensor,marks in v.items():
                if type(marks) not in (tuple,list) or len(marks)!=2 or not all(_mark(x) for x in marks):
                    raise Refusal('S8E calibration/witness requires 0/1/M/null at each nominal standard')
                container[sensor]=list(marks)
        raw.append((refs,audits))
        clone['calibration_checks']={k:[None if v=='M' else v for v in marks] for k,marks in refs.items()}
        clone['reference_audits']={k:[None if v=='M' else v for v in marks] for k,marks in audits.items()}
        cleaned.append(clone)
    rows,_,_=validate_s5(cleaned)
    return rows,tuple(raw),parsed


def _calibration_likelihood(refs,audits,pg,eg,trust,profile):
    out=1.0
    for sensor,g in (('physical_probe',pg),('environment_probe',eg)):
        for nominal in (0,1):
            out*=pair_observation_probability(nominal,refs[sensor][nominal],audits[sensor][nominal],g,trust,profile)
    return out


def likelihoods_extended(records,profiles):
    rows,raw,parsed=validate_s8e(records,profiles)
    tcal=gain_integrity_transition()
    refs=np.asarray([[_calibration_likelihood(ref,audit,pg,eg,z,profile)
                      for pg,eg,z in GRID] for (ref,audit),profile in zip(raw,parsed)],dtype=float)
    if refs.shape!=(len(records),18) or not np.all(np.isfinite(refs)) or np.any(refs < 0):
        raise Refusal('S8E invalid joint selection/reference/witness likelihood')
    logs=[]
    for model in default_bank():
        states=hidden_states(model)
        trans=np.asarray(transition_matrix(model),dtype=float)
        a=np.outer(np.asarray(initial_distribution(model),dtype=float),PRIOR)
        logz=0.0
        for t,row in enumerate(rows):
            if t:a=trans.T@(a@tcal)
            sig=np.asarray([[emission(model,s,row,pg,eg) for pg,eg,_ in GRID] for s in states])
            a*=sig*refs[t][None,:]
            den=float(np.sum(a))
            if not math.isfinite(den) or den<=0:
                raise Refusal('S8E zero/invalid likelihood under source-conditioned model')
            a/=den;logz+=math.log(den)
        logs.append(logz)
    if abs(logs[5]-logs[6])>1e-12:
        raise Refusal('S8E original pinned alias identity unexpectedly violated')
    return logs


def compare_s8e(records,profiles):
    """Scientific comparison, NEVER a decision or source-custody replacement."""
    logs=likelihoods_extended(records,profiles)
    mx=max(logs)
    total=math.fsum(math.exp(q-mx) for q in logs)
    if not total>0:raise Refusal('S8E invalid normalization')
    post=[math.exp(q-mx)/total for q in logs]
    if abs(math.fsum(post)-1)>1e-12:raise Refusal('S8E model posterior failed normalization')
    return {'schema':MEASURE,'status':'E7_S8_E_ALTERNATIVE_NORMALIZED_JOINT_SELECTION_LAW',
            'claim':'SOFT_ONLY','observation_digest':sha(records),
            'profile_digest':sha(profiles),'family_log_evidence':dict(zip(FAMILIES,logs)),
            'family_posterior_conditional_on_model':dict(zip(FAMILIES,post)),
            'physical_field_class_probability_conditional_on_assumed_law':post[1]+post[4],
            'decision':'ABSTAIN_UNQUALIFIED_JOINT_SELECTION_AND_CORRELATION_LAW',
            'never_replaces_s8b_mandatory_missingness_refusal':True,
            'rho_and_selection_propensities_physically_calibrated':False,
            'physical_stimulus_or_source_authenticated':False,
            'missing_vs_unscheduled_distinct':True,
            'no_real_world_detection_or_e3g_qualification':True}
