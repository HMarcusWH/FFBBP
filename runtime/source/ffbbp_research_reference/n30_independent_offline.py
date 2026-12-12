"""Independent read-only source-journal replay and full joint N29 tiny-world oracle.

Does not import ffbbp.n30_durable_replay or its computation results.
SQLite file and external SHA/head identity are untrusted inputs to be checked.
"""
from __future__ import annotations
import copy,hashlib,json,math,sqlite3
from pathlib import Path
from ffbbp_research_reference import n29_independent_variable_oracle as independent
from ffbbp import n29_variable_hgco as n29

SCHEMA='FFBBP_N30_REVISION_JOURNAL_V1'
def enc(o):return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)
def h(b):return hashlib.sha256(b).hexdigest()
def shaobj(o):return h(enc(o).encode())
def rename_root(fam,e,s):return f'raw-{fam}-{e}-{s}'

def replay(db_path, expected_head=None):
    p=Path(db_path).resolve()
    with sqlite3.connect('file:'+str(p)+'?mode=ro',uri=True,timeout=10) as db:
        m=db.execute('SELECT schema,gen,head,baseline_json,baseline_sha,model_sha,source_sha FROM journal_meta WHERE id=1').fetchone()
        assert m is not None and m[0]==SCHEMA
        schema,gen,head,bline,bsha,msha,ssha=m
        assert h(bline.encode())==bsha and msha==n29.model_digest()
        case=json.loads(bline);assert enc(case)==bline
        n29.validate(case)
        current=h(('N30_GENESIS:'+bsha+':'+msha).encode());per={f'{f}:{e}:{s}':0 for f in ('H','C','O') for e in ((0,1) if f!='O' else (1,)) for s in ('A','B')}
        head_history={0:(current,case['case_sha256'])}
        rows=db.execute('SELECT gen,event_id,slot,revision,action,payload_json,physical_time,previous_head,event_sha,before_case_sha,after_case_sha FROM journal_events ORDER BY gen').fetchall()
        assert len(rows)==gen
        for i,(seq,eid,slot,rev,action,payload,clock,parent,digest,before,after) in enumerate(rows,1):
            assert seq==i and slot in per and rev==per[slot]+1 and action in ('INSERT','CORRECT','WITHDRAW') and parent==current
            fam,epoch_text,sensor=slot.split(':');epoch=int(epoch_text)
            assert clock==float(100+epoch) and before==case['case_sha256']
            event={'gen':seq,'event_id':eid,'slot':slot,'revision':rev,'action':action,'payload_json':payload,'physical_time':clock,'previous_head':parent,'before_case_sha':before,'after_case_sha':after}
            assert h(('N30_EVENT:'+enc(event)).encode())==digest
            op=json.loads(payload) if payload is not None else None
            assert (payload is None) if action=='WITHDRAW' else (payload is not None and enc(op)==payload)
            entries=case[fam][epoch] if fam!='O' else case['O']
            irow=0 if entries[0]['sensor']==sensor else 1
            assert entries[irow]['sensor']==sensor
            prior=entries[irow]['status']
            assert (action=='INSERT' and prior=='UNAVAILABLE') or (action in ('WITHDRAW','CORRECT') and prior!='UNAVAILABLE')
            if action=='WITHDRAW':
                nxt={'sensor':sensor,'status':'UNAVAILABLE','raw_origin_id':None,'reading':None} if fam=='O' else {'sensor':sensor,'status':'UNAVAILABLE','raw_origin_id':None,'event':None,'mark':None}
                if fam=='C':nxt['exposure']=0
            else:
                assert op['sensor']==sensor and op['status']!='UNAVAILABLE' and op['raw_origin_id']==rename_root(fam,epoch,sensor)
                nxt=op
            entries[irow]=copy.deepcopy(nxt)
            live_roots=set(o['raw_origin_id'] for f in ('H','C','O') for row in (case[f] if f!='O' else [case[f]]) for o in row if o['raw_origin_id'] is not None)
            case['derived_proposals']=[q for q in case['derived_proposals'] if q['raw_origin_id'] in live_roots]
            case['case_sha256']=shaobj({k:v for k,v in case.items() if k!='case_sha256'})
            n29.validate(case)
            assert case['case_sha256']==after
            current=digest;per[slot]=rev
            head_history[seq]=(current,case['case_sha256'])
        for rgen,rhead,rcase,report_json,oracle_json,joint_sha,receipt_sha in db.execute('SELECT generation,head,case_sha,report_json,oracle_json,joint_sha,receipt_sha FROM verified_receipts'):
            assert rgen in head_history and head_history[rgen]==(rhead,rcase)
            assert enc(json.loads(report_json))==report_json and enc(json.loads(oracle_json))==oracle_json
            body={'generation':rgen,'head':rhead,'case_sha':rcase,'report_json':report_json,'oracle_json':oracle_json,'joint_sha':joint_sha}
            assert shaobj(body)==receipt_sha
        assert current==head and (expected_head is None or head==expected_head)
        assert gen>=0
        r=db.execute('SELECT head,case_sha,report_json,oracle_json,joint_sha,receipt_sha FROM verified_receipts WHERE generation=?',(gen,)).fetchone()
        if r is not None:
            h2,case_sha,report_json,oracle_json,joint_sha,receipt_sha=r
            core={'generation':gen,'head':h2,'case_sha':case_sha,'report_json':report_json,'oracle_json':oracle_json,'joint_sha':joint_sha}
            assert h2==head and case_sha==case['case_sha256'] and shaobj(core)==receipt_sha
            assert enc(json.loads(report_json))==report_json and enc(json.loads(oracle_json))==oracle_json
    return case,{'generation':gen,'head':head,'case_sha256':case['case_sha256'],'receipt_sha256':None if r is None else receipt_sha}

def check_full_posterior(db_path, producer_report=None, producer_joint=None, expected_head=None):
    case,token=replay(db_path,expected_head)
    ev,joint,op=independent.exhaustive(case)
    assert math.isfinite(ev) and ev>0 and abs(math.fsum(joint.values())-1)<1e-12
    summary={'schema':'FFBBP_N30_INDEPENDENT_OFFLINE_FULL_JOINT_REPLAY_V1',
        'generation':token['generation'],'head':token['head'],'case_sha256':token['case_sha256'],
        'entries':len(joint),'evidence':ev,'external_source_calibrated':False,
        'claim':'SOFT_ONLY','result':'PASS_SCOPED_ONLY'}
    if producer_report is not None:
        assert producer_joint is not None and set(producer_joint)==set(joint)
        summary['max_joint_coordinate_difference']=max(abs(joint[k]-producer_joint[k]) for k in joint)
        summary['evidence_difference']=abs(ev-producer_report['evidence_density'])
        assert summary['max_joint_coordinate_difference']<1e-12 and summary['evidence_difference']<1e-12
        checked=independent.review(case,producer_report,producer_joint)
        summary['projection_oracle_result']=checked['result']
    return summary
