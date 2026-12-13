#!/usr/bin/env python3
"""Bounded source-separated B020R/independent-E4 tests and 12-slot diagnostics.

Targets/ceilings are declared at module load, before any observed campaign
outcomes. Performance gains are NEVER required or assumed: they are reported.
This is not an independently blinded scientific experiment.
"""
from __future__ import annotations
import argparse,hashlib,json,math,sys,time
from collections import defaultdict
from dataclasses import asdict
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ffbbp.common import BudgetExceeded,NumericInconclusive,Refusal,digest,write_json
from ffbbp.interacting_group import demo_model
from ffbbp.interacting_group_reference import independent_forward
from ffbbp.interacting_group_smc import JointGParticleFilter,ScalableInteractingGroupModel
from ffbbp.interacting_group_rejuvenated import JointGResampleMoveFilter
from ffbbp.multisensor_group import PhysicalEpoch,ObservationOpportunity
from verify_e4_interacting import draw

MAX_TV=.48
MAX_LOG_EVIDENCE_ABS=.60
MAX_TV_MEAN=.26
MAX_LOG_EVIDENCE_MEAN=.22


def tv(a,b):return .5*math.fsum(abs(a.get(s,0)-b.get(s,0)) for s in set(a)|set(b))


def mass(parts):
    out=defaultdict(float)
    for p in parts:out[p.state]+=p.weight
    return dict(out)


def generated_cases(n=12,particles=500,seed=20261013):
    rows=[];excluded=[];event_counts=dict(split=0,merge=0,overlap=0)
    next_seed=seed-(seed%4)  # seek two-epoch exact overlap, not easy one-epoch fixtures
    for j in range(n):
        while next_seed%31==0:
            excluded.append({'seed':next_seed,'reason':'third epoch beyond this fixed two-epoch campaign'})
            next_seed+=4
        case_seed=next_seed;next_seed+=4
        model,epochs,truth=draw(case_seed)
        if model.n>3 or len(epochs)!=2:
            excluded.append({'seed':case_seed,'reason':'exceeds independent reference envelope'})
            continue
        exact=independent_forward(model,epochs,max_terms=600000,max_worlds=800)
        boost=3. if j%2 else 1.5
        normal=JointGParticleFilter(model,particles=particles,seed=case_seed+991,event_boost=boost)
        new=JointGResampleMoveFilter(model,particles=particles,seed=case_seed+991,event_boost=boost,
                                    candidate_pool=3,move_sweeps=2,max_suffix_depth=2)
        b=normal.run(epochs);x=new.run(epochs)
        err=tv(mass(new.particle_state),exact['posterior'])
        olderr=tv(mass(normal.particle_state),exact['posterior'])
        le=abs(x['log_evidence_estimate']-exact['log_evidence'])
        event_counts['split']+=int(any(q['event']=='SPLIT' for q in truth))
        event_counts['merge']+=int(any(q['event']=='MERGE' for q in truth))
        event_counts['overlap']+=int(any(any(k>=0 and all(v>0 for v in model.influence_options[k])
                                      for k in q['influence_indices']) for q in truth))
        rows.append({'seed':case_seed,'epochs':len(epochs),'model_digest':model.model_digest,
                     'observation_digest':digest([asdict(e) for e in epochs]),
                     'oracle_digest_not_input':digest(truth),
                     'reference_log_evidence':exact['log_evidence'],
                     'new_state_tv':err,'baseline_state_tv':olderr,
                     'new_abs_log_evidence_error':le,
                     'baseline_abs_log_evidence_error':abs(b['log_evidence_estimate']-exact['log_evidence']),
                     'candidate_count':particles*3*len(epochs),
                     'unique_early_states':x['joint_history_marginals'][0]['unique_joint_states'],
                     'move_acceptances':sum(t['resample_move_accepted'] for t in x['trace']),
                     'move_attempts':sum(t['resample_move_attempts'] for t in x['trace']),
                     'pass_tolerance':err<=MAX_TV and le<=MAX_LOG_EVIDENCE_ABS})
    allpassed=all(x['pass_tolerance'] for x in rows) and len(rows)>0
    return {'requested':n,'evaluated':len(rows),'unsupported_refusals':excluded,
            'passes':sum(x['pass_tolerance'] for x in rows),'worlds_with_oracle_events':event_counts,
            'maximum_state_tv':max((r['new_state_tv'] for r in rows),default=None),
            'mean_state_tv':math.fsum(x['new_state_tv'] for x in rows)/len(rows),
            'mean_baseline_state_tv':math.fsum(x['baseline_state_tv'] for x in rows)/len(rows),
            'maximum_abs_log_evidence_error':max((r['new_abs_log_evidence_error'] for r in rows),default=None),
            'mean_abs_log_evidence_error':math.fsum(x['new_abs_log_evidence_error'] for x in rows)/len(rows),
            'max_allowed_state_tv':MAX_TV,'max_allowed_log_error':MAX_LOG_EVIDENCE_ABS,
            'mean_allowed_state_tv':MAX_TV_MEAN,'mean_allowed_log_error':MAX_LOG_EVIDENCE_MEAN,
            'within_declared_bounds':allpassed and
                math.fsum(x['new_state_tv'] for x in rows)/len(rows)<=MAX_TV_MEAN and
                math.fsum(x['new_abs_log_evidence_error'] for x in rows)/len(rows)<=MAX_LOG_EVIDENCE_MEAN,
            'records':rows}


def large_diagnostic(particles=180,seed=77):
    root=Path(__file__).resolve().parents[1]
    raw=json.loads((root/'examples/e4_interacting_groups/epochs.json').read_text())
    es=[PhysicalEpoch.from_dict(x) for x in raw]
    ops=[]
    for op in es[-1].opportunities:
        q=asdict(op);q['event_id']=op.source_id+'-epoch-2'
        q['source_sha256']=hashlib.sha256(q['event_id'].encode()).hexdigest();q['marks']=(0,)
        ops.append(ObservationOpportunity(**q))
    es.append(PhysicalEpoch(2,2.,tuple(ops),'physical_epoch:2'))
    mdl=asdict(demo_model());n=12
    mdl.update(entity_ids=tuple('slot%02d'%i for i in range(n)),
        birth_probability=(.55,)*n,survival_probability=(.85,)*n,
        population_coupling=.02,group_motion_coupling=.04,nongroup_motion_coupling=-.03)
    model=ScalableInteractingGroupModel.from_dict(mdl)
    a=JointGParticleFilter(model,particles=particles,seed=seed)
    a.run(es)
    baseline_initial={}
    # Baseline early-path survival is accessible only through ancestor pointers;
    # rebuild genealogical indices back from final weighted cloud.
    # We compare final-state empirical ESS and explicit move acceptance, not
    # falsely claim an exact n>3 reference.
    b=JointGResampleMoveFilter(model,particles=particles,seed=seed,
        candidate_pool=3,move_sweeps=2,max_suffix_depth=3,max_total_draws=1000000)
    x=b.run(es)
    return {'slots':12,'epochs':3,'particles':particles,'seed':seed,
        'baseline_min_importance_ess':min(t['ess'] for t in a.trace),
        'new_min_importance_ess':min(t['importance_ess_before_resampling'] for t in x['trace']),
        'baseline_final_effective_states':1./math.fsum(v*v for v in mass(a.particle_state).values()),
        'new_final_effective_states':1./math.fsum(v*v for v in mass(b.particle_state).values()),
        'new_early_states':x['joint_history_marginals'][0]['unique_joint_states'],
        'new_early_effective_support':x['joint_history_marginals'][0]['state_effective_support'],
        'move_attempts':sum(t['resample_move_attempts'] for t in x['trace']),
        'move_accepted':sum(t['resample_move_accepted'] for t in x['trace']),
        'new_proposal_draws':x['trace'][-1]['proposal_draws_total'],
        'baseline_proposal_draws':a.sampler.draws,
        'sampled_cloud_not_ground_truth':True,
        'exact_n12_reference':False,'scientific_qualification':False}


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--cases',type=int,default=12);p.add_argument('--particles',type=int,default=500)
    p.add_argument('--seed',type=int,default=20261013);p.add_argument('--no-large',action='store_true')
    p.add_argument('--out',required=True)
    args=p.parse_args()
    if not 1<=args.cases<=100 or not 100<=args.particles<=2000:
        raise SystemExit('campaign outside declared bounds')
    start=time.monotonic()
    cases=generated_cases(args.cases,args.particles,args.seed)
    large=None if args.no_large else large_diagnostic()
    out={'schema':'FFBBP_B020R_SOURCE_SEPARATED_CAMPAIGN_V1',
        'version':'2.0.0.post2.dev11','source':'E4 independently enumerated forward law',
        'cases':cases,'large_slot':large,
        'completed_pass':cases['within_declared_bounds'] and (large is None or large['move_attempts']>0),
        'elapsed_seconds':time.monotonic()-start,'claim':'SOFT_ONLY',
        'strictly_better_posterior_accuracy_not_assumed':True,
        'exact_large_cardinality_error_bound':False,'external_validation':False,
        'E3_E4_bridge':False}
    write_json(args.out,out)
    print(json.dumps({k:v for k,v in out.items() if k not in ('cases','large_slot')},indent=2))
    print('cases:',cases['passes'],'/',cases['evaluated'],
          'mean new TV',cases['mean_state_tv'],'mean baseline TV',cases['mean_baseline_state_tv'])
    if large:print('12-slot diagnostic:',large)
    if not out['completed_pass']:raise SystemExit(2)

if __name__=='__main__':main()
