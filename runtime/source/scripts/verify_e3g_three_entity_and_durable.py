#!/usr/bin/env python3
"""B017/E3/G three-entity temporal numerical checks and durable FFBSi replay.

Generator truth is sealed from the tested filter and numerical reference. The
source generator samples the specified *population kernel* but not the
reference's independent transition and origin decomposition. The three-agent
reference itself reconstructs its law independently and integrates continuous
weights numerically. All runs and resource refusals stay in the receipts.
"""
from __future__ import annotations
import argparse,json,math,random,sys,tempfile
from dataclasses import replace,asdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ffbbp.common import Refusal,BudgetExceeded,NumericInconclusive,digest,write_json
from ffbbp.gaussian_group_bridge import demo_model
from ffbbp.finite_extent_reference import FiniteExtentModel
from ffbbp.gaussian_group_bridge_smc import GaussianGroupBridgeSMC
from ffbbp.gaussian_group_bridge_history_smoothing import GaussianGroupBridgeHistorySmoother
from ffbbp.gaussian_group_bridge_three_entity_temporal_reference import three_entity_two_epoch_reference
from ffbbp.gaussian_group_bridge_durable_smoothing import DurableGaussianGroupSmoothedSession
from ffbbp.gaussian_multisensor_reference import GaussianSensorOpportunity
from scripts.verify_e3_g_bridge import world_step,gen_epoch

LIMITS={'log_evidence':.30,'cardinality_t1_max':.18,
        'co01_t1_joint':.15,'co12_t1_joint':.16,
        'group_merge_t1':.20,'weight0_mean_max':.15,
        'smoothing_cardinality_t0_max':.34,'smoothing_co01_t0_joint':.24}


def model_for_case(i,seed):
    m=demo_model(max_live=3,max_ever_born=3)
    b=m.group.base
    a,beta=b.field_values[0]
    sensors=tuple(replace(s,detection_by_state=s.detection_by_state[:1],
                    mark_one_by_state=s.mark_one_by_state[:1]) for s in b.sensors)
    b=replace(b,max_births_per_epoch=2,site_count=1,sensors=sensors,
       survival_by_site=(.83+.025*(i%4),),
       birth_rate=1.25+.12*(i%5),birth_site=(1.,),motion_transition=((1.,),),
       field_values=((a,beta),),field_initial=(1.,),field_transition=((1.,),),
       population_coupling=(.15,.45,.8)[i%3],
       group_event_weights=(.12,.43,.45),
       model_id=f'E3G_THREE_STRUCT_{seed}_{i}')
    g=replace(m.group,base=b,
       persistence=(2.+(i%3),3.+(i%2)),
       model_id=f'E3G_THREE_BETA_{seed}_{i}')
    d=m.observation.to_dict()
    d['site_centers']=d['site_centers'][:1]
    d['extent_covariances']=d['extent_covariances'][:1]
    d['birth_intensity']=[0.];d['survival']=[.8];d['transition']=[[1.]]
    for key,s in d['sensors'].items():
        s['return_rates']=[[.34 if key=='A' else .27]]
        s['mark_offsets']=[[[0.]]]
        s['clutter_rate']=.05
    return replace(m,group=g,observation=FiniteExtentModel(d),
           extent_initial_by_site=((1.,),),extent_transition_by_site=(((1.,),),),
           field_return_gain=(.1,.3,.5)[i%3],
           model_id=f'E3G_THREE_TEMPORAL_{seed}_{i}')


def run_three(*,cases=24,particles=1300,smooth_cases=6,smooth_particles=700,
              paths=200,seed=20261013,out=None):
    if not(1<=cases<=96 and 200<=particles<=6000 and 0<=smooth_cases<=cases
           and 150<=smooth_particles<=3000 and 20<=paths<=800):
        raise Refusal('three-entity campaign resource bounds')
    rows=[];counts={'STAY':0,'MERGE':0,'SPLIT':0};multi=0;overlap=0
    for k in range(cases):
        m=model_for_case(k,seed);rng=random.Random(seed+721*k+119)
        state=None;ep=[];truth=[]
        for t in range(2):
            state,event=world_step(m,state,rng)
            truth.append({'event':event,'alive':len(state[0][2]),
                 'overlap':any(w[0]>.5 and w[1]>.5 for _,_,w in state[0][2])})
            ep.append(gen_epoch(m,state,rng,k,t))
            counts[event]+=1
        multi+=int(any(len(op.marks)>1 for e in ep for op in e.opportunities))
        overlap+=int(any(row['overlap'] for row in truth))
        case={'index':k,'source_model_digest':m.model_digest,
            'observation_digest':digest([e.to_dict() for e in ep]),
            'events_oracle_only':[row['event'] for row in truth],
            'max_simulated_live':max(row['alive'] for row in truth),
            'marks':[len(op.marks) for e in ep for op in e.opportunities],
            'synthetic_oracle_prohibited_from_filter':True}
        try:
            reference=three_entity_two_epoch_reference(m,ep,order=2,max_terms=3_000_000)
            actual=GaussianGroupBridgeSMC(m,particles=particles,seed=seed+101*k,
                                  max_epochs=2,max_total_draws=500000).run(ep)
            pair=lambda x,y:next((p['p_both_exist_and_cogroup'] for p in actual['group_pairs']
                     if p['birth_ordinals']==[x,y]),0.)
            w0=actual['continuous_influence_posteriors'].get('0')
            wref=reference['ordinal_W_mean_given_present'][1]['0']
            errs={
               'log_evidence':abs(reference['log_evidence']-actual['log_evidence_estimate']),
               'cardinality_t1_max':max(abs(actual['cardinality_posterior'][str(j)]-v)
                                     for j,v in reference['cardinality_epoch1'].items()),
               'co01_t1_joint':abs(pair(0,1)-reference['p_cogroup_0_1_epoch1']),
               'co12_t1_joint':abs(pair(1,2)-reference['p_cogroup_1_2_epoch1']),
               'group_merge_t1':abs(actual['group_event_posteriors'][1]['MERGE']-reference['event_merge_epoch1']),
               'weight0_mean_max':max(abs(v-w) for v,w in zip(w0['mean_given_present'],wref)) if w0 and wref else 1.,
            }
            if k<smooth_cases:
                sm=GaussianGroupBridgeHistorySmoother(m,particles=smooth_particles,
                   seed=seed+201*k,max_epochs=2,max_total_draws=500000)
                sm.run(ep)
                z=sm.smooth(paths=paths,max_backward_terms=smooth_particles*paths+1)
                first=z['smoothed_epochs'][0]
                pair01=next((p['p_both_exist_and_cogroup'] for p in first['ordinal_pair_posteriors']
                             if p['birth_ordinals']==[0,1]),0.)
                errs.update({
                  'smoothing_cardinality_t0_max':max(abs(first['cardinality_posterior'][str(j)]-v)
                                                   for j,v in reference['cardinality_epoch0'].items()),
                  'smoothing_co01_t0_joint':abs(pair01-reference['p_cogroup_0_1_epoch0'])})
                case['smoothing_diagnostics']=z['diagnostics']
            case['reference_terms']=reference['complete_history_terms'];case['errors']=errs
            case['quadrature_interval_certified']=False
            case['status']='PASS' if all(value<=LIMITS[key] for key,value in errs.items()) else 'FAIL'
        except (Refusal,BudgetExceeded,NumericInconclusive) as exc:
            case['status']='REFUSED';case['refusal']=str(exc)
        rows.append(case)
    result={'schema':'FFBBP_E3G_THREE_ENTITY_TEMPORAL_NUMERICAL_CAMPAIGN_V1',
        'claim':'SOFT_ONLY','source_truth_visible_to_estimator':False,
        'cases':rows,'seed':seed,'particles':particles,'smoothing_particles':smooth_particles,
        'smoothing_paths':paths,'smoothing_cases':smooth_cases,
        'thresholds':LIMITS,'passed':sum(r['status']=='PASS' for r in rows),
        'failed':sum(r['status']=='FAIL' for r in rows),
        'refused':sum(r['status']=='REFUSED' for r in rows),
        'event_counts':counts,'multi_return_worlds':multi,'overlap_worlds':overlap,
        'max_errors':{key:max((r['errors'][key] for r in rows if key in r.get('errors',{})),default=None)
                      for key in LIMITS},
        'overall_pass':all(r['status']=='PASS' for r in rows),
        'limits':['3 birth ordinals maximum, 2 epochs','one site, one extent, one field state',
                  'continuous Beta quadrature is not interval certified',
                  'no spatial joint motion or field-state identification qualification',
                  'engineering error gates not universal posterior bounds']}
    if out:write_json(out,result)
    return result


def run_durable(*,cases=12,seed=20261013,out=None):
    from tempfile import TemporaryDirectory
    if not 1<=cases<=32:raise Refusal('durable campaign case count')
    rows=[]
    for k in range(cases):
        m=model_for_case(k,seed)
        rng=random.Random(seed+771*k)
        state=None;eps=[]
        for t in range(2):
            state,_=world_step(m,state,rng)
            ep=gen_epoch(m,state,rng,k,t)
            eps.append(ep)
        src=[eps[1].opportunities[0],eps[0].opportunities[0]]
        row={'index':k,'arrival_order':['epoch1_sensorA','epoch0_sensorA'],'status':'NOT_RUN'}
        try:
            with TemporaryDirectory(prefix='e3g17_') as temp:
                path=Path(temp)/'journal.sqlite'
                profile=dict(particles=26,smoothing_paths=5,max_backward_terms=300,
                       seed=seed+13*k,max_total_draws=200000)
                with DurableGaussianGroupSmoothedSession(path,m,[(0,1),(1,2)],**profile) as s:
                    for t,op in enumerate(src):s.apply(op,expected_generation=t)
                    before=s.latest()
                    base=src[1]
                    rev=replace(base,revision=1,source_sha256=digest(('revised',k)),
                                status='ACTIVE' if base.status=='UNAVAILABLE' else base.status,
                                marks=(tuple(base.marks[:-1]) if base.marks else ((0.2,),)))
                    s.apply(rev,expected_generation=2,expected_revision=0)
                    final=s.latest();v=s.verify(deep=True)
                    row['journal_head']=v['journal_head']
                    row['smoothed_digest']=final['smoothed_joint_history_digest']
                    row['joint_clouds']=len(final['full_joint_filtering_clouds'])
                    row['corrected_source_changes_smoothed_digest']=(final['smoothed_joint_history_digest']!=before['smoothed_joint_history_digest'])
                    backup=Path(temp)/'backup.sqlite';s.backup(backup)
                with DurableGaussianGroupSmoothedSession(path,m,[(0,1),(1,2)],**profile) as s:
                    after=s.latest();verified=s.verify(deep=True)
                    row['restart_exact']=after==final
                    row['generation']=verified['generation']
                with DurableGaussianGroupSmoothedSession(backup,m,[(0,1),(1,2)],**profile) as s:
                    row['backup_exact']=(s.latest()==final)
                row['status']='PASS' if all((row['restart_exact'],row['backup_exact'],
                           row['corrected_source_changes_smoothed_digest'],
                           row['joint_clouds']==2,row['generation']==3)) else 'FAIL'
        except (Refusal,BudgetExceeded,NumericInconclusive) as exc:
            row['status']='REFUSED';row['refusal']=str(exc)
        rows.append(row)
    output={'schema':'FFBBP_E3G_DURABLE_SMOOTHED_REPLAY_CAMPAIGN_V1','cases':rows,
        'seed':seed,'total':cases,'passed':sum(r['status']=='PASS' for r in rows),
        'failed':sum(r['status']=='FAIL' for r in rows),
        'refused':sum(r['status']=='REFUSED' for r in rows),
        'overall_pass':all(r['status']=='PASS' for r in rows),
        'claim':'SOFT_ONLY','limits':['source journal integrity is locally checkable, not externally authenticated',
            'test uses source-separated but in-model synthetic data','SQLite data are not encrypted',
            'posterior approximation and genealogy reuse one production filter/smoother']}
    if out:write_json(out,output)
    return output


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--mode',choices=['three','durable'],required=True)
    p.add_argument('--cases',type=int,default=24);p.add_argument('--particles',type=int,default=1300)
    p.add_argument('--smoothing-cases',type=int,default=6)
    p.add_argument('--smoothing-particles',type=int,default=700)
    p.add_argument('--paths',type=int,default=200)
    p.add_argument('--seed',type=int,default=20261013)
    p.add_argument('--out',required=True)
    a=p.parse_args()
    result=(run_three(cases=a.cases,particles=a.particles,smooth_cases=a.smoothing_cases,
              smooth_particles=a.smoothing_particles,paths=a.paths,seed=a.seed,out=a.out)
            if a.mode=='three' else run_durable(cases=a.cases,seed=a.seed,out=a.out))
    print(json.dumps({k:v for k,v in result.items() if k!='cases'},indent=2))
    raise SystemExit(0 if result['overall_pass'] else 1)
