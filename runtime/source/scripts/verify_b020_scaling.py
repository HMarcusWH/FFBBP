#!/usr/bin/env python3
"""B020 fixed Bernoulli-slot genealogy/degeneracy measurements.

Execution on 4/6/8/12 slots is NOT an exact-n>3 reference or a measured
population sensitivity claim. Logs ancestor collapse and retained soft output.
"""
from __future__ import annotations
import argparse,json,sys,time,math
from pathlib import Path
from dataclasses import asdict
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ffbbp.common import write_json,Refusal,BudgetExceeded,NumericInconclusive
from ffbbp.interacting_group_smc import ScalableInteractingGroupModel
from ffbbp.interacting_group_smoothing import JointGHistorySmoother
from ffbbp.multisensor_group import PhysicalEpoch


def benchmark(particles=800,seed=1701):
    root=Path(__file__).resolve().parents[1]
    model=json.loads((root/'examples/b019_eight_slot/model.json').read_text())
    es=[PhysicalEpoch.from_dict(x) for x in json.loads((root/'examples/e4_interacting_groups/epochs.json').read_text())]
    records=[]
    for n in (4,6,8,12):
        settings={**model,'entity_ids':tuple('slot%02d'%i for i in range(n)),
                   'birth_probability':(.47,)*n,'survival_probability':(.79,)*n}
        m=ScalableInteractingGroupModel.from_dict(settings)
        started=time.monotonic()
        solver=JointGHistorySmoother(m,particles=particles,seed=seed+n,
                 event_boost=2.,max_total_draws=1000000)
        try:
            result=solver.run(es)
            sm=result['smoothing']
            ancestral_ess=[x['diagnostics']['ancestral_effective_sample_size'] for x in sm['epochs']]
            initial_unique=sm['epochs'][0]['diagnostics']['unique_ancestors']
            row={'slots':n,'status':'PASS_IN_MODEL','particles':particles,
                 'min_filter_ESS':min(x['ess'] for x in solver.trace),
                 'ancestral_ESS_by_epoch':ancestral_ess,
                 'unique_ancestors_first_epoch':initial_unique,
                 'full_joint_sampled_path_support':sm['total_joint_path_support'],
                 'unreported_top20_joint_path_mass':sm['unreported_joint_path_mass'],
                 'log_evidence_estimate':result['log_evidence_estimate'],
                 'effective_group_event_epoch1':sm['epochs'][-1]['event_posterior'],
                 'posterior_exact':False,'exact_reference_for_n_gt3':False}
        except (Refusal,BudgetExceeded,NumericInconclusive) as e:
            row={'slots':n,'status':'REFUSED','reason':str(e),'particles':particles}
        row['seconds']=time.monotonic()-started
        records.append(row)
    return {'schema':'B020_LARGE_FIXED_SLOT_ANCESTRAL_HISTORY_DIAGNOSTICS_V1',
        'slots_requested':[4,6,8,12],'records':records,
        'completed':sum(z['status']=='PASS_IN_MODEL' for z in records),
        'refused':sum(z['status']=='REFUSED' for z in records),
        'all_completed':all(z['status']=='PASS_IN_MODEL' for z in records),
        'no_exact_reference_n_gt3':True,'error_bounds_certified':False,
        'accuracy_not_measured':True,'scientific_claim':'SOFT_ONLY'}


def main():
    p=argparse.ArgumentParser();p.add_argument('--particles',type=int,default=800)
    p.add_argument('--seed',type=int,default=1701);p.add_argument('--out',required=True)
    args=p.parse_args()
    if not 100<=args.particles<=15000:raise SystemExit('invalid declared particle count')
    x=benchmark(args.particles,args.seed)
    write_json(args.out,x)
    print(json.dumps({k:v for k,v in x.items() if k!='records'},indent=2))
    for row in x['records']:
        print(json.dumps(row))
    if not x['all_completed']:raise SystemExit(2)

if __name__=='__main__':main()
