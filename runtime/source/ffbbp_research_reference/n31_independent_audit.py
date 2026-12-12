"""Independent N31 SQLite signature/lifecycle and full N29 posterior auditor.

Does not import ffbbp.n31_governed_worker or trust N31 cached job statuses.
Public synthetic test keys are not real-world source-authentication evidence.
"""
from __future__ import annotations
import copy,hashlib,json,sqlite3,tempfile
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from ffbbp_research_reference import n30_independent_offline
from ffbbp import n29_variable_hgco as n29

PREFIX='FFBBP_N31_GOV_EVENT:'
GENESIS='FFBBP_N31_GOV_GENESIS:'
def enc(obj):return json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)
def h(raw):return hashlib.sha256(raw).hexdigest()
def dh(obj):return h(enc(obj).encode())
def sig(pub,obj,s):
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(pub)).verify(bytes.fromhex(s),enc(obj).encode())

def independent_audit(db_path,root,anchor,review_all_posteriors=True):
    """Fail closed on any asymmetric signature, ordering, obligation, or posterior mismatch."""
    db_path=Path(db_path)
    assert root['schema']=='FFBBP_N31_EXTERNAL_TRUST_ROOT_V1' and root['classification']=='PRIVATE' and root['claim']=='SOFT_ONLY'
    assert root['model_sha256']==n29.model_digest() and dh(root)==anchor['root_sha256']
    with sqlite3.connect('file:'+str(db_path.resolve())+'?mode=ro',uri=True) as db:
        base,model=db.execute('SELECT baseline_sha,model_sha FROM journal_meta WHERE id=1').fetchone()
        genesis_n30=h(('N30_GENESIS:'+base+':'+model).encode())
        genesis=h((GENESIS+dh(root)+':'+genesis_n30).encode())
        meta=db.execute('SELECT schema,root_json,root_sha,seq,head FROM n31_governance_meta WHERE id=1').fetchone()
        assert meta is not None and meta[0]=='FFBBP_N31_GOVERNED_TWO_EPOCH_SYNTHETIC_V1'
        assert meta[1]==enc(root) and meta[2]==dh(root) and meta[3]==anchor['governance_seq'] and meta[4]==anchor['governance_head']
        rows=db.execute('SELECT seq,kind,body_json,previous_head,event_sha FROM n31_governance_events ORDER BY seq').fetchall()
        source_rows={r[0]:r for r in db.execute('SELECT gen,event_id,slot,revision,action,payload_json,physical_time,previous_head,event_sha,before_case_sha,after_case_sha FROM journal_events')}
        receipt_rows={r[0]:r for r in db.execute('SELECT generation,head,case_sha,report_json,oracle_json,joint_sha,receipt_sha FROM verified_receipts')}
        assert len(rows)==meta[3]
        parent=genesis;grants={};jobs={};source_gen=set();committed={};count={'SOURCE':0,'GRANT':0,'SUBMIT':0,'CLAIM':0,'CANCEL':0,'INVALIDATE':0,'COMMIT':0}
        last_seen_source=0
        for i,(seq,kind,payload,phead,event_sha) in enumerate(rows,1):
            assert seq==i and kind in count and payload==enc(json.loads(payload)) and phead==parent
            data=json.loads(payload)
            assert event_sha==h((PREFIX+enc({'seq':seq,'kind':kind,'body':data,'previous':phead})).encode())
            if kind=='SOURCE':
                message=data['message'];reg=root['source_keys'][message['source_id']]
                sig(reg['pub'],message,data['signature'])
                gen=data['n30_generation'];assert gen==last_seen_source+1 and gen in source_rows and message['slot'] in reg['slots']
                e=source_rows[gen]
                _,eid,slot,revision,action,raw,ptime,source_prev,source_sha,prior_case,after_case=e
                assert message['schema']=='N31_SOURCE_EVENT_V1' and message['model_sha256']==model and message['slot']==slot
                assert message['event_id']==eid and message['revision']==revision and message['action']==action and message['expected_head']==source_prev and message['expected_generation']==gen-1
                assert message['physical_time']==ptime==float(100+int(slot.split(':')[1]))
                assert message['op']==(None if raw is None else json.loads(raw)) and data['n30_event_sha']==source_sha and data['case_sha256']==after_case
                source_gen.add(gen);last_seen_source=gen
            elif kind=='GRANT':
                gr=data['grant'];jid=gr['grant_id']
                sig(root['coordinator_pub'],gr,data['signature'])
                assert gr['schema']=='N31_TYPED_WORKER_GRANT_V1' and gr['role']=='POSTERIOR_REPLAY' and gr['model_sha256']==model
                assert jid not in grants and gr['expires_unix_ns']>0 and gr['cpu_budget_ns']>0 and gr['wall_budget_ns']>0 and gr['rss_budget_kib']>0
                assert len(gr['worker_pub'])==64
                # The grant's generation/source hash must actually exist in the N30 provenance chain.
                if gr['generation']==0:assert gr['head']==genesis_n30
                else:assert gr['generation'] in source_rows and gr['head']==source_rows[gr['generation']][8] and gr['case_sha256']==source_rows[gr['generation']][10]
                grants[jid]=gr
            elif kind=='SUBMIT':
                pr=data['proposal'];jid=pr['job_id'];gr=grants[jid]
                sig(gr['worker_pub'],pr,data['signature'])
                assert jid not in jobs and pr['schema']=='N31_WORKER_PROPOSAL_V1' and pr['grant_id']==jid and pr['role']=='POSTERIOR_REPLAY'
                assert all(pr[k]==gr[k] for k in ('generation','head','case_sha256'))
                jobs[jid]='PENDING'
            elif kind=='CLAIM':
                c=data['claim'];jid=c['job_id'];gr=grants[jid]
                sig(gr['worker_pub'],c,data['signature'])
                assert jobs[jid]=='PENDING' and c['schema']=='N31_WORKER_CLAIM_V1' and c['attempt']==1 and c['grant_id']==jid and c['generation']==gr['generation'] and c['head']==gr['head']
                jobs[jid]='CLAIMED'
            elif kind=='CANCEL':
                m=data['message'];sig(root['coordinator_pub'],m,data['signature']);jid=m['job_id']
                assert m['schema']=='N31_COORDINATOR_CANCEL_V1' and data['job_id']==jid and jobs[jid] in ('PENDING','CLAIMED')
                jobs[jid]='CANCELLED'
            elif kind=='INVALIDATE':
                jid=data['job_id']
                assert jobs[jid] in ('PENDING','CLAIMED') and data['new_generation'] in source_gen and data['new_generation']>grants[jid]['generation']
                jobs[jid]='STALE'
            elif kind=='COMMIT':
                w=data['worker_result'];jid=data['job_id'];gr=grants[jid]
                sig(gr['worker_pub'],w,data['worker_signature'])
                assert jobs[jid]=='CLAIMED' and w['schema']=='N31_SIGNED_WORKER_RESULT_V1' and w['claim']=='SOFT_ONLY' and w['job_id']==jid
                assert data['grant_id']==jid and data['generation']==gr['generation']==w['generation'] and data['source_head']==gr['head']==w['head']
                metrics=w['measurements']
                assert all(type(metrics[k])==int and metrics[k]>=0 for k in ('wall_ns','cpu_ns','max_rss_kib','pre_rss_kib'))
                assert metrics['wall_ns']<=gr['wall_budget_ns'] and metrics['cpu_ns']<=gr['cpu_budget_ns'] and metrics['max_rss_kib']<=gr['rss_budget_kib']
                assert len(w['prepared_sha256'])==64
                assert w['generation'] in receipt_rows and data['receipt_sha256']==receipt_rows[w['generation']][6]
                assert w['generation'] not in committed
                committed[w['generation']]=data
                jobs[jid]='COMMITTED'
            count[kind]+=1;parent=event_sha
        assert parent==anchor['governance_head']
        assert source_gen==set(source_rows)
        assert set(committed)==set(receipt_rows)
        last_gen=db.execute('SELECT gen,head FROM journal_meta WHERE id=1').fetchone()
        assert last_gen==(anchor['source_generation'],anchor['source_head'])
        assert anchor['case_sha256']==(source_rows[last_gen[0]][10] if last_gen[0] else json.loads(db.execute('SELECT baseline_json FROM journal_meta').fetchone()[0])['case_sha256'])
    full=n30_independent_offline.check_full_posterior(db_path,expected_head=anchor['source_head'])
    assert full['result']=='PASS_SCOPED_ONLY'
    past=[]
    if review_all_posteriors:
        for generation,row in sorted(receipt_rows.items()):
            with tempfile.TemporaryDirectory() as td:
                t=Path(td)/'isolated.sqlite'
                # Build a standalone historical snapshot from a SQLite backup; no N31 source imports.
                with sqlite3.connect('file:'+str(db_path.resolve())+'?mode=ro',uri=True) as source, sqlite3.connect(t) as target:
                    source.backup(target)
                    target.execute('DELETE FROM journal_events WHERE gen>?',(generation,))
                    target.execute('DELETE FROM verified_receipts WHERE generation>?',(generation,))
                    hgen=genesis_n30 if generation==0 else source_rows[generation][8]
                    target.execute('UPDATE journal_meta SET gen=?,head=? WHERE id=1',(generation,hgen))
                    target.commit()
                rr=n30_independent_offline.check_full_posterior(t,expected_head=hgen)
                assert rr['result']=='PASS_SCOPED_ONLY'
                report=json.loads(row[3]);assert abs(report['evidence_density']-rr['evidence'])<1e-12
                assert rr['entries']>0
                past.append({'generation':generation,'posterior_entries':rr['entries'],'oracle_result':rr['result'], 'evidence_deviation':abs(report['evidence_density']-rr['evidence'])})
    return {'schema':'FFBBP_N31_SEPARATELY_AUTHORED_SQLITE_AND_POSTERIOR_AUDIT_V1',
            'result':'PASS_SCOPED_ONLY','claim':'SOFT_ONLY','root_sha256':dh(root),'model_sha256':model,
            'audit_events':len(rows),'accepted_signed_sources':count['SOURCE'],'grants':count['GRANT'],
            'worker_proposals':count['SUBMIT'],'worker_claims':count['CLAIM'],
            'durable_cancellations':count['CANCEL'],'stale_fences':count['INVALIDATE'],
            'signed_verified_posterior_commits':count['COMMIT'], 'jobs':jobs,
            'external_anchor_sha256':dh(anchor),
            'latest_independent_full_joint':full,'past_independent_full_joint':past,
            'signature_authority':'PUBLIC_TEST_KEYS_ONLY_NOT_EXTERNAL_AUTHENTICATION',
            'rights_calibration_or_field_causality':'NOT_QUALIFIED'}
