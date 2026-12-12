#!/usr/bin/env python3
"""Fresh, source-separated E3/G 3-ordinal multi-site/extent/field study.

Observations are independently simulated using the frozen source model (not the
new reference's enumerator) and oracle truth is never consumed by the filter.
Every refusal/failure is counted. Numerical quadrature reference is not an
interval theorem; reference model and simulation are still in-model.
"""
from __future__ import annotations
import argparse,json,math,random,sys
from dataclasses import replace
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ffbbp.common import Refusal,BudgetExceeded,NumericInconclusive,digest,write_json
from ffbbp.finite_extent_reference import FiniteExtentModel
from ffbbp.gaussian_group_bridge import demo_model
from ffbbp.gaussian_group_bridge_three_entity_multiaxis_reference import three_entity_multiaxis_two_epoch_reference
from ffbbp.gaussian_group_bridge_smc import GaussianGroupBridgeSMC
from ffbbp.gaussian_group_bridge_history_smoothing import GaussianGroupBridgeHistorySmoother
from scripts.verify_e3_g_bridge import world_step,gen_epoch

# Frozen before the first full campaign: broad *engineering* gates, not
# statistical or general posterior TV guarantees.
LIMITS={
    'log_evidence':.35,'cardinality_epoch1_max':.16,
    'field_epoch1_max':.16,'cogroup_0_1_epoch1':.16,
    'same_site_two_epoch1':.17,'ordinal0_extent_epoch1_max':.18,
    'ordinal0_site_epoch1_max':.18,'ordinal0_W_epoch1_max':.18,
    'smoothed_cardinality_epoch0_max':.38,
    'smoothed_cogroup_0_1_epoch0':.25,
}


def model_for_case(i,seed):
    m=demo_model(max_live=3,max_ever_born=3)
    b=m.group.base
    move=(.28+.06*(i%4),.72-.06*(i%4))
    b=replace(b,max_births_per_epoch=2,
              birth_site=(1.,0.),
              motion_transition=(move,(.42+.06*(i%3),.58-.06*(i%3))),
              birth_rate=(.8,1.15,1.5)[i%3],
              survival_by_site=(.73+.04*(i%4),.82+.03*(i%3)),
              field_initial=(.65,.35),field_transition=((.28,.72),(.68,.32)),
              field_motion_gain=(.2,.55,.8)[i%3],
              population_coupling=(.12,.4,.7)[i%3],
              group_motion_coupling=(.5,.9,1.2)[i%3],
              nongroup_motion_coupling=(-.1,-.35,-.6)[i%3],
              group_event_weights=(.09,.46,.45),
              model_id=f'E3G18_POP_{seed}_{i}')
    g=replace(m.group,base=b,persistence=(1.6+(i%3),2.1+(i%2)),
              model_id=f'E3G18_W_{seed}_{i}')
    d=m.observation.to_dict()
    for sensor in d['sensors'].values():
        sensor['return_rates']=[[.30*v for v in row] for row in sensor['return_rates']]
        sensor['clutter_rate']=.025
    return replace(m,group=g,observation=FiniteExtentModel(d),
                   extent_initial_by_site=((1.,0.),(1.,0.)),
                   extent_transition_by_site=(
                     ((.73,.27),(.32,.68)),((.38,.62),(.59,.41))),
                   field_return_gain=(.07,.22,.4)[i%3],
                   model_id=f'E3G18_MULTIAXIS_{seed}_{i}')


def _pair(recs,i,j):
    return next((rec['p_both_exist_and_cogroup'] for rec in recs
                 if rec['birth_ordinals']==[i,j]),0.)


def run(*,cases=24,particles=2400,smooth_cases=4,smooth_particles=240,
        paths=70,seed=20261013,max_terms=1500000,out=None):
    if not(1<=cases<=96 and 300<=particles<=9000 and 0<=smooth_cases<=cases
           and 80<=smooth_particles<=1000 and 10<=paths<=250 and
           1000<=max_terms<=5_000_000):
        raise Refusal('declared source-separated campaign work envelope')
    rows=[];event_counts={'STAY':0,'SPLIT':0,'MERGE':0}
    turns=0;multi=0;extent_switch=0;site_switch=0;field_switch=0;overlap=0
    for k in range(cases):
        model=model_for_case(k,seed);rng=random.Random(seed+839*k+712)
        state=None;prior=None;eps=[];truth=[]
        for t in range(2):
            state,event=world_step(model,state,rng)
            event_counts[event]+=1
            if prior is not None:
                field_switch+=int(prior[0][0]!=state[0][0])
                previous={i:(s,dict(prior[1]).get(i)) for i,s,w in prior[0][2]}
                site_switch+=int(any(i in previous and s!=previous[i][0] for i,s,w in state[0][2]))
                extent_switch+=int(any(i in previous and dict(state[1])[i]!=previous[i][1] for i,s,w in state[0][2]))
            overlap+=int(any(w[0]>.5 and w[1]>.5 for _,_,w in state[0][2]))
            truth.append({'epoch':t,'event':event,'live':len(state[0][2])})
            eps.append(gen_epoch(model,state,rng,k,t))
            prior=state
        turns+=int(max(x['live'] for x in truth)==3)
        multi+=int(any(len(op.marks)>1 for ep in eps for op in ep.opportunities))
        case={'index':k,'model_digest':model.model_digest,
              'source_digest':digest([e.to_dict() for e in eps]),
              'events_oracle_only':[x['event'] for x in truth],
              'truth_not_exposed_to_estimator':True,
              'mark_counts':[[len(op.marks) for op in ep.opportunities] for ep in eps]}
        try:
            ref=three_entity_multiaxis_two_epoch_reference(model,eps,order=1,max_terms=max_terms)
            solver=GaussianGroupBridgeSMC(model,particles=particles,seed=seed+19*k+12,
                max_epochs=2,max_total_draws=900000)
            actual=solver.run(eps)
            # Derive spatial marginals from the actual retained cloud; these are
            # not exposed by the old public summary and must not be imputed.
            same_site=math.fsum(p.weight for p in solver.particles if len(p.state[0][2])>=2
                          and p.state[0][2][0][1]==p.state[0][2][1][1])
            ordinal0_present=math.fsum(p.weight for p in solver.particles
                                     if any(i==0 for i,s,w in p.state[0][2]))
            site0={str(j):(math.fsum(p.weight for p in solver.particles
                    if any(i==0 and s==j for i,s,w in p.state[0][2]))/ordinal0_present
                    if ordinal0_present else None) for j in range(model.group.base.site_count)}
            w=actual['continuous_influence_posteriors'].get('0')
            ee=actual['extent_posteriors'].get('0')
            r_ext=ref['ordinal_extent_given_present'][1]['0']
            r_site=ref['ordinal_site_given_present'][1]['0']
            # A local one-ordinal site marginal is estimated directly through a
            # second SMC run only if needed; existing SMC output does not report
            # site probabilities. Keep this diagnostic absent, not fabricated.
            errors={
              'log_evidence':abs(ref['log_evidence']-actual['log_evidence_estimate']),
              'cardinality_epoch1_max':max(abs(float(actual['cardinality_posterior'][j])-v)
                                           for j,v in ref['cardinality_epoch1'].items()),
              'field_epoch1_max':max(abs(float(actual['field_posterior'][j])-v)
                                    for j,v in ref['field_epoch1'].items()),
              'cogroup_0_1_epoch1':abs(_pair(actual['group_pairs'],0,1)-ref['p_cogroup_0_1_epoch1']),
              'same_site_two_epoch1':abs(same_site-ref['p_same_site_of_first_two_live_epoch1']),
              'ordinal0_site_epoch1_max':max(abs(site0[j]-u) for j,u in r_site.items())
                                         if ordinal0_present else None,
              'ordinal0_extent_epoch1_max':max(abs(ee['extent_mode_given_present'][j]-v)
                            for j,v in r_ext.items()) if ee is not None and r_ext is not None else None,
              'ordinal0_W_epoch1_max':max(abs(v-u) for v,u in zip(w['mean_given_present'],ref['ordinal_W_mean_given_present'][1]['0']))
                            if w is not None and ref['ordinal_W_mean_given_present'][1]['0'] is not None else None,
            }
            if k<smooth_cases:
                sm=GaussianGroupBridgeHistorySmoother(model,particles=smooth_particles,
                     seed=seed+391*k+12,max_epochs=2,max_total_draws=900000)
                sm.run(eps)
                z=sm.smooth(paths=paths,max_backward_terms=smooth_particles*paths+1)
                first=z['smoothed_epochs'][0]
                errors.update({
                   'smoothed_cardinality_epoch0_max':max(abs(first['cardinality_posterior'][j]-v)
                                        for j,v in ref['cardinality_epoch0'].items()),
                   'smoothed_cogroup_0_1_epoch0':abs(_pair(first['ordinal_pair_posteriors'],0,1)-ref['p_cogroup_0_1_epoch0'])})
                case['smoothing_diagnostics']=z['diagnostics']
            case['quadrature_order']=1
            case['reference_complete_history_terms']=ref['evaluated_complete_histories']
            case['reference_first_states']=ref['first_epoch_states']
            case['errors']=errors
            case['status']='PASS' if all(v is None or v<=LIMITS[key] for key,v in errors.items()) else 'FAIL'
        except (Refusal,BudgetExceeded,NumericInconclusive) as exc:
            case['status']='REFUSED';case['reason']=str(exc)
        rows.append(case)
    output={
        'schema':'FFBBP_E3G_THREE_ENTITY_MULTIAXIS_TEMPORAL_NUMERICAL_CAMPAIGN_V1',
        'claim':'SOFT_ONLY','cases':rows,'seed':seed,'particles':particles,
        'smoothing_particles':smooth_particles,'smoothing_paths':paths,
        'smoothing_cases':smooth_cases,'thresholds_frozen':LIMITS,
        'passed':sum(r['status']=='PASS' for r in rows),
        'failed':sum(r['status']=='FAIL' for r in rows),
        'refused':sum(r['status']=='REFUSED' for r in rows),
        'event_counts':event_counts,'multi_return_worlds':multi,
        'ever_three_live_worlds':turns,'field_switches':field_switch,
        'site_switches':site_switch,'extent_switches':extent_switch,
        'overlapping_influence_epochs':overlap,
        'max_errors':{key:max((r['errors'][key] for r in rows if r.get('errors',{}).get(key) is not None),default=None)
                      for key in LIMITS},
        'overall_pass':all(r['status']=='PASS' for r in rows),
        'limits':['Independent rebuilt 3-ordinal two-epoch 2-site 2-extent 2-field reference',
            'Order-1 Gauss-Jacobi is a finite quadrature approximation, NOT a certified interval',
            'Even passing engineering gate is not a population TV or coverage guarantee',
            'Only declared and tested 1D Gaussian sources; no unknown population cardinality',
            'Synthetic oracle truth does not enter inference and provides no real-field causal validation',
            'Spatial diagnostics are calculated from the forward particle cloud, not the old public summary']}
    if out:write_json(out,output)
    return output

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--cases',type=int,default=24);p.add_argument('--particles',type=int,default=2400)
    p.add_argument('--smoothing-cases',type=int,default=4)
    p.add_argument('--smoothing-particles',type=int,default=240)
    p.add_argument('--paths',type=int,default=70)
    p.add_argument('--seed',type=int,default=20261013)
    p.add_argument('--max-terms',type=int,default=1500000)
    p.add_argument('--out',required=True)
    a=p.parse_args();x=run(cases=a.cases,particles=a.particles,smooth_cases=a.smoothing_cases,
            smooth_particles=a.smoothing_particles,paths=a.paths,seed=a.seed,max_terms=a.max_terms,out=a.out)
    print(json.dumps({k:v for k,v in x.items() if k!='cases'},indent=2))
    raise SystemExit(0 if x['overall_pass'] else 1)
