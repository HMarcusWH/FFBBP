#!/usr/bin/env python3
"""B020 dev10 independent tiny-world comparisons and measured large-slot genealogy.

The generator and exact E4/B020 references remain independently implemented.
The trial metrics and smoke tolerances do not certify finite-sample inference
accuracy, real-world group discovery or causal mechanisms.
"""
from __future__ import annotations

from dataclasses import asdict
import argparse,hashlib,json,math,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ffbbp.common import Refusal,BudgetExceeded,NumericInconclusive,digest,write_json
from ffbbp.interacting_group import demo_model
from ffbbp.interacting_group_smc import ScalableInteractingGroupModel
from ffbbp.interacting_group_smoothing import JointGHistorySmoother
from ffbbp.interacting_group_smoothing_reference import exact_forward_backward
from ffbbp.multisensor_group import ObservationOpportunity,PhysicalEpoch
from verify_e4_interacting import draw

# This is a numerical engineering (NOT empirical power) acceptance envelope.
MAX_EXACT_STATE_TV = .40
MAX_REFERENCE_BACKWARD_PARITY = 5e-11
MAX_EVENT_ERROR = .30


def state_distribution(row):
    return {(r['field'],tuple(r['site_states']),tuple(tuple(g) for g in r['groups']),tuple(r['influence_modes'])):r['probability']
            for r in row['state_posterior']}


def tv(a,b):return .5*math.fsum(abs(a.get(s,0.)-b.get(s,0.)) for s in set(a)|set(b))


def independent_overlap(cases,particles,seed):
    records=[];excluded=[];generated={'split':0,'merge':0,'overlap':0}
    next_seed=seed
    for i in range(cases):
        # The random generator produces two-epoch worlds for multiples of four
        # except specifically declared special-horizon seeds (%31==0).
        while next_seed%31==0:
            excluded.append(next_seed);next_seed+=4
        world_seed=next_seed;next_seed+=4
        model,epochs,oracle=draw(world_seed)
        if len(epochs)!=2 or model.n>3:raise Refusal('B020 dev10 independent-overlap fixture requires two epochs, <=3 slots')
        generated['split']+=int(any(x['event']=='SPLIT' for x in oracle))
        generated['merge']+=int(any(x['event']=='MERGE' for x in oracle))
        generated['overlap']+=int(any(any(k>=0 and all(v>0 for v in model.influence_options[k]) for k in x['influence_indices']) for x in oracle))
        row={'index':i,'seed':world_seed,'model_digest':model.model_digest,
             'input_digest':digest([asdict(e) for e in epochs]),'oracle_sealed_sha256':digest(oracle)}
        try:
            reference=exact_forward_backward(model,epochs,max_states=800,max_terms=600000)
            def run(mode):
                return JointGHistorySmoother(model,particles=particles,seed=world_seed+37,
                        event_boost=2.,smoothing_mode=mode,history_path_draws=0,
                        max_backward_transition_terms=600000).run(epochs)
            old=run('EXACT_OVERLAP_FFBS')['smoothing']['epochs']
            new=run('EXTENDED_CLOUD_FFBS')['smoothing']['epochs']
            parity=max(tv(state_distribution(a),state_distribution(b)) for a,b in zip(old,new))
            max_tv=max(tv(state_distribution(row_),reference['states'][t]) for t,row_ in enumerate(new))
            max_event_error=max(abs(row_['event_posterior'][event]-reference['events'][t].get(event,0.))
                for t,row_ in enumerate(new) for event in ('STAY','SPLIT','MERGE'))
            # Same source and seed, changing only the backward evaluator must
            # not introduce extra forward-source evidence or alter filter.
            row.update(max_old_vs_new_smoothed_tv=parity,max_exact_state_tv=max_tv,
                       max_event_abs_error=max_event_error,
                       status=('PASS' if parity<=MAX_REFERENCE_BACKWARD_PARITY and
                               max_tv<=MAX_EXACT_STATE_TV and max_event_error<=MAX_EVENT_ERROR
                               else 'NUMERIC_TOLERANCE_FAIL'))
        except (BudgetExceeded,NumericInconclusive,Refusal) as exc:
            row.update(status='BUDGET_OR_NUMERIC_REFUSED',reason=str(exc))
        records.append(row)
    return {'cases':cases,'particles':particles,'excluded_three_epoch_seeds':excluded,
         'generated_event_worlds':generated,'records':records,'passed':sum(r['status']=='PASS' for r in records),
         'refused':sum(r['status']=='BUDGET_OR_NUMERIC_REFUSED' for r in records),
         'failed':sum(r['status']=='NUMERIC_TOLERANCE_FAIL' for r in records),
         'maximum_smoothed_state_tv':max((r.get('max_exact_state_tv',0) for r in records),default=None),
         'maximum_backward_kernel_parity_tv':max((r.get('max_old_vs_new_smoothed_tv',0) for r in records),default=None)}


def large_slot_campaign(particles=100,seed=77):
    root=Path(__file__).resolve().parents[1]
    source=json.loads((root/'examples/e4_interacting_groups/epochs.json').read_text())
    epochs=[PhysicalEpoch.from_dict(x) for x in source]
    nextop=[]
    for op in epochs[-1].opportunities:
        data=asdict(op);data['event_id']=op.source_id+'-epoch-2'
        data['source_sha256']=hashlib.sha256(data['event_id'].encode()).hexdigest()
        data['marks']=(0,)
        nextop.append(ObservationOpportunity(**data))
    epochs.append(PhysicalEpoch(2,2.,tuple(nextop),'physical_epoch:2'))
    data=asdict(demo_model());n=12
    data.update(entity_ids=tuple('slot%02d'%i for i in range(n)),
                birth_probability=(.55,)*n,survival_probability=(.85,)*n,
                population_coupling=.02,group_motion_coupling=.04,
                nongroup_motion_coupling=-.03)
    m=ScalableInteractingGroupModel.from_dict(data)
    started=time.monotonic()
    solver=JointGHistorySmoother(m,particles=particles,seed=seed,
                    smoothing_mode='EXTENDED_CLOUD_FFBS',history_path_draws=20,
                    max_backward_transition_terms=500000,
                    max_backward_population_masks=12000000,
                    max_backward_site_assignments=16000000)
    out=solver.run(epochs)
    sm=out['smoothing'];rows=[]
    for ep in sm['epochs']:
        d=ep['diagnostics'];rows.append({'epoch':ep['epoch'],'genealogical_worlds':d['genealogical_worlds'],
                                        'backward_supported_worlds':d['backward_supported_worlds'],
                                        'genealogical_ESS':d['genealogical_effective_sample_size'],
                                        'backward_mass_outside_genealogy':d['backward_posterior_mass_outside_terminal_genealogy'],
                                        'backward_smoothed_state_effective_support':d['backward_smoothed_state_effective_support']})
    return {'slots':n,'epochs':len(epochs),'particles':particles,'seed':seed,
            'model_digest':m.model_digest,
            'status':'PASS_IN_MODEL' if all(r['backward_supported_worlds']>=r['genealogical_worlds'] for r in rows)
                                    else 'NO_DIVERSITY_UPLIFT',
            'diversity_by_epoch':rows,'normalizer_work':sm['normalizer_work'],
            'log_evidence_estimate':out['log_evidence_estimate'],
            'runtime_seconds':time.monotonic()-started,
            'exact_n_gt3_reference':False,'global_error_certificate':False}


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--cases',type=int,default=16)
    ap.add_argument('--particles',type=int,default=900)
    ap.add_argument('--seed',type=int,default=20261024)
    ap.add_argument('--no-large',action='store_true')
    ap.add_argument('--out',required=True)
    args=ap.parse_args()
    if not 1<=args.cases<=128 or not 100<=args.particles<=4000 or args.seed%4:
        raise SystemExit('declared campaign requires 1..128 cases, 100..4000 particles, seed divisible by 4')
    started=time.monotonic()
    overlap=independent_overlap(args.cases,args.particles,args.seed)
    large=None if args.no_large else large_slot_campaign()
    report={'schema':'FFBBP_B020_EXTENDED_CLOUD_GENEALOGY_REPAIR_V1',
            'software_version':'2.0.0.post2.dev10','smaller_exact_overlap':overlap,
            'large_slot_case':large,
            'completed_pass':overlap['passed']==args.cases and (large is None or large['status']=='PASS_IN_MODEL'),
            'reference_method':'SOURCE_SEPARATED_E4_EXACT_FORWARD_BACKWARD',
            'evidence_ceiling':'IN_MODEL_SOFTWARE_NUMERICAL',
            'new_cardinality_law':False,
            'new_E3_Gaussian_multi_return_joint_likelihood':False,
            'external_validation':False,'population_error_coverage':False,
            'claim':'SOFT_ONLY','elapsed_seconds':time.monotonic()-started}
    write_json(args.out,report)
    print(json.dumps({k:v for k,v in report.items() if k not in ('large_slot_case','smaller_exact_overlap')},indent=2))
    print('small-world cases',overlap['passed'],'/',overlap['cases'],'max exact-TV',overlap['maximum_smoothed_state_tv'],'max old/new-TV',overlap['maximum_backward_kernel_parity_tv'])
    if large:print('12-slot 3-epoch diversity',large['diversity_by_epoch'])
    if not report['completed_pass']:raise SystemExit(2)

if __name__=='__main__':main()
