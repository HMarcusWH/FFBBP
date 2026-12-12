#!/usr/bin/env python3
"""R7.2 deterministic, four-generation research journal and full offline audit."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
from ffbbp import p1p2_r72_dispatch as D
from ffbbp import p1p2_r72_transaction as J

SCHEMA='FFBBP_P1P2_R72_DEMO_OUTPUT_V1'
ROOT=Path(__file__).resolve().parent.parent


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',required=True)
    ap.add_argument('--plan',default=str(ROOT/'research_cases/R72_FOUR_GENERATION_EVENT_PLAN.json'))
    a=ap.parse_args()
    out=Path(a.out)
    if out.exists() or out.is_symlink():
        raise J.Refusal('R72_DEMO_OUTPUT_MUST_BE_NEW')
    plan=json.loads(Path(a.plan).read_text())
    if (type(plan) is not dict or plan.get('schema')!='FFBBP_P1P2_R72_SYNTHETIC_EVENT_PLAN_V1' or
        plan.get('programme_release')!=J.RELEASE or plan.get('source_class')!='SYNTHETIC_ONLY' or
        type(plan.get('events')) is not list or len(plan['events'])!=3 or
        plan.get('case')!='research_cases/R71_CASE_A_CROSS_EPOCH_FOUR_OPPORTUNITIES.json'):
        raise J.Refusal('R72_DEMO_PLAN_REFUSED')
    case=json.loads((ROOT/plan['case']).read_text())
    out.mkdir(parents=True)
    path=out/'r72_replay.sqlite'
    b=D.Broker.initialize(path,case,D.PROFILE_H)
    try:
        log=[]
        first=b.run(b.token())['native_receipt']
        log.append({'generation':0,'receipt_sha256':first['receipt_sha256'],
                    'component_count':first['component_count'],
                    'source_head':first['source_head']})
        for i,e in enumerate(plan['events'],start=1):
            tok=b.correct(b.token(),e['event_id'],e['family'],e['epoch'],e['sensor'],e['action'],e['payload'])
            before=b.inspect()['result']
            if before['status']!='SOURCE_PENDING_RECOMPUTE' or before['claim']!='ABSTAIN':
                raise J.Refusal('R72_DEMO_UNCOMMITTED_REVISION_NOT_ABSTAINING')
            result=b.run(tok)['native_receipt']
            log.append({'generation':i,'receipt_sha256':result['receipt_sha256'],
                        'component_count':result['component_count'],'source_head':result['source_head']})
        anchor=b.anchor()
        audit=b.verify(anchor)['independent_offline_review']
        if audit['fully_recomputed_snapshots']!=4 or audit['source_factor_rows']!=16:
            raise J.Refusal('R72_DEMO_OFFLINE_REPLAY_MISSING')
    finally:b.close()
    (out/'anchor.json').write_bytes(J.canonical(anchor)+b'\n')
    (out/'independent_offline_audit.json').write_bytes(J.canonical(audit)+b'\n')
    (out/'generation_ledger.json').write_bytes(J.canonical(log)+b'\n')
    summary={'schema':SCHEMA,'status':'PASS_SCOPED_R72_FOUR_GENERATION_GAUSSIAN_H_REPLAY',
             'source_class':'SYNTHETIC_ONLY','profile_id':D.PROFILE_H,
             'model_id':case['model_id'],'snapshots':len(log),
             'max_complete_components':audit['maximum_complete_posterior_components'],
             'source_factor_records':audit['source_factor_rows'],
             'independent_B_full_recomputation':True,
             'exactly_one_physical_prediction':True,
             'historical_5850_regression_not_replaced':True,
             'external_administration':False,
             'independent_science':False,'programme_release':J.RELEASE}
    (out/'summary.json').write_bytes(J.canonical(summary)+b'\n')
    contents={p.name:hashlib.sha256(p.read_bytes()).hexdigest()
              for p in sorted(out.iterdir()) if p.is_file()}
    (out/'file_sha256.json').write_bytes(J.canonical(contents)+b'\n')
    print(json.dumps(summary,indent=2,sort_keys=True))

if __name__=='__main__':main()
