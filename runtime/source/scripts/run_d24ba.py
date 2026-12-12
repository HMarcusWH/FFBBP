#!/usr/bin/env python3
"""Produce frozen D24BA common-law/worker/revision witness. Synthetic only."""
from __future__ import annotations
import sys,json,tempfile
from itertools import product
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ffbbp.d24ba_native_joint import native_case,calculate,CLAIM,MODEL_DIGEST,stable
from ffbbp.d24ba_isolated_ports import run
from ffbbp.d24ba_revisioned_native import NativePosteriorOwner,issue
from tools.verify_d24ba_independent import review

MODES=('ACTIVE','SCHEDULED_MISSING','UNAVAILABLE')
SCENARIOS=[('HG_'+h+'_C_'+c+'_O_'+o,(h,c,o)) for h,c,o in product(MODES,repeat=3)]


def generate():
    scenarios=[]
    for name,modes in SCENARIOS:
        b={f:native_case(f,m) for f,m in zip(('HG','C','O'),modes)}
        prod=calculate(b).report
        independent=review(b,prod)
        scenarios.append({'id':name,'modes':dict(zip(('HG','C','O'),modes)),
            'bundle':b,'producer':prod,'independent':independent})
    src={f:native_case(f,'ACTIVE') for f in ('HG','C','O')}
    worker={f:run(f,src[f]) for f in ('C','O')}
    wprod=calculate(src,worker_proposals=worker).report
    review(src,wprod)
    with tempfile.TemporaryDirectory() as d:
        o=NativePosteriorOwner(Path(d)/'reference.db')
        events=[];modes={}
        for kind,rev,mode in [('HG',1,'ACTIVE'),('C',1,'ACTIVE'),('O',1,'ACTIVE'),
                              ('O',2,'UNAVAILABLE'),('C',2,'SCHEDULED_MISSING'),('HG',2,'UNAVAILABLE')]:
            before=o.verify()['generation']
            source_event=issue(kind,rev,mode)
            r=o.commit(source_event,expected_generation=before)
            modes[kind]=mode
            event={'family':kind,'revision':rev,'status':mode,'generation':r['generation'],
                   'event_record':source_event.record(),
                   'journal_tip':r['journal_tip'],'owner_status':r['snapshot']['status'],
                   'snapshot':r['snapshot']}
            if set(modes)=={'HG','C','O'}:
                b={f:native_case(f,modes[f]) for f in ('HG','C','O')}
                event['independent']=review(b,r['snapshot']['result'])
                event['active_family_cases']=b
            events.append(event)
        recovered=NativePosteriorOwner(o.path).verify()
    return {'schema':'FFBBP_D24BA_FROZEN_WITNESS_ENVELOPE_V1',
        'date':'2026-10-25','claim':CLAIM,'model_digest':MODEL_DIGEST,
        'parent_B017_C06_C08_count_TV_unchanged':[.2113272527931061,.4589924293556655],
        'scenarios':scenarios,'worker_proposal_bridge':{'source_case':src,
            'workers':worker,'producer_with_workers':wprod,
            'independent_against_workers':review(src,wprod)},
        'revisioned_events':events,'owner_cold_restart':recovered,
        'no_external_calibration_or_authentication':True,
        'no_full_68_task_acceptance':True,
        'not_general_PMBM_or_science':True,
        'worker_process_not_security_sandbox':True}

if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('usage: run_d24ba.py path/to/witness.json')
    p=Path(sys.argv[1]);p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(generate(),sort_keys=True,indent=2,allow_nan=False)+'\n')
    print(f'GENERATED_D24BA_SYNTHETIC_27_SCENARIOS_6_REVISIONS {p} {p.stat().st_size} bytes')
