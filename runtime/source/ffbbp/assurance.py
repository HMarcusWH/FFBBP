"""Question-specific Xi diagnostics, vetoes, and fidelity policy.

This module has no actuator/identity interface. Diagnostics cannot certify their
own scientific premises. A declared domain qualification is external evidence.
"""
from dataclasses import dataclass,asdict
import math
from .common import Refusal,digest

@dataclass(frozen=True)
class GatePolicy:
    max_local_hypothesis_discard:float=.01
    min_ess_fraction:float=.1
    min_bank_probability:float=.95
    max_clock_uncertainty:float=.1
    field_model_id:str='shared_field'
    def __post_init__(self):
        if not 0<=self.max_local_hypothesis_discard<1 or not 0<self.min_ess_fraction<=1 or not .5<=self.min_bank_probability<=1 or not math.isfinite(self.max_clock_uncertainty) or self.max_clock_uncertainty<0:raise Refusal('gate policy')


def admit(result,scans,comparison=None,policy=GatePolicy(),trusted_sources=False,privacy_verified=False):
    blockers=[];trace=result['trace'];ass=result['assurance'];mode=result['inference_config']['engine']
    if not trusted_sources:blockers.append('SOURCE_AUTHENTICITY_NOT_ESTABLISHED')
    if not privacy_verified:blockers.append('PRIVACY_DEPLOYMENT_NOT_QUALIFIED')
    if any(s.clock_uncertainty>policy.max_clock_uncertainty for s in scans):blockers.append('CLOCK_UNCERTAINTY')
    if ass['max_local_discarded_mass']>policy.max_local_hypothesis_discard:blockers.append('HYPOTHESIS_MASS_TRUNCATION')
    if mode=='rbpf' and any(t['ess_before_resampling']/result['inference_config']['particles']<policy.min_ess_fraction for t in trace):blockers.append('FIELD_PARTICLE_DEGENERACY')
    if comparison is None:blockers.append('ALTERNATIVES_NOT_EVALUATED')
    else:
        if comparison['input_digest']!=result['input_digest']:raise Refusal('comparison input identity mismatch')
        winner=comparison['ranking'][0]
        if winner['posterior_bank_probability']<policy.min_bank_probability:blockers.append('MODEL_BANK_UNRESOLVED')
        if comparison['equivalent_parameter_groups']:blockers.append('OBSERVATIONAL_EQUIVALENCE_PRESENT')
    blockers.extend(['NO_EXTERNAL_PROSPECTIVE_VALIDATION','NO_GLOBAL_POSTERIOR_ERROR_CERTIFICATE','NO_CAUSAL_IDENTIFICATION'])
    return {'schema':'xi-decision-v1','policy_digest':digest(asdict(policy)),'model_digest':result['model_digest'],'input_digest':result['input_digest'],
      'status':'SOFT_ONLY','allowed_claim':'Posterior/model comparison under the stated research model; diagnostic use only.',
      'hard_identity_authorized':False,'irreversible_action_authorized':False,'blockers':blockers,
      'telemetry':{'max_local_discard':ass['max_local_discarded_mass'],'epochs':len(trace),'posterior_expected_live_count':result['tracking']['expected_live_count']},
      'certificate_state_is_not_transition_sufficient':True}

@dataclass
class FidelityController:
    high_discard:float=.02
    low_discard:float=.005
    hold_steps:int=3
    mode:str='FAST'
    safe_streak:int=0
    def observe(self,discard,ess_fraction):
        if self.mode=='FAST' and (discard>self.high_discard or ess_fraction<.2):self.mode='REFERENCE';self.safe_streak=0
        elif self.mode=='REFERENCE':
            self.safe_streak=self.safe_streak+1 if discard<self.low_discard and ess_fraction>.6 else 0
            if self.safe_streak>=self.hold_steps:self.mode='FAST';self.safe_streak=0
        return self.mode
