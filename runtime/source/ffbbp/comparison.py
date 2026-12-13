"""Normalized alternative mechanisms, model-bank evidence and held-out scoring.

Model probabilities are conditional on the explicit finite bank and model priors.
They are not causal identification or population false-alarm guarantees.
"""
from __future__ import annotations
from dataclasses import asdict,replace
import copy,math
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy.special import logsumexp
from .model import Model
from .field import JointFilter,InferenceConfig
from .common import Budget,Refusal,check_rows,digest
from .observations import validate_sequence


def model_bank(base:Model):
    if getattr(base,'object_space','finite')=='continuous_gaussian':
        from .gaussian_model import gaussian_bank
        return gaussian_bank(base)
    original=base.to_dict();out=[base];D,M,K=base.D,base.M,base.K
    def no_dynamic(s):
        for n in ('birth_response','survival_response','detection_response','motion_response'):
            s[n]=np.zeros_like(np.asarray(s[n])).tolist()
    s=copy.deepcopy(original);s['id']='independent_agents';no_dynamic(s);s['field_response']=np.zeros((D,M,K)).tolist();out.append(Model(s))
    s=copy.deepcopy(original);s['id']='common_nuisance_shock';no_dynamic(s);out.append(Model(s))
    s=copy.deepcopy(original);s['id']='sensor_drift';no_dynamic(s)
    s['field_prior']={'kind':'gaussian_ar','mean':[0.]*K,'covariance':np.eye(K).tolist(),'transition':(np.eye(K)*.97).tolist(),'drift':[0.]*K,'process_covariance':(np.eye(K)*.04).tolist()};out.append(Model(s))
    s=copy.deepcopy(original);s['id']='structured_clutter';no_dynamic(s);s['field_response']=np.zeros((D,M,K)).tolist()
    s['clutter_rate']=max(.01,original['clutter_rate']*2);s['clutter_weights']=[.5,.5];s['clutter_means']=[base.means[0].tolist(),base.means[-1].tolist()];s['clutter_covariances']=[(np.eye(M)*.3).tolist(),(np.eye(M)*2).tolist()];out.append(Model(s))
    s=copy.deepcopy(original);s['id']='switching_response';s['field_prior']={'kind':'finite_markov','values':[[-1.]*K,[0.]*K,[1.]*K],'initial':[.25,.5,.25],'transition':[[.8,.15,.05],[.1,.8,.1],[.05,.15,.8]]};out.append(Model(s))
    s=copy.deepcopy(original);s['id']='contaminated_background';s['clutter_rate']=max(.02,original['clutter_rate']*2)
    s['clutter_weights']=[.8,.2];s['clutter_means']=[[0.]*M,[0.]*M];s['clutter_covariances']=[(np.eye(M)*4).tolist(),(np.eye(M)*40).tolist()];out.append(Model(s))
    if len({m.id for m in out})!=len(out):raise Refusal('model bank id collision')
    return out


def observational_parameter_signature(model):
    """Sufficient, NOT necessary, equality check of implemented generative laws."""
    s=model.to_dict();s.pop('id');s.pop('version')
    irrelevant=getattr(model,'object_space','finite')!='continuous_gaussian' and all(not np.any(getattr(model,n)) for n in ('field_response','birth_response','survival_response','detection_response','motion_response'))
    if irrelevant:s['field_prior']={'integrates_to_one_and_unused':True}
    return digest(s)


def compare_models(models,scans,priors,config=InferenceConfig(),budget=Budget(),workers=1):
    ids=[m.id for m in models]
    if len(set(ids))!=len(ids) or set(ids)!=set(priors):raise Refusal('model prior bank mismatch')
    ps=np.asarray([priors[k] for k in ids],float);check_rows(ps,'model priors')
    if np.any(ps<=0):raise Refusal('all compared models need positive declared prior')
    input_id=digest([s.to_dict() for s in scans]);bank_id=digest({'models':[m.digest for m in models],'priors':priors,'config':asdict(config),'budget':asdict(budget)})
    def run(m):
        cfg=config
        if cfg.engine=='finite' and m.field_prior['kind']!='finite_markov':raise Refusal('finite engine cannot silently approximate a Gaussian bank member')
        seed=int(digest({'base_seed':cfg.seed,'model_id':m.id})[:15],16)
        return JointFilter(m,replace(cfg,seed=seed),budget).run(scans)
    if workers<1 or workers>32:raise Refusal('worker bound')
    with ThreadPoolExecutor(max_workers=workers) as pool:results=list(pool.map(run,models))
    # A failed model aborts the entire comparison; no winner from an incomplete bank.
    logjoint=np.array([r['log_evidence'] for r in results])+np.log(ps);normalizer=float(logsumexp(logjoint));posterior=np.exp(logjoint-normalizer)
    same={}
    for m in models:same.setdefault(observational_parameter_signature(m),[]).append(m.id)
    equivalent=[v for v in same.values() if len(v)>1]
    ranking=sorted([{'model_id':m.id,'model_digest':m.digest,'log_evidence':r['log_evidence'],'prior':float(p),'posterior_bank_probability':float(q),'status':r['status']} for m,r,p,q in zip(models,results,ps,posterior)],key=lambda x:-x['posterior_bank_probability'])
    return {'schema_version':'2.0-runtime.1','bank_digest':bank_id,'input_digest':input_id,'ranking':ranking,'results':results,
      'equivalent_parameter_groups':equivalent,'status':'MODEL_BANK_DIAGNOSTIC','causal_identification':False,'complete_alternative_universe':False,
      'log_bank_evidence':normalizer,'warning':'Monte Carlo/numerical uncertainty is not enclosed; ranking is not a statistical guarantee.'}


def heldout_predictive(model,train_prefix,confirm,config=InferenceConfig(),budget=Budget()):
    if any(s.partition not in ('TRAIN','SELECT') for s in train_prefix) or any(s.partition!='CONFIRM' for s in confirm):raise Refusal('frozen predictive partitions')
    allscans=train_prefix+confirm;validate_sequence(allscans,model)
    frozen=model.digest;j=JointFilter(model,config,budget)
    for s in train_prefix:j.update(s)
    scores=[j.update(s) for s in confirm]
    if model.digest!=frozen:raise Refusal('model changed during CONFIRM')
    return {'frozen_model_digest':frozen,'confirm_log_predictive_scores':scores,'total_confirm_log_score':float(sum(scores)),
      'confirm_input_digest':digest([s.to_dict() for s in confirm]),'online_conditioning_on_past_confirm':'allowed; no parameter refit','result':j.result()}


def ablate_marks(scans,remove_epochs):
    """Remove an opportunity, NOT falsify it as observed empty: sensor ablation."""
    from dataclasses import replace
    return [replace(s,active=False,marks=()) if s.epoch in set(remove_epochs) else s for s in scans]
