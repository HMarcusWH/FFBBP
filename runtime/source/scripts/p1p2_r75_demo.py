#!/usr/bin/env python3
"""Deterministic four-generation R7.5 continuous-field journal + independent offline replay.

Private, synthetic, soft-only. No external custody or science admission.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
from ffbbp import p1p2_r75_dispatch as D
from ffbbp import p1p2_r75_transaction as J

ROOT=Path(__file__).resolve().parent.parent
SCHEMA='FFBBP_P1P2_R75_FOUR_GENERATION_OUTPUT_V1'


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--out',required=True)
    ap.add_argument('--plan',default=str(ROOT/'research_cases/R75_FOUR_GENERATION_CONTINUOUS_FIELD_PLAN.json'))
    args=ap.parse_args()
    target=Path(args.out)
    if target.exists() or target.is_symlink():
        raise J.Refusal('R75_DEMO_OUTPUT_MUST_BE_NEW')
    plan=json.loads(Path(args.plan).read_text())
    if (type(plan) is not dict or set(plan)!={'schema','source_class','programme_release','case','events'}
        or plan['schema']!='FFBBP_P1P2_R75_FOUR_GENERATION_SYNTHETIC_PLAN_V1'
        or plan['programme_release']!=J.RELEASE or plan['source_class']!='SYNTHETIC_ONLY'
        or plan['case']!='research_cases/R74_CASE_A_CROSS_EPOCH_FOUR_OPPORTUNITIES.json'
        or type(plan['events']) is not list or len(plan['events'])!=3):
        raise J.Refusal('R75_DEMO_PLAN_REFUSAL')
    case=json.loads((ROOT/plan['case']).read_text())
    target.mkdir(parents=True)
    journal=target/'r75_continuous_field_replay.sqlite'
    broker=D.Broker.initialize(journal,case,D.PROFILE_H)
    try:
        results=[]
        first=broker.run(broker.token())['native_receipt']
        results.append({'generation':0,'receipt_sha256':first['receipt_sha256'],
                        'component_count':first['component_count'],'source_head':first['source_head']})
        for i,e in enumerate(plan['events'],1):
            if type(e) is not dict or set(e)!={'event_id','family','epoch','sensor','action','payload'}:
                raise J.Refusal('R75_DEMO_EVENT_FIELDS')
            token=broker.correct(broker.token(),e['event_id'],e['family'],e['epoch'],e['sensor'],e['action'],e['payload'])
            pending=broker.inspect()['result']
            if pending['status']!='SOURCE_PENDING_RECOMPUTE' or pending['claim']!='ABSTAIN':
                raise J.Refusal('R75_DEMO_PENDING_MUST_ABSTAIN')
            entry=broker.run(token)['native_receipt']
            results.append({'generation':i,'receipt_sha256':entry['receipt_sha256'],
                            'component_count':entry['component_count'],'source_head':entry['source_head']})
        anchor=broker.anchor()
        review=broker.verify(anchor)['independent_offline_review']
        if (review['fully_recomputed_snapshots']!=4 or review['source_factor_rows']!=16 or
            [q['component_count'] for q in results]!=[842,842,172,172]):
            raise J.Refusal('R75_DEMO_INDEPENDENT_FULL_REPLAY_MISMATCH')
    finally:broker.close()
    (target/'anchor.json').write_bytes(J.canonical(anchor)+b'\n')
    (target/'independent_offline_audit.json').write_bytes(J.canonical(review)+b'\n')
    (target/'generation_ledger.json').write_bytes(J.canonical(results)+b'\n')
    summary={'schema':SCHEMA,'status':'PASS_SCOPED_R75_FOUR_GENERATION_CONTINUOUS_FIELD_CORRELATED_H_REPLAY',
             'source_class':'SYNTHETIC_ONLY','profile_id':D.PROFILE_H,
             'model_id':case['model_id'],'snapshots':4,'component_counts':[q['component_count'] for q in results],
             'source_factor_records':review['source_factor_rows'],
             'maximum_complete_components':review['maximum_complete_posterior_components'],
             'independent_B_full_recomputation':True,
             'continuous_field_posterior_full_covariance_checked':True,
             'physical_epoch_transition_count':1,'full_release':False,
             'external_administration':False,'independent_science':False,
             'programme_release':J.RELEASE}
    (target/'summary.json').write_bytes(J.canonical(summary)+b'\n')
    names={p.name:sha256(p.read_bytes()).hexdigest() for p in sorted(target.iterdir()) if p.is_file()}
    (target/'file_sha256.json').write_bytes(J.canonical(names)+b'\n')
    print(json.dumps(summary,sort_keys=True,indent=2))

if __name__=='__main__':main()
