#!/usr/bin/env python3
"""Source-separated 2-entity/2-epoch E3/G quadrature vs production SMC & FFBSi.

Generator uses the earlier independently coded stochastic source simulator,
NOT the new deterministic complete-history enumerator. Truth is kept as a
separate oracle-only diagnostic. Every world is accounted for; nonadmitted
resources/refusals are recorded. Numerical and particle tolerances are research
engineering criteria, not prospective confidence/coverage certificates.
"""
from __future__ import annotations
import argparse, json, math, random, sys
from dataclasses import replace
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ffbbp.common import BudgetExceeded, Refusal, digest, write_json
from ffbbp.finite_extent_reference import FiniteExtentModel
from ffbbp.gaussian_group_bridge import demo_model
from ffbbp.gaussian_group_bridge_smc import GaussianGroupBridgeSMC
from ffbbp.gaussian_group_bridge_history_smoothing import GaussianGroupBridgeHistorySmoother
from ffbbp.gaussian_group_bridge_two_entity_temporal_reference import two_entity_two_epoch_reference
from scripts.verify_e3_g_bridge import world_step, gen_epoch

# Frozen *before* campaign execution; thresholds reflect sampling variability.
LIMITS={
 'log_evidence':.40,'cardinality_epoch1_max':.22,'field_epoch1_max':.20,
 'cogroup_epoch1_joint':.14,'cogroup_epoch1_conditional':.25,
 'smoothed_field_epoch0_max':.28,'smoothed_cardinality_epoch0_max':.30,
 'smoothed_cogroup_epoch0_joint':.24,
}


def model_for_case(case, seed):
    m=demo_model(max_live=2,max_ever_born=2)
    d=m.observation.to_dict()
    d['extent_covariances']=d['extent_covariances'][:1]
    d['birth_intensity']=[0.,0.];d['survival']=[.8,.8]
    d['transition']=[[1.,0.],[0.,1.]]
    for c in d['sensors'].values():
        c['return_rates']=[[.32*row[0]] for row in c['return_rates']]
        c['mark_offsets']=[[row[0]] for row in c['mark_offsets']]
    observation=FiniteExtentModel(d)
    b=m.group.base
    b=replace(b,birth_rate=(1.0,1.5,2.2)[case%3],
        group_event_weights=(.2,.35,.45),
        population_coupling=(.25,.55,.85)[case%3],
        group_motion_coupling=.75,
        nongroup_motion_coupling=-.2,
        field_motion_gain=(.15,.3)[case%2],
        model_id=f'JOINT_TEMPORAL_B016_{seed}_{case}')
    g=replace(m.group,base=b,persistence=(2.5+case%3,3.5+case%2),
              model_id=f'JOINT_TEMPORAL_B017_{seed}_{case}')
    return replace(m,group=g,observation=observation,
        extent_initial_by_site=((1.,),(1.,)),
        extent_transition_by_site=(((1.,),),((1.,),)),
        field_return_gain=(.0,.2,.45)[case%3],
        model_id=f'JOINT_TEMPORAL_E3_G_{seed}_{case}')


def run(*,cases=24,particles=2200,smoothing_cases=6,smoothing_particles=850,
         paths=110,seed=20261013,out=None):
    if any(type(x) is not int for x in (cases,particles,smoothing_cases,smoothing_particles,paths,seed)):
        raise Refusal('integer campaign arguments required')
    if not 1<=cases<=80 or not 1<=smoothing_cases<=cases or not 100<=particles<=8000:
        raise Refusal('predeclared campaign resource bounds')
    if not 100<=smoothing_particles<=2500 or not 10<=paths<=350:
        raise Refusal('smoothing campaign resource bounds')
    rows=[];fails=[];refusals=[];events={'SPLIT':0,'MERGE':0,'STAY':0};multi=0;overlap=0
    for index in range(cases):
        m=model_for_case(index,seed);rng=random.Random(seed+index*13931+44)
        old=None;epochs=[];truth=[]
        for t in (0,1):
            old,event=world_step(m,old,rng)
            truth.append({'event':event,'n_living':len(old[0][2]),
                          'overlap':any(w[0]>.5 and w[1]>.5 for _,_,w in old[0][2])})
            epochs.append(gen_epoch(m,old,rng,index,t,availability='RANDOM'))
            events[event]+=1
        multi+=int(any(len(op.marks)>1 for ep in epochs for op in ep.opportunities))
        overlap+=int(any(t['overlap'] for t in truth))
        row={'case':index,'oracle_truth_sealed':True,'model_digest':m.model_digest,
             'observation_digest':digest([e.to_dict() for e in epochs]),
             'simulated_events':[x['event'] for x in truth],
             'marks':sum(len(op.marks) for ep in epochs for op in ep.opportunities)}
        try:
            ref=two_entity_two_epoch_reference(m,epochs,order=2,max_terms=2500000)
            actual=GaussianGroupBridgeSMC(m,particles=particles,seed=seed+index*401,
                       max_total_draws=500000,max_epochs=2).run(epochs)
            pair=next((p for p in actual['group_pairs'] if p['birth_ordinals']==[0,1]),None)
            errors={
              'log_evidence':abs(ref['log_evidence']-actual['log_evidence_estimate']),
              'cardinality_epoch1_max':max(abs(actual['cardinality_posterior'][str(k)]-v)
                         for k,v in ref['cardinality_epoch1'].items()),
              'field_epoch1_max':max(abs(actual['field_posterior'][str(k)]-v)
                         for k,v in ref['field_epoch1'].items()),
              'cogroup_epoch1_joint':abs((pair['p_both_exist_and_cogroup'] if pair else 0.)-ref['p_cogroup_epoch1']),
              'cogroup_epoch1_conditional':abs((pair['p_cogroup_given_both'] if pair else 0.)-
                      ref['p_cogroup_epoch1_given_both']) if pair and ref['p_cogroup_epoch1_given_both'] is not None else None,
            }
            if index<smoothing_cases:
                sm=GaussianGroupBridgeHistorySmoother(m,particles=smoothing_particles,
                       seed=seed+index*877,max_epochs=2,max_total_draws=500000)
                sm.run(epochs)
                s=sm.smooth(paths=paths,max_backward_terms=smoothing_particles*paths+1)
                t0=s['smoothed_epochs'][0]
                errors.update({
                   'smoothed_field_epoch0_max':max(abs(t0['field_posterior'][str(k)]-v)
                                            for k,v in ref['field_epoch0'].items()),
                   'smoothed_cardinality_epoch0_max':max(abs(t0['cardinality_posterior'][str(k)]-v)
                                            for k,v in ref['cardinality_epoch0'].items()),
                   'smoothed_cogroup_epoch0_joint':abs(t0['p_both_present_and_cogroup']-ref['p_cogroup_epoch0']),
                })
                row['smoothing_diagnostics']=s['diagnostics']
            row['reference_terms']=ref['evaluated_complete_histories'];row['errors']=errors
            row['filter_ess']=[x['ess'] for x in actual['trace']]
            row['status']='PASS' if all(v is None or v<=LIMITS[k] for k,v in errors.items()) else 'FAIL'
            if row['status']=='FAIL':fails.append(index)
        except (BudgetExceeded,Refusal) as exc:
            row['status']='BUDGET_OR_SCOPE_REFUSAL';row['refusal']=str(exc);refusals.append(index)
        rows.append(row)
    ok=len(fails)==0 and len(refusals)==0
    report={'schema':'FFBBP_E3_G_TWO_ENTITY_TWO_EPOCH_JOINT_RESEARCH_CAMPAIGN_V1',
      'claim':'SOFT_ONLY','two_entity_oracle':'independently reconstructed capped population/group/field/Beta/Gibbs/Poisson Gaussian full history',
      'quadrature_order':2,'numeric_interval_certified':False,
      'worlds':cases,'smoothing_worlds':smoothing_cases,'particles':particles,
      'smoothing_particles':smoothing_particles,'backward_paths':paths,'seed':seed,
      'thresholds':LIMITS,'pass_count':cases-len(fails)-len(refusals),
      'fail_count':len(fails),'budget_refusal_count':len(refusals),
      'failed_worlds':fails,'refused_worlds':refusals,'overall_pass':ok,
      'generated_events':events,'multi_return_worlds':multi,'overlap_worlds':overlap,
      'max_errors':{key:max((r['errors'][key] for r in rows if 'errors' in r and r['errors'].get(key) is not None),default=None)
                    for key in LIMITS},'cases':rows,
      'nonclaims':['2 entities and 2 epochs only; numeric quadrature not interval certified',
        'particle smoothing not a posterior error certificate',
        'generator uses existing stochastic model kernel but new reference does not',
        'no external independent domain qualification or operational authority']}
    if out:write_json(out,report)
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--cases',type=int,default=24);p.add_argument('--particles',type=int,default=2200)
    p.add_argument('--smoothing-cases',type=int,default=6)
    p.add_argument('--smoothing-particles',type=int,default=850)
    p.add_argument('--paths',type=int,default=110);p.add_argument('--seed',type=int,default=20261013)
    p.add_argument('--out',required=True)
    a=p.parse_args()
    r=run(**vars(a));print(json.dumps({k:v for k,v in r.items() if k not in ('cases',)},indent=2))
    raise SystemExit(0 if r['overall_pass'] else 1)
