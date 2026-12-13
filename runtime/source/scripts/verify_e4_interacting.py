#!/usr/bin/env python3
"""Source-separated E4 finite G-family generator + independent A/B oracle campaign.

Synthetic hidden worlds are drawn with the independently authored reference-B
transition table and a separate NumPy categorical/Poisson sampler. They are
not external-domain truth and cannot validate identifiability or robustness.
"""
from __future__ import annotations
import argparse,hashlib,json,math,sys,time
from dataclasses import asdict
from pathlib import Path
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ffbbp.common import Refusal,BudgetExceeded,digest,write_json
from ffbbp.interacting_group import InteractingGroupModel,ExactInteractingGroupFilter
from ffbbp.interacting_group_reference import independent_transition_events,independent_forward,independent_full_paths
from ffbbp.multisensor_group import SensorLaw,ObservationOpportunity,PhysicalEpoch


def make_model(seed):
    rng=np.random.default_rng(seed)
    n=1 if seed%9==0 else 2
    fcount=1 if seed%7==0 else 2
    inf_count=2 if seed%3==0 else 3
    field_values=tuple(tuple(float(x) for x in rng.uniform(-1,1,2)) for _ in range(fcount))
    initial=tuple(map(float,rng.dirichlet(np.ones(fcount))))
    transition=tuple(tuple(map(float,rng.dirichlet(np.ones(fcount)))) for _ in range(fcount))
    options=((1.,0.),(.55,.6)) if inf_count==2 else ((1.,0.),(0.,1.),(.7,.7))
    influences=tuple(map(float,rng.dirichlet(np.ones(inf_count))))
    influence_transition=tuple(tuple(map(float,rng.dirichlet(np.ones(inf_count)))) for _ in range(inf_count))
    sensor_rows=[]
    for src in ('A','B'):
        sensor_rows.append(SensorLaw(src,tuple(map(float,rng.uniform(.25,.82,2))),
                                     tuple(map(float,rng.uniform(.18,.85,2))),
                                     float(rng.uniform(.01,.14)),
                                     tuple(map(float,rng.dirichlet(np.ones(2)))),
                                     float(rng.uniform(-.7,.7))))
    return InteractingGroupModel(
        entity_ids=tuple(f'e{i}' for i in range(n)),field_values=field_values,
        field_initial=initial,field_transition=transition,
        site_count=2,birth_probability=tuple(map(float,rng.uniform(.35,.85,n))),
        survival_probability=tuple(map(float,rng.uniform(.7,.97,n))),
        birth_site=tuple(map(float,rng.dirichlet(np.ones(2)))),
        motion_transition=tuple(tuple(map(float,rng.dirichlet(np.ones(2)))) for _ in range(2)),
        influence_options=options,influence_initial=influences,influence_transition=influence_transition,
        sensors=tuple(sensor_rows),group_event_weights=tuple(map(float,rng.dirichlet(np.ones(3)))),
        population_coupling=float(rng.uniform(-.9,1.1)),
        group_motion_coupling=float(rng.uniform(-.8,1.0)),
        nongroup_motion_coupling=float(rng.uniform(-.7,.1)),
        field_motion_gain=float(rng.uniform(-.7,.7)),
        model_id='E4_INDEPENDENT_SYNTH_MODEL_'+str(seed))


def draw(seed):
    """Sealed oracle simulation without any production E4 filter imports."""
    rng=np.random.default_rng(seed*17+11)
    m=make_model(seed)
    epochs=[];truth=[];old=None
    horizon=3 if seed%31==0 else (2 if seed%4==0 else 1)
    for t in range(horizon):
        possibilities=independent_transition_events(m,old)
        keys=tuple(possibilities)
        idx=int(rng.choice(len(keys),p=list(possibilities.values())))
        old,event=keys[idx]
        f,sites,part,inf=old
        truth.append({'epoch':t,'sites':sites,'groups':part,'field_index':f,
                      'influence_indices':inf,'event':event})
        observations=[]
        for src in ('A','B'):
            available=not (src=='B' and t==0 and seed%11==0)
            marks=[]
            law=m.sensor_map[src]
            if available:
                for i,loc in enumerate(sites):
                    if loc<0:continue
                    if rng.random()>=law.detection_by_state[loc]:continue
                    base=law.mark_one_by_state[loc]
                    w=m.influence_options[inf[i]];F=m.field_values[f]
                    s=w[0]*F[0]+w[1]*F[1]
                    score=math.log(base/(1-base))+law.field_gain*s
                    one=(1/(1+math.exp(-score)) if score>=0 else math.exp(score)/(1+math.exp(score)))
                    marks.append(int(rng.random()<one))
                for category in (0,1):
                    rate=law.clutter_rate*law.clutter_mix[category]
                    marks.extend((category,)*int(rng.poisson(rate)))
                marks.sort()
            raw=f'{seed}-{t}-{src}-{available}-{marks}'.encode()
            observations.append(ObservationOpportunity(src,f'event-{seed}-{t}-{src}',
                    'ACTIVE' if available else 'INACTIVE',tuple(marks),
                    source_sha256=hashlib.sha256(raw).hexdigest(),
                    raw_evidence_id=f'origin-{seed}-{t}-{src}'))
        epochs.append(PhysicalEpoch(t,float(t),tuple(observations)))
    return m,epochs,truth


def campaign(cases,seed,max_marks=8,max_work=300000):
    records=[];max_ab=0.;max_ar=0.;max_posterior=0.;split=merge=overlap=0
    started=time.monotonic()
    for i in range(cases):
        generation_seed=seed+i
        m,epochs,truth=draw(generation_seed)
        obs=sum(len(x.marks) for ep in epochs for x in ep.opportunities)
        row={'index':i,'seed':generation_seed,'entity_slots':m.n,'field_modes':len(m.field_values),
             'influence_modes':len(m.influence_options),'epochs':len(epochs),'marks':obs,
             'model_digest':m.model_digest,'observations_digest':digest([asdict(ep) for ep in epochs]),
             'oracle_digest_ONLY_not_worker_input':digest(truth)}
        split+=int(any(t['event']=='SPLIT' for t in truth))
        merge+=int(any(t['event']=='MERGE' for t in truth))
        overlap+=int(any(any((inf>=0 and all(x>0 for x in m.influence_options[inf]))
                              for inf in t['influence_indices']) for t in truth))
        if obs>max_marks:
            try:ExactInteractingGroupFilter(m,max_marks=max_marks,max_work=max_work).run(epochs)
            except BudgetExceeded:pass
            else:raise AssertionError('mark budget not refused')
            row.update(status='BUDGET_REFUSED',reason='total marks >'+str(max_marks))
            records.append(row);continue
        try:
            a=ExactInteractingGroupFilter(m,max_marks=max_marks,max_work=max_work)
            b=ExactInteractingGroupFilter(m,max_marks=max_marks,max_work=max_work)
            result_a=a.run(epochs,algorithm='A')
            result_b=b.run(epochs,algorithm='B')
            alt=independent_forward(m,epochs,max_terms=max_work,max_worlds=800)
        except BudgetExceeded as exc:
            row.update(status='BUDGET_REFUSED',reason=str(exc));records.append(row);continue
        ab=abs(a.log_evidence-b.log_evidence)
        ar=abs(a.log_evidence-alt['log_evidence'])
        post_err=max(abs(a.posterior.get(k,0.)-alt['posterior'].get(k,0.)) for k in a.posterior)
        assert max(ab,ar,post_err)<1e-9,(generation_seed,ab,ar,post_err)
        assert a.posterior.keys()==b.posterior.keys()==alt['posterior'].keys()
        assert abs(math.fsum(a.posterior.values())-1)<1e-11
        max_ab=max(max_ab,ab);max_ar=max(max_ar,ar);max_posterior=max(max_posterior,post_err)
        if len(epochs)==1 and i%37==0:
            brute=independent_full_paths(m,epochs,max_paths=max_work)
            assert abs(brute['log_evidence']-a.log_evidence)<1e-10
        row.update(status='PASS',log_evidence=a.log_evidence,reference_A_B_error=ab,
                   reference_A_independent_B_error=ar,posterior_max_error=post_err,
                   event_probability_digest=digest(result_a['group_event_posterior']),
                   overlap_posterior_digest=digest(result_a['overlapping_influence_probability']))
        records.append(row)
    stats={'schema':'E4_INTERACTING_FINITE_SYNTH_RECEIPT_V1','seed':seed,'cases':cases,
           'pass':sum(r['status']=='PASS' for r in records),
           'budget_refused':sum(r['status']=='BUDGET_REFUSED' for r in records),
           'max_AB_log_evidence_diff':max_ab,'max_A_independent_log_evidence_diff':max_ar,
           'max_joint_posterior_probability_difference':max_posterior,
           'generated_worlds_with_split_event':split,'generated_worlds_with_merge_event':merge,
           'generated_worlds_with_at_least_one_overlapping_field_influence':overlap,
           'elapsed_seconds':time.monotonic()-started,
           'generator_uses_independently_authored_transition_B':True,
           'generator_source_oracle_separate_from_inference_worker':True,
           'external_blinded_validation':False,'scientific_sensitivity_qualified':False,
           'claim':'SOFT_ONLY','records':records}
    if stats['pass']+stats['budget_refused']!=cases:raise AssertionError('lost world')
    return stats


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--cases',type=int,default=120)
    p.add_argument('--seed',type=int,default=20261013)
    p.add_argument('--out',required=True)
    args=p.parse_args()
    if not 1<=args.cases<=2000:raise SystemExit('cases must be 1..2000')
    report=campaign(args.cases,args.seed)
    write_json(args.out,report)
    print(json.dumps({k:v for k,v in report.items() if k!='records'},indent=2))


if __name__=='__main__':main()
