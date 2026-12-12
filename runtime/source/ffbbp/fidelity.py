"""Executed multi-fidelity replay, not a truth-level label or a model change.

Each attempt keeps the input, probability law, priors, data partitions and retained
trajectory window fixed. It spends more particles/global hypotheses when diagnosed
local mass loss or particle degeneracy exceeds a frozen computational policy.
No sequence of local scores is promoted to a global posterior certificate.
"""
from dataclasses import dataclass,asdict,replace
import time
from .common import BudgetExceeded,NumericInconclusive,Refusal,digest

@dataclass(frozen=True)
class FidelityPlan:
    max_attempts:int=3
    particle_multiplier:int=2
    hypothesis_multiplier:int=4
    particle_cap:int=512
    hypothesis_cap:int=512
    local_mass_tolerance:float=.01
    ess_fraction_floor:float=.1
    def __post_init__(self):
        for n in ('max_attempts','particle_multiplier','hypothesis_multiplier','particle_cap','hypothesis_cap'):
            if type(getattr(self,n)) is not int or getattr(self,n)<1:raise Refusal('invalid fidelity policy '+n)
        if not 0<=self.local_mass_tolerance<1 or not 0<self.ess_fraction_floor<=1:raise Refusal('invalid fidelity thresholds')


def adaptive_analyze(model,scans,config,budget,compare=False,workers=1,plan=FidelityPlan()):
    from .runtime import analyze
    attempts=[];completed=None;cfg=config;b=budget;start=time.monotonic()
    frozen=(model.digest,digest([s.to_dict() for s in scans]));policy=digest(asdict(plan))
    for i in range(plan.max_attempts):
        try:run=analyze(model,scans,cfg,b,compare,workers,adaptive=False)
        except (BudgetExceeded,NumericInconclusive) as e:
            attempts.append({'attempt':i,'status':'INCONCLUSIVE','reason':str(e),'inference_config':asdict(cfg),'budget':asdict(b)})
            if completed is None:raise
            break
        results=run['comparison']['results'] if compare else [run['result']]
        loss=max(r['assurance']['max_local_discarded_mass'] for r in results)
        ess=min((t['ess_before_resampling']/r['inference_config']['particles'] for r in results if r['inference_config']['engine']=='rbpf' for t in r['trace']),default=1.)
        satisfied=loss<=plan.local_mass_tolerance and ess>=plan.ess_fraction_floor
        attempts.append({'attempt':i,'status':'COMPLETED','local_criteria_met':satisfied,'max_local_discarded_mass':loss,'min_ess_fraction':ess,
            'inference_config':asdict(cfg),'budget':asdict(b),'run_identity':run['run_identity'],'log_evidence':run['result']['log_evidence']})
        completed=run
        if frozen!=(model.digest,digest([s.to_dict() for s in scans])):raise Refusal('fidelity replay changed the model or input')
        if satisfied:break
        n=min(plan.particle_cap,cfg.particles*plan.particle_multiplier) if cfg.engine=='rbpf' else cfg.particles
        h=None if b.max_hypotheses is None else min(plan.hypothesis_cap,b.max_hypotheses*plan.hypothesis_multiplier)
        if n==cfg.particles and h==b.max_hypotheses:break
        cfg=replace(cfg,particles=n);b=replace(b,max_hypotheses=h)
    if completed is None:raise NumericInconclusive('no fidelity attempt completed')
    met=bool(attempts[-1].get('local_criteria_met',False));completed['fidelity']={'policy':asdict(plan),'policy_digest':policy,'attempts':attempts,
      'status':'LOCAL_COMPUTE_CRITERIA_MET' if met else 'UNRESOLVED_COMPUTE_DIAGNOSTIC','global_error_certificate':False,'model_changed':False}
    completed['run_identity']=digest({'base':completed['run_identity'],'fidelity_policy':policy,'attempts':attempts})
    completed['elapsed_seconds']=time.monotonic()-start
    if not met:completed['decision']['blockers'].append('FIDELITY_REPLAY_INCONCLUSIVE')
    # Authorization and empirical assumptions stay unchanged after escalation.
    if completed['decision']['status']!='SOFT_ONLY':raise Refusal('fidelity may not promote action authority')
    return completed
