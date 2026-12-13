"""Independent public-ledger, signed-checkpoint and N31 journal reviewer.
No import of ffbbp.n32_trust_boundary or ffbbp.n32_os_worker.
"""
from __future__ import annotations
import hashlib,json,sqlite3
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from ffbbp_research_reference.n31_independent_audit import independent_audit

def canon(o):return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def h(b):return hashlib.sha256(b).hexdigest()
def dig(o):return h(canon(o))
def signature(pub,body,sig):Ed25519PublicKey.from_public_bytes(bytes.fromhex(pub)).verify(bytes.fromhex(sig),canon(body))

def review(public_ledger,admissions,journals,checkpoint_bytes,external_pin,worker_receipt,handoff):
    assert public_ledger['classification']=='PRIVATE' and public_ledger['claim']=='SOFT_ONLY'
    pub=public_ledger['root_pub'];initial=public_ledger['initial'];events=public_ledger['events']
    head=dig({'schema':'FFBBP_N32_LOCAL_BOUNDARY_V1','root_pub':pub,'initial':initial})
    state={name:{'pub':v['pub'],'epoch':1,'slots':v['slots'],'revoked':False} for name,v in initial.items()}
    versions={head:json.loads(json.dumps(state))}
    for i,event in enumerate(events,1):
        body=event['message'];signature(pub,body,event['signature'])
        assert body['seq']==i and body['previous']==head and body['claim']=='SOFT_ONLY'
        src=state[body['source_id']]
        assert body['old_pub']==src['pub'] and body['next_epoch']==src['epoch']+(body['action']=='ROTATE')
        if body['action']=='ROTATE':
            assert body['new_pub']!=src['pub'] and len(body['new_pub'])==64
            src.update(pub=body['new_pub'],epoch=body['next_epoch'],revoked=False)
        else:
            assert body['action']=='REVOKE' and body['new_pub'] is None
            src['revoked']=True
        head=h(b'N32_AUTHORITY_EVENT:'+canon({'message':body,'signature':event['signature'],'previous':head}))
        versions[head]=json.loads(json.dumps(state))
    assert head==public_ledger['current_head'] and len(events)==public_ledger['current_seq']
    assert len(admissions)==2
    for a in admissions:
        body=a['message'];state_at=versions[body['registry_head']][body['source_id']]
        signature(state_at['pub'],body,a['signature'])
        assert body['epoch']==state_at['epoch'] and not state_at['revoked']
        assert body['rights']=='SYNTHETIC_ONLY' and body['claim']=='SOFT_ONLY'
        assert body['n31_source']['slot'] in state_at['slots']
        assert body['n31_source']['source_id']==body['source_id']
    results=[]
    for item in journals:
        r=independent_audit(Path(item['path']),item['trust_root'],item['anchor'],review_all_posteriors=True)
        assert r['result']=='PASS_SCOPED_ONLY'
        results.append({'epoch':item['epoch'],'reviewed_governance_events':r['audit_events'],
             'verified_posterior_commits':r['signed_verified_posterior_commits'],
             'reviewed_joint_entries':sum(x['posterior_entries'] for x in r['past_independent_full_joint'])})
    assert len(checkpoint_bytes)==2
    assert external_pin==h(checkpoint_bytes[-1])
    for index,(b,item) in enumerate(zip(checkpoint_bytes,journals)):
        entry=json.loads(b);m=entry['message']
        signature(pub,m,entry['signature'])
        assert m['seq']==index
        assert m['previous_digest']==(None if index==0 else h(checkpoint_bytes[index-1]))
        assert m['root_pub']==pub and m['n31_anchor']==item['anchor']
        assert m['registry_head']==(list(versions)[0] if index==0 else list(versions)[1])
    hm=handoff['message']
    signature(pub,hm,handoff['signature'])
    assert hm['schema']=='N32_EXPLICIT_N31_KEY_EPOCH_HANDOFF_V1' and hm['claim']=='SOFT_ONLY'
    assert hm['prior_anchor']==journals[0]['anchor'] and hm['prior_root_sha256']==dig(journals[0]['trust_root'])
    assert hm['next_root_sha256']==dig(journals[1]['trust_root'])
    assert hm['registry_head']==list(versions)[1]
    with sqlite3.connect('file:'+str(Path(journals[1]['path']).resolve())+'?mode=ro',uri=True) as db:
        baseline=json.loads(db.execute('SELECT baseline_json FROM journal_meta WHERE id=1').fetchone()[0])
    assert baseline['case_sha256']==hm['transported_case_sha256']==journals[0]['anchor']['case_sha256']
    assert worker_receipt['measurement_source']=='PARENT_WAIT4_KERNEL_NOT_WORKER_SELF_REPORT'
    assert worker_receipt['uid']!=0 and worker_receipt['returncode']==0 and not worker_receipt['timed_out']
    return {'schema':'N32_INDEPENDENT_SECURITY_SOURCE_REVIEW_V1','result':'PASS_SCOPED_ONLY',
        'classification':'PRIVATE','claim':'SOFT_ONLY','key_policy_events':len(events),'admissions':len(admissions),'signed_case_continuity_handoff':True,
        'checkpoint_sha256':external_pin,'journal_reviews':results,'worker_kernel_wait4_checked':True,
        'private_keys_in_source_artifact':False,'external_real_source_authenticated':False,
        'off_host_cryptographic_custody_established':False,'OS_security_scope':'LINUX_UID_RLIMIT_NO_NEW_PRIVS_ONLY',
        'original_B017_or_real_causal_science_qualified':False}
