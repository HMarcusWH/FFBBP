#!/usr/bin/env python3
"""Deterministic five-generation, seven-root H/G/C/O journal reproduction."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
from ffbbp import p1p2_r81_dispatch as D
from ffbbp import p1p2_r81_transaction as T

SCHEMA='FFBBP_R81_FIVE_GENERATION_DEMONSTRATION_V1'

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(out):
    out=Path(out)
    if out.exists():
        if any(out.iterdir()):raise ValueError('R81_DEMO_OUTPUT_NOT_EMPTY')
    out.mkdir(parents=True,exist_ok=True)
    root=Path(__file__).resolve().parent.parent
    plan=json.loads((root/'research_cases/R81_FIVE_GENERATION_SYNTHETIC_SOURCE_PLAN.json').read_text())
    case=json.loads((root/'research_cases'/plan['baseline_fixture']).read_text())
    db=out/'r81_fifth_profile.sqlite'
    op=D.Broker.initialize(db,case,T.PROFILE_ID)
    checks=[]
    try:
        for generation in range(len(plan['events'])+1):
            tok=op.token()
            assert tok['source_generation']==generation and tok['claim']=='ABSTAIN'
            receipt=op.run(tok)
            snap=op.inspect(generation)['result']
            assert snap['posterior']['journal_functional_schema']=='FFBBP_R81_FULL_POISSON_TILTED_GAUSSIAN_ORIGIN_DENSITY_V1'
            assert snap['posterior']['unconditional_gaussian_posterior_claim'] is False
            checks.append({'generation':generation,'component_count':snap['posterior_component_count'],
                           'receipt_sha256':receipt['native_receipt']['receipt_sha256'],
                           'source_head':op.token()['source_head'],
                           'log_evidence_density':snap['posterior']['log_evidence_density']})
            if generation<len(plan['events']):
                e=plan['events'][generation]
                slot=e['slot']
                op.correct(op.token(),e['event_id'],slot[-1] if slot[-1] in 'GCO' else 'H',
                           int(slot[1]),slot[-1] if slot[-1] in 'GCO' else slot[-2:],
                           e['action'],e['payload'])
                assert op.status()['claim']=='ABSTAIN'
        anchor=op.anchor()
        review=op.verify(anchor)['independent_offline_review']
    finally:op.close()
    assert review['full_functional_snapshots_recomputed']==len(checks)
    def write(name,obj):
        (out/name).write_bytes(T.canonical(obj)+b'\n')
    write('generation_ledger.json',checks)
    write('native_anchor.json',anchor)
    write('independent_offline_review.json',review)
    output={'schema':SCHEMA,'profile_id':T.PROFILE_ID,'generations':len(checks),
            'source_factor_records':7*len(checks),
            'component_counts':[v['component_count'] for v in checks],
            'review_status':review['status'],'journal_sha256':sha(db),
            'offline_sha256':sha(out/'independent_offline_review.json'),
            'release':'DENY_FULL_RELEASE','external_scientific_qualification':False}
    write('summary.json',output)
    return output

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--out',required=True)
    print(json.dumps(run(p.parse_args().out),indent=2,sort_keys=True))
