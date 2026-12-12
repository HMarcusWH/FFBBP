"""B016 source-separated finite tiny-world synthetic comparison and cap stress.

A standalone generator draws from enumerated full transition rows, then
samples Bernoulli emissions + independent Poisson clutter (not the estimator's
likelihood function or particle sampler). The oracle truth is never supplied to
the estimation constructors. This is *in-model* synthetic verification only.
"""
from __future__ import annotations
import argparse, json, math, random, time
from collections import Counter
from dataclasses import asdict, replace
from pathlib import Path

from ffbbp.common import digest
from ffbbp.multisensor_group import ObservationOpportunity, PhysicalEpoch
from ffbbp.variable_group import demo_model,VariableCardinalityGroupModel,epoch_likelihood
from ffbbp.variable_group_reference import full_history_oracle,tv_distance
from ffbbp.variable_group_smc import VariableGParticleFilter


def draw(weights,rng):
    u=rng.random()*sum(weights);z=0.
    for i,w in enumerate(weights):
        z+=w
        if u<z:return i
    return len(weights)-1


def poisson(rate,rng):
    if rate==0:return 0
    threshold=math.exp(-rate);v=1.;k=0
    while True:
        v*=rng.random()
        if v<=threshold:return k
        k+=1


def independent_observed_marks(model,world,rng):
    sensor=model.sensors[0];marks=[]
    for _,site,mode in world[2]:
        if rng.random()>=sensor.detection_by_state[site]:continue
        response=sum(a*b for a,b in zip(model.field_values[world[0]],model.influence_options[mode]))
        baseline=sensor.mark_one_by_state[site]
        if baseline in (0,1):one=baseline
        else:
            shifted=math.log(baseline/(1-baseline))+sensor.field_gain*response
            one=1/(1+math.exp(-shifted))
        marks.append(int(rng.random()<one))
    for k in (0,1):marks.extend([k]*poisson(sensor.clutter_rate*sensor.clutter_mix[k],rng))
    return tuple(sorted(marks))


def generated_case(i,seed,*,event_rich=False):
    rng=random.Random(seed+1777*i)
    m=demo_model(max_live=2,max_ever_born=2)
    m=replace(m,birth_rate=(.2,.55,1.4,2.2)[i%4],
        population_coupling=(-.7,0.,.3,.9)[(i//4)%4],
        group_motion_coupling=(0.,.2,.6)[(i//16)%3],
        model_id=f'B016_INDEPENDENT_WORLD_{seed}_{i}')
    if event_rich:
        m=replace(m,group_event_weights=(.12,.46,.42),birth_rate=2.25,
                  survival_by_site=(.98,.97),model_id=f'B016_EVENT_RICH_{seed}_{i}')
    epochs=[];last=None;hidden=[]
    for t in range(2):
        transitions=m.transition_events(last)
        next_,event,_=transitions[draw([p for _,_,p in transitions],rng)]
        marks=independent_observed_marks(m,next_,rng)
        status='INACTIVE' if i%9==0 and t==0 else 'ACTIVE'
        if status!='ACTIVE':marks=()
        op=ObservationOpportunity('A',f'case{i}-epoch{t}',status,marks,
                     source_sha256=digest(['B016',seed,i,t,'real_origin']))
        epochs.append(PhysicalEpoch(t,float(t),(op,)))
        hidden.append({'epoch':t,'live_count':len(next_[2]),'birth_count':next_[1],
                       'group_event':event})
        last=next_
    return m,tuple(epochs),hidden


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--cases',type=int,default=24)
    parser.add_argument('--particles',type=int,default=1800)
    parser.add_argument('--seed',type=int,default=20261013)
    parser.add_argument('--event-rich',action='store_true',help='separately declared high split/merge-probability research law')
    parser.add_argument('--out',required=True)
    args=parser.parse_args()
    if args.cases<1 or args.cases>96 or args.particles<100 or args.particles>10000:
        parser.error('B016 independent campaign cap')
    # Frozen *engineering* tolerances; not a statistical confidence/power guarantee.
    limits={'maximum_full_state_tv':.30,'mean_full_state_tv':.19,
            'maximum_cardinality_tv':.13,'maximum_abs_log_evidence_error':.17}
    results=[];start=time.monotonic()
    max_err={'full_state_tv':0.,'cardinality_tv':0.,'abs_log_evidence_error':0.}
    errors=[]
    for i in range(args.cases):
        model,epochs,hidden=generated_case(i,args.seed,event_rich=args.event_rich)
        try:
            exact=full_history_oracle(model,epochs,max_paths=130000)
            engine=VariableGParticleFilter(model,particles=args.particles,seed=args.seed+i+31,
                   max_epochs=2,max_total_draws=500000)
            got=engine.run(epochs)
            approx={(r['field'],r['next_birth_id'],tuple(tuple(x) for x in r['entities']),
                     tuple(tuple(x) for x in r['groups'])):r['probability'] for r in got['posterior_rows']}
            tv=tv_distance(exact['posterior'],approx)
            cardinality_tv=.5*sum(abs(exact['cardinality_posterior'][k]-v)
                                for k,v in got['cardinality_posterior'].items())
            log_error=abs(exact['log_evidence']-got['log_evidence_estimate'])
            for name,value in [('full_state_tv',tv),('cardinality_tv',cardinality_tv),
                               ('abs_log_evidence_error',log_error)]:
                max_err[name]=max(max_err[name],value)
            results.append({'case':i,'status':'ADMITTED','truth_private':hidden,
                'observation_digest':digest([asdict(e) for e in epochs]),
                'observed_marks':[len(e.opportunities[0].marks) for e in epochs],
                'full_state_tv':tv,'cardinality_tv':cardinality_tv,
                'abs_log_evidence_error':log_error,
                'reference_histories':exact['histories'],
                'ess_final':got['trace'][-1]['ess'],
                'final_live_truth':hidden[-1]['live_count']})
        except Exception as e:
            errors.append({'case':i,'error_type':type(e).__name__,'error':str(e)})
            results.append({'case':i,'status':'REFUSED','reason':str(e)})
    admitted=[r for r in results if r['status']=='ADMITTED']
    means={k:sum(r[k] for r in admitted)/len(admitted) if admitted else math.nan
           for k in ('full_state_tv','cardinality_tv','abs_log_evidence_error')}
    passed=(not errors and max_err['full_state_tv']<=limits['maximum_full_state_tv']
            and means['full_state_tv']<=limits['mean_full_state_tv']
            and max_err['cardinality_tv']<=limits['maximum_cardinality_tv']
            and max_err['abs_log_evidence_error']<=limits['maximum_abs_log_evidence_error'])
    response={'schema':'FFBBP_B016_VARIABLE_POPULATION_IN_MODEL_REFERENCE_CAMPAIGN_V1',
              'claim':'SOFT_ONLY','status':'PASS_IN_MODEL_ENGINEERING_GATES' if passed else 'FAIL_OR_REFUSED',
              'samples':args.cases,'admitted':len(admitted),'refusals':len(errors),
              'seed':args.seed,'particles':args.particles,'event_rich':args.event_rich,'bounds':limits,
              'mean_errors':means,'max_errors':max_err,'errors':errors,
              'simulated_events':dict(Counter(h['group_event'] for r in admitted for h in r['truth_private'])),
              'elapsed_seconds':time.monotonic()-start,
              'exact_reference_shared_model_kernel':True,
              'independent_emission_sampling_and_full_history_structure':True,
              'external_validation':False,'results':results}
    Path(args.out).parent.mkdir(parents=True,exist_ok=True)
    Path(args.out).write_text(json.dumps(response,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:v for k,v in response.items() if k not in ('results','errors')}))
    return 0 if passed else 2

if __name__=='__main__':raise SystemExit(main())
