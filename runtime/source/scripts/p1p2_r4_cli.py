#!/usr/bin/env python3
"""Local private synthetic P1/P2-R4 calibration reference transaction command-line interface.

Not an authenticated service, real-source acquisition agent or deployment API.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
from pathlib import Path
import sys
from ffbbp import p1p2_r4_transaction as tx
from ffbbp_research_reference import p1p2_r4_offline as offline

def write_json(p,record):
    Path(p).write_text(json.dumps(record,indent=2,sort_keys=True,allow_nan=False)+'\n')

def execute(args):
    if args.action=='demo':
        out=Path(args.out)
        if out.exists():raise tx.Refusal('OUTPUT_EXISTS')
        out.mkdir(parents=True)
        case=json.loads(Path(args.case).read_text())
        db=out/'synthetic_joint.sqlite'
        t=tx.Transaction.initialize(db,case)
        try:
            events=[]
            before=t.inspect();assert before['claim']=='ABSTAIN'
            a=t.run(t.snapshot()[1]);events.append({'step':'initial_inference','receipt':a,'status':t.inspect()['status']})
            c1=copy.deepcopy(case['H'][1][0]);c1['mark']=-.20
            token=t.correct('CORRECT_H_E1_A_MARK_V1','H',1,'A','CORRECT',c1,t.snapshot()[1])
            assert t.inspect()['status']=='SOURCE_REVISION_UNVERIFIED'
            assert t.inspect(0)['status']=='SUPERSEDED_NOT_CURRENT'
            events.append({'step':'correct_H_epoch1_A','new_source_token':token,'status_before_recompute':t.inspect()['status']})
            r=t.run(token);events.append({'step':'corrected_inference','receipt':r,'status':t.inspect()['status']})
            token=t.correct('WITHDRAW_C_E0_A_V1','C',0,'A','WITHDRAW',None,t.snapshot()[1])
            events.append({'step':'withdraw_C_epoch0_A','new_source_token':token,'status_before_recompute':t.inspect()['status']})
            r=t.run(token);events.append({'step':'withdrawn_inference','receipt':r,'status':t.inspect()['status']})
            token=t.correct('RETURN_C_E0_A_V1','C',0,'A','RETURN',copy.deepcopy(case['C'][0][0]),t.snapshot()[1])
            events.append({'step':'return_C_epoch0_A','new_source_token':token,'status_before_recompute':t.inspect()['status']})
            r=t.run(token);events.append({'step':'returned_inference','receipt':r,'status':t.inspect()['status']})
            anchor=t.anchor()
            write_json(out/'EXTERNAL_LOCAL_ANCHOR.json',anchor)
            write_json(out/'OPERATOR_JOURNEY.json',{'schema':'FFBBP_P1P2_R4_OPERATOR_JOURNEY_V1','events':events,
                         'capability':'TWO_EPOCH_HGCO_SHARED_HO_CALIBRATION_SYNTHETIC_LOCAL_ONLY','full_programme_release':'DENY_FULL_RELEASE'})
        finally:t.close()
        review=offline.verify_database(db,expected_anchor=anchor)
        write_json(out/'INDEPENDENT_OFFLINE_REVIEW.json',review)
        record={'schema':'FFBBP_P1P2_R4_DEMO_RESULT_V1','status':review['status'],
                'source_revisions':review['source_generation'],'posterior_snapshots':review['full_discrete_joint_snapshots_independently_recomputed'],
                'latest_head':review['source_head'],'latest_receipt_sha256':anchor['current_receipt_sha256'],
                'database_sha256':hashlib.sha256(db.read_bytes()).hexdigest(),
                'scientific_scope':'SOFT_ONLY_SYNTHETIC_REFERENCE',
                'independent_custody':'NOT_ESTABLISHED',
                'programme_release':'DENY_FULL_RELEASE'}
        write_json(out/'DEMO_RESULT.json',record)
        return record
    if args.action=='init':
        case=json.loads(Path(args.case).read_text())
        t=tx.Transaction.initialize(args.db,case)
        try:return t.anchor()
        finally:t.close()
    if args.action=='verify':
        return offline.verify_database(args.db,json.loads(Path(args.anchor).read_text()) if args.anchor else None)
    t=tx.Transaction(args.db)
    try:
        if args.action=='status':
            return {'source':t.snapshot()[1],'current_result':t.inspect(),'anchor':t.anchor()}
        if args.action=='inspect':return t.inspect(args.source_generation)
        if args.action=='run':
            tok=t.snapshot()[1]
            if tok['source_head']!=args.expected_head:raise tx.Stale('STALE_EXPECTED_HEAD')
            return t.run(tok)
        if args.action=='correct':
            tok=t.snapshot()[1]
            if tok['source_head']!=args.expected_head:raise tx.Stale('STALE_EXPECTED_HEAD')
            replacement=json.loads(Path(args.payload_json).read_text()) if args.payload_json else None
            return t.correct(args.event_id,args.family,args.epoch,args.sensor,args.mode,replacement,tok)
        raise tx.Refusal('UNKNOWN_ACTION')
    finally:t.close()

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='action',required=True)
    a=sub.add_parser('demo');a.add_argument('--case',required=True);a.add_argument('--out',required=True)
    a=sub.add_parser('init');a.add_argument('--case',required=True);a.add_argument('--db',required=True)
    a=sub.add_parser('verify');a.add_argument('--db',required=True);a.add_argument('--anchor')
    for command in ('status','inspect','run','correct'):
        a=sub.add_parser(command);a.add_argument('--db',required=True)
        if command in ('run','correct'):a.add_argument('--expected-head',required=True)
        if command=='inspect':a.add_argument('--source-generation',type=int)
        if command=='correct':
            a.add_argument('--event-id',required=True)
            a.add_argument('--family',required=True,choices=['H','C','O'])
            a.add_argument('--epoch',type=int,required=True);a.add_argument('--sensor',required=True,choices=['A','B'])
            a.add_argument('--mode',required=True,choices=['CORRECT','WITHDRAW','RETURN'])
            a.add_argument('--payload-json')
    args=p.parse_args(argv)
    try:
        print(json.dumps(execute(args),indent=2,sort_keys=True,allow_nan=False))
    except Exception as e:
        print('REFUSED:',type(e).__name__+': '+str(e),file=sys.stderr)
        return 2
    return 0

if __name__=='__main__':sys.exit(main())
