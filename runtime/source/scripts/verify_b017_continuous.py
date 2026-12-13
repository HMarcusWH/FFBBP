"""B017 source-separated synthetic exact-overlap and event-rich stress campaign.

Generator: independently implemented survival/birth/Gibbs and sensor mark
sampler (categorical exact enumeration), with a private truth record. Solver:
continuous Beta/true-Gibbs bootstrap particle approximation. Tiny reference:
independent deterministic Gauss-Jacobi W marginal integration. Reference is
NUMERICAL, not a proof of interval enclosure. No real data/causal inference.
"""
from __future__ import annotations
import argparse,json,math,random,time
from dataclasses import asdict,replace
from itertools import product
from pathlib import Path
from collections import Counter
from ffbbp.common import digest
from ffbbp.multisensor_group import PhysicalEpoch,ObservationOpportunity,canonical_partition
from ffbbp.continuous_influence import demo_model
from ffbbp.continuous_influence_smc import ContinuousInfluenceParticleFilter
from ffbbp.continuous_influence_reference import quadrature_reference


def pick(rng,seq):
    u=rng.random()*math.fsum(p for item,p in seq)
    acc=0.
    for item,p in seq:
        acc+=p
        if u<acc:return item
    return seq[-1][0]


def poisson(rng,lam):
    if lam==0:return 0
    val=math.exp(-lam);q=1.;k=0
    while q>val:
        q*=rng.random()
        if q>val:k+=1
    return k


def _proposed_groups(old,ids):
    retained=tuple(tuple(i for i in group if i in ids) for group in (() if old is None else old[3]))
    existing=tuple(x for x in retained if x)
    used={j for group in existing for j in group}
    base=canonical_partition(existing+tuple((i,) for i in ids if i not in used))
    split=[];merge=[]
    for idx,group in enumerate(base):
        if len(group)>1:
            for bits in product((0,1),repeat=len(group)-1):
                a=(group[0],)+tuple(x for x,b in zip(group[1:],bits) if not b)
                b=tuple(x for x,v in zip(group[1:],bits) if v)
                if b:split.append(canonical_partition(base[:idx]+base[idx+1:]+(a,b)))
    for i in range(len(base)):
        for j in range(i+1,len(base)):
            merge.append(canonical_partition(tuple(block for k,block in enumerate(base) if k not in (i,j))+
                                        (tuple(sorted(base[i]+base[j])),)))
    return base,tuple(sorted(set(split))),tuple(sorted(set(merge)))


def generate_step(rng,model,old):
    b=model.base
    oldfield=old[0] if old is not None else None
    f=pick(rng,list(enumerate(b.field_initial if oldfield is None else b.field_transition[oldfield])))
    ents=() if old is None else old[2]
    oldpart=() if old is None else old[3]
    nxt=0 if old is None else old[1]
    options=[]
    for survivors_mask in product((0,1),repeat=len(ents)):
        survivors=tuple(ent[0] for ent,bit in zip(ents,survivors_mask) if bit)
        logp=0.
        for (_,site,_),bit in zip(ents,survivors_mask):
            p=b.survival_by_site[site]
            v=p if bit else (1-p)
            logp+=math.log(v) if v>0 else -math.inf
        limit=min(b.max_births_per_epoch,b.max_live-len(survivors),b.max_ever_born-nxt)
        for births in range(limit+1):
            if not math.isfinite(logp):continue
            if b.birth_rate==0 and births:continue
            lp=logp+(-b.birth_rate+births*math.log(b.birth_rate)-math.lgamma(births+1)
                     if b.birth_rate else 0.)
            pairs=(len(survivors)+births)*(len(survivors)+births-1)//2
            sameold=sum(sum(i in survivors for i in g)*(sum(i in survivors for i in g)-1)//2 for g in oldpart)
            options.append(((survivors,births),lp+b.population_coupling*(pairs+sameold)))
    top=max(score for item,score in options)
    choose=pick(rng,[(item,math.exp(score-top)/sum(math.exp(v-top) for key,v in options))
                     for item,score in options])
    survivors,births=choose
    ids=tuple(sorted(survivors+tuple(range(nxt,nxt+births))))
    base,splits,merges=_proposed_groups(old,ids)
    stay,ps,pm=b.group_event_weights
    events=[(('STAY',base),stay)]
    events.extend((('SPLIT',p),ps/len(splits)) for p in splits) if splits else events.append((('STAY',base),ps))
    events.extend((('MERGE',p),pm/len(merges)) for p in merges) if merges else events.append((('STAY',base),pm))
    ev,part=pick(rng,events)
    prev={} if old is None else {i:(s,w) for i,s,w in old[2]}
    W=[]
    for i in ids:
        pair=[]
        for j,(a,c) in enumerate(model.beta_initial):
            if i in prev:
                a+=model.persistence[j]*prev[i][1][j]
                c+=model.persistence[j]*(1-prev[i][1][j])
            pair.append(rng.betavariate(a,c))
        W.append(tuple(pair))
    # Independent exhaustive spatial enumerator, rather than the estimator's
    # envelope-rejection generator or the model's spatial_kernel routine.
    space=[]
    for locations in product(range(b.site_count),repeat=len(ids)):
        lp=0.
        for i,s,w in zip(ids,locations,W):
            baseline=b.motion_transition[prev[i][0]][s] if i in prev else b.birth_site[s]
            if baseline==0:lp=-math.inf;break
            response=sum(w[c]*b.field_values[f][c] for c in (0,1))
            lp+=math.log(baseline)+b.field_motion_gain*response*(2*s/max(1,b.site_count-1)-1)
        if not math.isfinite(lp):continue
        for a in range(len(ids)):
            for k in range(a+1,len(ids)):
                if locations[a]==locations[k]:
                    jointly=any(ids[a] in g and ids[k] in g for g in part)
                    lp+=b.group_motion_coupling if jointly else b.nongroup_motion_coupling
        space.append((locations,lp))
    peak=max(lp for loc,lp in space)
    norm=sum(math.exp(lp-peak) for loc,lp in space)
    locations=pick(rng,[(x,math.exp(p-peak)/norm) for x,p in space])
    world=(f,nxt+births,tuple((i,s,w) for i,s,w in zip(ids,locations,W)),part)
    model.validate_world(world)
    return world,ev


def sample_marks(rng,model,state,t,*,status='ACTIVE',case=0):
    sensor=model.base.sensors[0]
    result=[]
    if status=='ACTIVE':
        for _,site,w in state[2]:
            if rng.random()<sensor.detection_by_state[site]:
                u=sum(model.base.field_values[state[0]][c]*w[c] for c in (0,1))
                p0=sensor.mark_one_by_state[site]
                if 0<p0<1:
                    x=math.log(p0/(1-p0))+sensor.field_gain*u
                    p=1/(1+math.exp(-x))
                else:p=p0
                result.append(int(rng.random()<p))
        for j in (0,1):result.extend([j]*poisson(rng,sensor.clutter_rate*sensor.clutter_mix[j]))
    return ObservationOpportunity(sensor.source_id,f'B017-case{case}-epoch{t}',status,
          tuple(sorted(result)),source_sha256=digest(['b017 source',case,t]))


def build_case(i,seed,*,event_rich=False):
    rng=random.Random(seed+12893*i)
    m=demo_model(max_live=(4 if event_rich else 1),max_ever_born=(6 if event_rich else 1),
                 model_id=f'B017_WORLD_{seed}_{i}_{int(event_rich)}')
    b=m.base
    b=replace(b,birth_rate=(2.6 if event_rich else (.3,.7,1.2,2.1)[i%4]),
         survival_by_site=((.96,.96) if event_rich else ((.65,.9) if i%2 else (.85,.93))),
         group_event_weights=((.12,.44,.44) if event_rich else b.group_event_weights),
         population_coupling=((.25,.55,.8)[i%3] if event_rich else (-.2,.3,.65)[i%3]),
         field_motion_gain=(.1 if event_rich else (.05,.3)[i%2]),
         group_motion_coupling=(.5 if event_rich else b.group_motion_coupling),
         model_id=f'B017_STRUCT_{seed}_{i}_{int(event_rich)}')
    m=replace(m,base=b,beta_initial=(((1.5,3.),(2.5,2.)) if i%2 else ((2.,2.),(3.,1.8))),
              persistence=((4.,12.) if i%3==0 else (9.,8.)))
    tmax=4 if event_rich else (1 if i%2==0 else 2)
    obs=[];truth=[];last=None
    for t in range(tmax):
        world,event=generate_step(rng,m,last)
        status='INACTIVE' if ((i+2*t)%9==0 and not event_rich) else 'ACTIVE'
        op=sample_marks(rng,m,world,t,status=status,case=i)
        obs.append(PhysicalEpoch(t,float(t),(op,)))
        truth.append({'epoch':t,'population':len(world[2]),'event':event,
                      'simulated_overlap_count':sum(w[0]>.5 and w[1]>.5 for _,_,w in world[2])})
        last=world
    return m,tuple(obs),truth


def main(argv=None):
    p=argparse.ArgumentParser()
    p.add_argument('--cases',type=int,default=24)
    p.add_argument('--particles',type=int,default=3600)
    p.add_argument('--seed',type=int,default=20261013)
    p.add_argument('--quadrature-order',type=int,default=10)
    p.add_argument('--event-rich',action='store_true')
    p.add_argument('--out',required=True)
    a=p.parse_args(argv)
    if not 1<=a.cases<=96 or not 100<=a.particles<=12000 or not 2<=a.quadrature_order<=20:
        p.error('B017 campaign limits')
    # Engineering tolerances precommitted before cases are evaluated.
    gates={'max_abs_log_evidence_error':.22,'mean_abs_log_evidence_error':.085,
           'max_abs_p_present_error':.17,'max_abs_W_mean_error':.16,
           'mean_abs_W_mean_error':.065,
           'max_quadrature_log_convergence':.003}
    results=[];start=time.monotonic();refusals=[]
    for i in range(a.cases):
        try:
            model,epochs,private=build_case(i,a.seed,event_rich=a.event_rich)
            solver=ContinuousInfluenceParticleFilter(model,particles=a.particles,seed=a.seed+i+333,
                   max_epochs=5,max_total_draws=1000000,event_boost=(1.8 if a.event_rich else 1.))
            got=solver.run(epochs)
            r={'case':i,'status':'ADMITTED','observation_digest':digest([asdict(x) for x in epochs]),
               'private_truth':private,'observed_count':sum(len(x.marks) for ep in epochs for x in ep.opportunities),
               'ess_min':min(x['ess'] for x in got['trace']),
               'posterior_cardinality':got['cardinality_posterior'],'p_w_present_ids':len(got['continuous_influence_posteriors']),
               'log_evidence_estimate':got['log_evidence_estimate']}
            if not a.event_rich:
                quad=quadrature_reference(model,epochs,order=a.quadrature_order)
                # For the continuous 1-ordinal model, conditional W output has key '0'.
                w=got['continuous_influence_posteriors'].get('0')
                r.update({'quadrature_log_evidence':quad['log_evidence'],
                          'abs_log_evidence_error':abs(quad['log_evidence']-got['log_evidence_estimate']),
                          'abs_p_present_error':abs(quad['p_present']-got['cardinality_posterior']['1']),
                          'abs_W_mean_errors':[abs(x-y) for x,y in zip(
                              quad['influence_posterior_given_present']['mean_given_present'],
                              w['mean_given_present'])] if w else None,
                          'quadrature_terms':quad['evaluated_terms']})
                if i<min(a.cases,8):
                    high=quadrature_reference(model,epochs,order=min(a.quadrature_order+4,20))
                    r['quadrature_log_convergence']=abs(high['log_evidence']-quad['log_evidence'])
            results.append(r)
        except Exception as e:
            refusals.append({'case':i,'kind':type(e).__name__,'detail':str(e)})
            results.append({'case':i,'status':'REFUSED','reason':str(e)})
    admitted=[r for r in results if r['status']=='ADMITTED']
    def mx(key):return max((r[key] for r in admitted if key in r),default=0.)
    def avg(xs):return sum(xs)/len(xs) if xs else 0.
    mean_log=avg([r.get('abs_log_evidence_error',0.) for r in admitted])
    mean_W=avg([v for r in admitted for v in (r.get('abs_W_mean_errors') or [])])
    max_W=max((v for r in admitted for v in (r.get('abs_W_mean_errors') or [])),default=0.)
    if a.event_rich:
        passes=len(admitted)==a.cases and not refusals and all(math.isfinite(r['log_evidence_estimate']) and
            abs(sum(r['posterior_cardinality'].values())-1)<1e-9 for r in admitted)
        verdict='PASS_SYNTHETIC_MODEL_AND_NORMALIZATION' if passes else 'FAIL_OR_REFUSED'
    else:
        passes=(len(admitted)==a.cases and not refusals and mx('abs_log_evidence_error')<=gates['max_abs_log_evidence_error']
                and mean_log<=gates['mean_abs_log_evidence_error']
                and mx('abs_p_present_error')<=gates['max_abs_p_present_error']
                and max_W<=gates['max_abs_W_mean_error'] and mean_W<=gates['mean_abs_W_mean_error']
                and mx('quadrature_log_convergence')<=gates['max_quadrature_log_convergence'])
        verdict='PASS_FINITE_ENGINEERING_TOLERANCES' if passes else 'FAIL_OR_REFUSED'
    report={'schema':'FFBBP_B017_CONTINUOUS_INFLUENCE_SOURCE_SEPARATED_CAMPAIGN_1',
        'claim':'SOFT_ONLY','status':verdict,'cases':a.cases,'admitted':len(admitted),'refusals':refusals,
        'seed':a.seed,'particles':a.particles,'quadrature_order':a.quadrature_order,
        'event_rich':a.event_rich,'gates':gates if not a.event_rich else None,
        'mean_abs_log_evidence_error':mean_log if not a.event_rich else None,
        'max_abs_log_evidence_error':mx('abs_log_evidence_error') if not a.event_rich else None,
        'max_abs_p_present_error':mx('abs_p_present_error') if not a.event_rich else None,
        'mean_abs_W_mean_error':mean_W if not a.event_rich else None,
        'max_abs_W_mean_error':max_W if not a.event_rich else None,
        'max_quadrature_log_convergence':mx('quadrature_log_convergence') if not a.event_rich else None,
        'minimum_particle_ess':min((r['ess_min'] for r in admitted),default=None),
        'simulated_group_events':dict(Counter(v['event'] for r in admitted for v in r['private_truth'])),
        'truth_separated_from_filter':True,'generator_finite_laws_independently_enumerated':True,
        'quad_reference_rederived_one_ordinal':not a.event_rich,
        'continuous_integration_numerical_not_certified':True,'real_world_science':False,
        'elapsed_seconds':time.monotonic()-start,'case_results':results}
    Path(a.out).parent.mkdir(parents=True,exist_ok=True)
    Path(a.out).write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='case_results'},sort_keys=True))
    return 0 if passes else 2
if __name__=='__main__':raise SystemExit(main())
