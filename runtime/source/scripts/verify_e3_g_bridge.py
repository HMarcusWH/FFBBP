#!/usr/bin/env python3
"""Independent-source synthetic B017-G + E3 Gaussian return-set verification.

Generator does NOT call GaussianGroupBridgeSMC, its transition sampler, or
bridge likelihood implementation. Structural B016/B017 model kernels remain
shared source contracts; one-epoch continuous integration is independent.
Truth stays separate from inference input. All cases, failures and refusals
are recorded, never dropped from denominators.
"""
from __future__ import annotations
import sys,os,math,json,random,argparse,time
from dataclasses import replace
from pathlib import Path
from itertools import product
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ffbbp.common import digest,Refusal,BudgetExceeded,NumericInconclusive,write_json
from ffbbp.gaussian_group_bridge import demo_model,GaussianGroupBridgeModel,log_epoch_likelihood
from ffbbp.finite_extent_reference import FiniteExtentModel
from ffbbp.gaussian_group_bridge_smc import GaussianGroupBridgeSMC
from ffbbp.gaussian_group_bridge_reference import one_epoch_quadrature,two_entity_one_epoch_quadrature
from ffbbp.gaussian_multisensor_reference import GaussianPhysicalEpoch,GaussianSensorOpportunity
from ffbbp.continuous_influence import _base_stub
from ffbbp.variable_group import _choice

THRESHOLDS={'absolute_log_evidence':.23,'absolute_presence':.12,
            'absolute_weight_mean':.12,'absolute_extent_probability':.18,
            'quadrature_order_log_evidence':5e-8}
TWO_ENTITY_THRESHOLDS={'absolute_log_evidence':.25,'maximum_cardinality_error':.10,
     'absolute_cogroup_joint':.10,'absolute_cogroup_conditional':.15,
     'absolute_weight0_mean':.12,'absolute_extent0_probability':.18,
     'quadrature_order_log_evidence':2e-7}

def poisson(rng,rate):
    if not 0<=rate<100:raise Refusal('simulation rate out of bounds')
    if rate==0:return 0
    # Knuth product on a small finite declared rate.
    x=math.exp(-rate);p=1.;n=0
    while p>x:p*=rng.random();n+=1
    return n-1


def world_step(model,old,rng):
    """Simulate directly from normalized structural kernels, not filter sampler."""
    g=model.group;b=g.base
    prevcore=None if old is None else old[0]
    frow=b.field_initial if prevcore is None else b.field_transition[prevcore[0]]
    field=_choice(rng,frow)
    pop=b.population_kernel(_base_stub(g,prevcore))
    survivors,k,_=pop[_choice(rng,[p for s,k,p in pop])]
    next_birth=0 if prevcore is None else prevcore[1]
    ids=tuple(sorted(survivors+tuple(range(next_birth,next_birth+k))))
    groups=b.group_kernel(_base_stub(g,prevcore),ids)
    event,part,_=groups[_choice(rng,[p for ev,x,p in groups])]
    weights=tuple(tuple(rng.betavariate(a,c) for a,c in g.influence_shapes(prevcore,i)) for i in ids)
    spatial=g.spatial_kernel(prevcore,ids,part,field,weights)
    positions,_=spatial[_choice(rng,[p for x,p in spatial])]
    core=(field,next_birth+k,tuple((i,s,w) for i,s,w in zip(ids,positions,weights)),part)
    rows=model.extent_rows(old,core)
    ex=tuple((i,_choice(rng,row)) for i,row in zip(ids,rows))
    return (core,ex),event


def gen_epoch(model,world,rng,case,t,*,availability='RANDOM'):
    cat=model.observation;eps=[];base=world[0];ex=dict(world[1]);s=cat.S
    for sensor_id in cat.sensors:
        status=('UNAVAILABLE' if availability=='ALL_UNAVAILABLE' or
             (availability=='RANDOM' and (case+t+ord(sensor_id[0]))%13==0) else 'ACTIVE')
        sensor=cat.sensors[sensor_id]
        marks=[]
        if status=='ACTIVE':
            for i,site,w in base[2]:
                z=site*cat.E+ex[i]
                rate=float(sensor['rates'][z])*math.exp(model.field_return_gain*sum(a*b for a,b in zip(model.group.base.field_values[base[0]],w)))
                for _ in range(poisson(rng,rate)):
                    marks.append(tuple(rng.gauss(float(u),math.sqrt(float(sensor['covariances'][z][j,j])))
                                 for j,u in enumerate(sensor['means'][z])))
            for _ in range(poisson(rng,float(sensor['clutter_rate']))):
                marks.append(tuple(rng.gauss(float(u),math.sqrt(float(sensor['clutter_covariance'][j,j])))
                                 for j,u in enumerate(sensor['clutter_mean'])))
        raw=digest(['e3g independent source',case,t,sensor_id])
        eps.append(GaussianSensorOpportunity(t,sensor_id,f'E3G-{case}-{t}-{sensor_id}',raw,t+.5,
               tuple(sorted(marks)),status,raw_origin_sha256=raw))
    return GaussianPhysicalEpoch(t,float(t),float(t+1),tuple(eps))


def case_model(i,seed,event_rich=False,two_entity=False):
    m=demo_model(max_live=4 if event_rich else (2 if two_entity else 1),max_ever_born=7 if event_rich else (2 if two_entity else 1))
    base=m.group.base
    base=replace(base,birth_rate=(2.4 if event_rich else (1.4+.35*(i%4) if two_entity else (.2,.55,1.1,1.9)[i%4])),
       survival_by_site=((.95,.97) if event_rich else ((.55,.75) if i%3==0 else (.83,.91))),
       group_event_weights=((.06,.47,.47) if event_rich else base.group_event_weights),
       group_motion_coupling=(.7 if event_rich else base.group_motion_coupling),
       population_coupling=(.45 if event_rich else (.05,.25,.5)[i%3]),
       field_motion_gain=(.33 if event_rich else (.05,.25,.5)[i%3]),
       model_id=f'E3G_GROUP_STRUCT_{seed}_{i}_{int(event_rich)}')
    g=replace(m.group,base=base,beta_initial=((1.6+(i%3)*.3,2.2),(2.1,1.6+(i%2)*.5)),
                   persistence=((7.,10.) if event_rich else (3.+(i%3)*3.,5.+(i%2)*4.)),
                   model_id=f'E3G_B017_{seed}_{i}_{int(event_rich)}')
    m=replace(m,group=g,field_return_gain=(.12 if event_rich else (.0,.25,.55)[i%3]),
              model_id=f'E3G_TEST_{seed}_{i}_{int(event_rich)}')
    if two_entity:
        # Controlled lower-rate Poisson sensor catalog keeps exhaustive 0..2
        # target/clutter-origin reference within its explicit mark budget.
        d=m.observation.to_dict()
        for sensor in d['sensors'].values():
            sensor['return_rates']=[[.45*v for v in row] for row in sensor['return_rates']]
        m=replace(m,observation=FiniteExtentModel(d))
    return m


def run_case(i,seed,particles,event_rich=False,two_entity=False):
    rng=random.Random(seed+i*11939+817)
    model=case_model(i,seed,event_rich,two_entity)
    T=4 if event_rich else 1
    old=None;truth=[];epochs=[]
    for t in range(T):
        old,event=world_step(model,old,rng)
        truth.append({'event':event,'living':len(old[0][2]),'extent':list(old[1]),'overlap':any(w[0]>.5 and w[1]>.5 for i,s,w in old[0][2])})
        epochs.append(gen_epoch(model,old,rng,i,t))
    total_marks=sum(len(op.marks) for ep in epochs for op in ep.opportunities)
    filter=GaussianGroupBridgeSMC(model,particles=particles,seed=seed+i*7+101,
                      max_epochs=4,max_marks=64,max_total_draws=1000000)
    result=filter.run(epochs)
    rec={'index':i,'status':'ADMITTED','marks':total_marks,'epochs':T,
         'simulated_events':[x['event'] for x in truth],
         'simulated_max_living':max(x['living'] for x in truth),
         'simulated_overlap':any(x['overlap'] for x in truth),
         'ess_min':min(v['ess'] for v in result['trace']),
         'log_evidence_estimate':result['log_evidence_estimate'],
         'max_association_count':max(len(p.state[0][2]) for p in filter.particles),
         'posterior_count_normalized':abs(sum(result['cardinality_posterior'].values())-1)<1e-10,
         'posterior_field_normalized':abs(sum(result['field_posterior'].values())-1)<1e-10}
    if two_entity:
        lo=two_entity_one_epoch_quadrature(model,epochs,order=4)
        hi=two_entity_one_epoch_quadrature(model,epochs,order=6)
        pair=next((p for p in result['group_pairs'] if p['birth_ordinals']==[0,1]),None)
        obj=result['continuous_influence_posteriors'].get('0')
        ref=hi['cardinality_posterior']
        errors={
           'absolute_log_evidence':abs(result['log_evidence_estimate']-hi['log_evidence']),
           'maximum_cardinality_error':max(abs(result['cardinality_posterior'][str(k)]-v) for k,v in ref.items()),
           'absolute_cogroup_joint':abs((pair['p_both_exist_and_cogroup'] if pair else 0.)-hi['p_both_exist_and_cogroup']),
           'absolute_cogroup_conditional':abs((pair['p_cogroup_given_both'] if pair else 0.)-hi['p_cogroup_given_both']),
           'absolute_weight0_mean':max(abs(x-y) for x,y in zip(obj['mean_given_present'],hi['weight0_means_given_present'])) if obj else 1.,
           'absolute_extent0_probability':max(abs(result['extent_posteriors']['0']['extent_mode_given_present'][k]-v) for k,v in hi['extent0_given_present'].items()) if obj else 1.,
           'quadrature_order_log_evidence':abs(hi['log_evidence']-lo['log_evidence'])}
        rec['errors']=errors;rec['reference_log_evidence']=hi['log_evidence']
        rec['passed']=all(v<=TWO_ENTITY_THRESHOLDS[k] for k,v in errors.items())
    elif not event_rich:
        lo=one_epoch_quadrature(model,epochs,order=8)
        hi=one_epoch_quadrature(model,epochs,order=14)
        a=result['continuous_influence_posteriors'].get('0')
        errors={
           'absolute_log_evidence':abs(result['log_evidence_estimate']-hi['log_evidence']),
           'absolute_presence':abs(result['cardinality_posterior']['1']-hi['cardinality_posterior']['1']),
           'absolute_weight_mean':max(abs(x-y) for x,y in zip(a['mean_given_present'],hi['weight_means_given_present'])) if a else 1.,
           'absolute_extent_probability':max(abs(result['extent_posteriors']['0']['extent_mode_given_present'][k]-hi['extent_given_present'][k]) for k in hi['extent_given_present']) if a else 1.,
           'quadrature_order_log_evidence':abs(hi['log_evidence']-lo['log_evidence'])}
        rec['errors']=errors;rec['reference_log_evidence']=hi['log_evidence']
        rec['passed']=all(v<=THRESHOLDS[k] for k,v in errors.items())
    else:
        # Actual multi-entity full-history oracle remains an open task.  Test
        # full likelihood A/B on admitted *small* true observations only.
        rec['passed']=rec['posterior_count_normalized'] and rec['posterior_field_normalized'] and all(
              math.isfinite(x['ess']) and x['ess']>0 for x in result['trace'])
        rec['multi_entity_exact_posterior_reference']='NOT_IMPLEMENTED'
        rec['independent_generator_uses_shared_structural_model_kernels']=True
    return rec,{'case':i,'model_digest':model.model_digest,'truth':truth}


def main(argv=None):
    p=argparse.ArgumentParser()
    p.add_argument('--cases',type=int,default=48);p.add_argument('--seed',type=int,default=20261013)
    p.add_argument('--particles',type=int,default=4000);p.add_argument('--event-rich',action='store_true')
    p.add_argument('--two-entity',action='store_true')
    p.add_argument('--out',required=True);p.add_argument('--oracle-out')
    a=p.parse_args(argv)
    if not 1<=a.cases<=500 or not 10<=a.particles<=12000 or (a.event_rich and a.two_entity):raise SystemExit('invalid campaign bounds/modes')
    rows=[];truths=[];ts=time.monotonic()
    for i in range(a.cases):
        try:record,truth=run_case(i,a.seed,a.particles,a.event_rich,a.two_entity)
        except (Refusal,BudgetExceeded,NumericInconclusive,ValueError) as e:
            record={'index':i,'status':'REFUSED','passed':False,'reason':str(e)};truth=None
        rows.append(record)
        if truth is not None:truths.append(truth)
        if (i+1)%8==0:print(f'{i+1}/{a.cases} completed, failures {sum(not r["passed"] for r in rows)}',flush=True)
    fails=[x for x in rows if not x['passed']]
    summary={'schema':'E3_G_BRIDGE_SYNTHETIC_VERIFICATION_V1',
       'runtime':'2.0.0.post2.dev14','research_claim':'SOFT_ONLY',
       'seed':a.seed,'cases':a.cases,'particles':a.particles,'event_rich':a.event_rich,'two_entity':a.two_entity,
       'admitted':sum(x['status']=='ADMITTED' for x in rows),
       'refused':sum(x['status']=='REFUSED' for x in rows),
       'passed':sum(x['passed'] for x in rows),'failed':len(fails),
       'elapsed_seconds':time.monotonic()-ts,'predeclared_thresholds':TWO_ENTITY_THRESHOLDS if a.two_entity else (THRESHOLDS if not a.event_rich else None),
       'maximum_errors':({k:max(r['errors'][k] for r in rows if 'errors' in r) for k in (TWO_ENTITY_THRESHOLDS if a.two_entity else THRESHOLDS)}
                         if not a.event_rich and any('errors' in r for r in rows) else None),
       'split_events':sum('SPLIT'==v for row in rows for v in row.get('simulated_events',[])),
       'merge_events':sum('MERGE'==v for row in rows for v in row.get('simulated_events',[])),
       'overlap_worlds':sum(bool(row.get('simulated_overlap')) for row in rows),
       'world_records':rows,'outcome':'PASS' if not fails else 'FAIL',
       'scope':'finite E3 Poisson Gaussian marks + B017 G capped population; no blinded study, no global posterior bound'}
    write_json(a.out,summary)
    if a.oracle_out:write_json(a.oracle_out,{'oracle_only':True,'admission':'EVALUATOR_ONLY','world_truth':truths})
    print(json.dumps({k:summary[k] for k in ('outcome','admitted','passed','failed','split_events','merge_events','overlap_worlds','maximum_errors')}),flush=True)
    return 0 if not fails else 2

if __name__=='__main__':raise SystemExit(main())
