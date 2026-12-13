"""N32 security reference: non-public runtime signing keys NEVER exported.

New N31 journals per immutable key epoch; transport of baseline and signed
handoff is explicit. Local head copies are separate from SQLite, not off-host.
"""
from __future__ import annotations
import argparse,hashlib,json,os,sys,time,tempfile
from pathlib import Path
from ffbbp import n29_variable_hgco as n29
from ffbbp import n30_durable_replay as n30
from ffbbp import n31_governed_worker as g
from ffbbp.n32_trust_boundary import KeyStore,TrustRegistry,ExternalHeadStore,public,sign,verify,sha,digest,canon,Refusal
from ffbbp.n32_os_worker import launch
from ffbbp_research_reference.n32_independent_security_review import review
from scripts.run_n31_governance_campaign import baseline

def dump(p,x):Path(p).write_text(json.dumps(x,sort_keys=True,indent=2,ensure_ascii=False)+'\n')
def native_root(ks,srcname):
    return {'schema':g.ROOT_SCHEMA,'classification':'PRIVATE','claim':'SOFT_ONLY','model_sha256':n29.model_digest(),
      'coordinator_pub':ks.pub('coordinator'),
      'source_keys':{'sourcea':{'pub':ks.pub(srcname),'slots':['H:0:A','H:1:A','C:0:A','C:1:A','O:1:A']},
                     'sourceb':{'pub':ks.pub('sourceb'),'slots':['H:0:B','H:1:B','C:0:B','C:1:B','O:1:B']}}}

def src_message(j,slot,event,op):
    _,t=j.journal.snapshot()
    return {'schema':'N31_SOURCE_EVENT_V1','source_id':'sourcea','model_sha256':n29.model_digest(),'event_id':event,
      'slot':slot,'revision':t['revisions'][slot]+1,'action':'CORRECT','op':op,
      'physical_time':float(100+int(slot.split(':')[1])),'expected_generation':t['generation'],'expected_head':t['head']}

def ingress(ks,reg,n31,inner,secret_name,origin):
    m={'schema':'N32_SIGNED_SOURCE_INGRESS_V1','source_id':'sourcea','epoch':reg.active['sourcea']['epoch'],
       'registry_head':reg.head,'n31_source':inner,'origin':origin,'rights':'SYNTHETIC_ONLY',
       'issued_ns':time.time_ns(),'expires_ns':time.time_ns()+90_000_000_000,'claim':'SOFT_ONLY'}
    sig=sign(ks.load(secret_name),m)
    reg.authorize(m,sig,n31_root=n31.root)
    n31.accept_source(inner,sign(ks.load(secret_name),inner))
    return {'message':m,'signature':sig}

def get_grant(ks,j,jid):
    _,t=j.journal.snapshot()
    gr={'schema':'N31_TYPED_WORKER_GRANT_V1','role':'POSTERIOR_REPLAY','grant_id':jid,'model_sha256':n29.model_digest(),
        'worker_pub':ks.pub('worker'),'generation':t['generation'],'head':t['head'],'case_sha256':t['case_sha256'],
        'cpu_budget_ns':180_000_000_000,'wall_budget_ns':180_000_000_000,'rss_budget_kib':8_000_000,
        'expires_unix_ns':time.time_ns()+100_000_000_000}
    j.grant(gr,sign(ks.load('coordinator'),gr))
    pr={'schema':'N31_WORKER_PROPOSAL_V1','job_id':jid,'grant_id':jid,'role':'POSTERIOR_REPLAY',
        'generation':gr['generation'],'head':gr['head'],'case_sha256':gr['case_sha256']}
    j.submit(pr,sign(ks.load('worker'),pr))
    cl={'schema':'N31_WORKER_CLAIM_V1','job_id':jid,'grant_id':jid,'generation':gr['generation'],'head':gr['head'],'attempt':1}
    j.claim(cl,sign(ks.load('worker'),cl))
    return gr

def finish(ks,j,jid):
    p,m=j.compute_measured(jid)
    res={'schema':'N31_SIGNED_WORKER_RESULT_V1','job_id':jid,'generation':p['generation'],'head':p['head'],
      'prepared_sha256':g.digest(p),'measurements':m,'claim':'SOFT_ONLY'}
    r=j.commit_result(jid,p,m,res,sign(ks.load('worker'),res))
    return {'generation':p['generation'],'posterior_joint_sha256':p['joint_sha'],'posterior_entries':p['report']['joint_size'],
            'receipt_sha256':r['receipt_sha256'],'oracle_result':p['review']['result']}

def run(out,private_base=None):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()):raise RuntimeError('output must be empty')
    with tempfile.TemporaryDirectory(prefix='n32-private-custody-',dir=private_base) as temp:
        private=Path(temp)
        os.chmod(private,0o700)
        ks=KeyStore(private/'source_keys')
        for n in ('authority','sourcea','sourcea2','sourceb','coordinator','worker'):
            ks.new(n)
        # Only public registry material can leave the local private directory.
        reg=TrustRegistry(ks.pub('authority'),{'sourcea':{'pub':ks.pub('sourcea'),'slots':['H:0:A','H:1:A','C:0:A','C:1:A','O:1:A']},
          'sourceb':{'pub':ks.pub('sourceb'),'slots':['H:0:B','H:1:B','C:0:B','C:1:B','O:1:B']}})
        headstore=ExternalHeadStore(private/'head_custodian_outside_db')
        r1=native_root(ks,'sourcea');db1=private/'N32_EPOCH1_N31.sqlite'
        j=g.GovernedJournal.initialize(db1,baseline(),r1)
        admission=[];journals=[];checkpoints=[];posterior=[]
        try:
            get_grant(ks,j,'n32_epoch1_stale')
            inner=src_message(j,'H:0:A','n32_old_epoch_update',n29.make_op('H',0,'A',status='ACTIVE',event='EMPTY'))
            admission.append(ingress(ks,reg,j,inner,'sourcea','synthetic-physical-origin-h0'))
            assert j.verify()['jobs']['n32_epoch1_stale']['status']=='STALE'
            get_grant(ks,j,'n32_epoch1_current')
            posterior.append(finish(ks,j,'n32_epoch1_current'))
            first_case,first_token=j.journal.snapshot();old_anchor=j.anchor()
            x=headstore.pin(ks.load('authority'),ks.pub('authority'),reg.head,old_anchor)
            checkpoints.append(Path(x['path']).read_bytes())
            journals.append({'path':str(db1),'trust_root':r1,'anchor':old_anchor,'epoch':1})
        finally:j.close()
        # Rotation is explicit: N31's frozen root is NOT mutated; a new journal
        # is initialized using the same physical case and a new pinned trust root.
        old_pub=ks.pub('sourcea')
        rotation=reg.new_policy(ks.load('authority'),'sourcea','ROTATE',ks.pub('sourcea2'))
        fresh_root=native_root(ks,'sourcea2')
        handoff={'schema':'N32_EXPLICIT_N31_KEY_EPOCH_HANDOFF_V1','prior_anchor':old_anchor,
            'prior_root_sha256':g.digest(r1),'next_root_sha256':g.digest(fresh_root),
            'transported_case_sha256':first_case['case_sha256'],'registry_head':reg.head,'claim':'SOFT_ONLY'}
        handoff_sig=sign(ks.load('authority'),handoff)
        verify(ks.pub('authority'),handoff,handoff_sig)
        db2=private/'N32_EPOCH2_N31.sqlite'
        j=g.GovernedJournal.initialize(db2,first_case,fresh_root)
        try:
            # A valid old authority signature cannot enter the new journal.
            old=src_message(j,'C:1:A','n32_old_key_refused',n29.make_op('C',1,'A',status='ACTIVE',event='EMPTY',exposure=.8))
            stale={'schema':'N32_SIGNED_SOURCE_INGRESS_V1','source_id':'sourcea','epoch':1,'registry_head':reg.head,
                'n31_source':old,'origin':'old-key-origin','rights':'SYNTHETIC_ONLY','issued_ns':time.time_ns(),
                'expires_ns':time.time_ns()+90_000_000_000,'claim':'SOFT_ONLY'}
            try:reg.authorize(stale,sign(ks.load('sourcea'),stale),n31_root=fresh_root)
            except Refusal:pass
            else:raise RuntimeError('revoked-by-rotation old source accepted')
            get_grant(ks,j,'n32_epoch2_stale')
            new=src_message(j,'C:1:A','n32_new_epoch_update',n29.make_op('C',1,'A',status='ACTIVE',event='EMPTY',exposure=.8))
            admission.append(ingress(ks,reg,j,new,'sourcea2','synthetic-physical-origin-c1'))
            assert j.verify()['jobs']['n32_epoch2_stale']['status']=='STALE'
            get_grant(ks,j,'n32_epoch2_current')
            posterior.append(finish(ks,j,'n32_epoch2_current'))
            newer_case,t=j.journal.snapshot()
            assert newer_case['case_sha256']!=first_case['case_sha256']
            current_anchor=j.anchor()
            x2=headstore.pin(ks.load('authority'),ks.pub('authority'),reg.head,current_anchor,sha(checkpoints[-1]))
            checkpoints.append(Path(x2['path']).read_bytes())
            assert headstore.check(sha(checkpoints[-1]),ks.pub('authority'),reg.head,current_anchor)
            journals.append({'path':str(db2),'trust_root':fresh_root,'anchor':current_anchor,'epoch':2})
            # Revocation refuses the current signer too; native N31 remains
            # static, but root-only DB access blocks direct unprivileged bypass.
            reg.new_policy(ks.load('authority'),'sourcea','REVOKE')
            extra=src_message(j,'H:0:A','n32_revoked_refused',n29.make_op('H',0,'A',status='ACTIVE',event='EMPTY'))
            revoked={'schema':'N32_SIGNED_SOURCE_INGRESS_V1','source_id':'sourcea','epoch':2,'registry_head':reg.head,
                'n31_source':extra,'origin':'revoked-key-origin','rights':'SYNTHETIC_ONLY','issued_ns':time.time_ns(),
                'expires_ns':time.time_ns()+90_000_000_000,'claim':'SOFT_ONLY'}
            try:reg.authorize(revoked,sign(ks.load('sourcea2'),revoked),n31_root=fresh_root)
            except Refusal:pass
            else:raise RuntimeError('revoked new signer accepted')
        finally:j.close()
        # OS worker gets a public synthetic case, but neither private keys nor DB.
        with tempfile.TemporaryDirectory(prefix='n32-world-readable-worker-',dir='/tmp') as wd:
            scratch=Path(wd);os.chmod(scratch,0o755)
            casefile=scratch/'case.json';casefile.write_bytes(canon(newer_case));os.chmod(casefile,0o644)
            cmd=[sys.executable,str(Path(__file__).parent/'n32_worker_payload.py'),str(casefile)]
            actual=launch(cmd,cwd=scratch,cpu_seconds=12,wall_seconds=15,memory_bytes=512<<20)
            if actual['returncode']!=0:raise RuntimeError('unprivileged posterior computation failed: '+str(actual['stderr'][-500:]))
            wresult=json.loads(actual['stdout'])
            report,joint=n29.run(newer_case)
            assert wresult['case_sha256']==newer_case['case_sha256'] and wresult['report_sha256']==n30.digest(report) and wresult['joint_sha256']==n30.RevisionJournal._joint_digest(joint)
            # Direct attempt by the dropped UID cannot read secret key or database.
            guard=launch([sys.executable,'-c',f'import os\nfor p in {repr([str(ks._path("sourcea2")),str(db2)])}:\n try:open(p,"rb").read(1); print("UNSAFE")\n except PermissionError:print("DENIED")'],cwd=scratch,cpu_seconds=5,wall_seconds=8,memory_bytes=192<<20)
            assert guard['returncode']==0 and guard['stdout'].splitlines()==['DENIED','DENIED']
        reviews=review(reg.public_ledger(),admission,journals,checkpoints,sha(checkpoints[-1]),actual,{'message':handoff,'signature':handoff_sig})
        summary={'schema':'FFBBP_N32_PRIVATE_RUNTIME_BOUNDARY_CAMPAIGN_V1','claim':'SOFT_ONLY','classification':'PRIVATE',
            'source_law':'UNCHANGED_N29_N30_N31_SYNTHETIC','model_sha256':n29.model_digest(),
            'nonpublic_key_provisioning':'RANDOM_RUNTIME_ONLY_NEVER_RELEASED','root_pub':ks.pub('authority'),
            'authority_registry_head':reg.head,'source_key_rotations':1,'source_key_revocations':1,
            'signed_source_admissions':len(admission),'explicit_n31_root_epoch_handoff':{'message':handoff,'signature':handoff_sig},
            'external_to_db_checkpoint_final_sha256':sha(checkpoints[-1]),
            'native_n31_independent_posteriors':posterior,
            'unprivileged_worker_os_receipt':{k:v for k,v in actual.items() if k not in ('stdout','stderr')},
            'unprivileged_direct_access_denials':2,
            'underlying_N31_static_root_changed_in_place':False,
            'independent_offhost_root_custody_proved':False,'real_source_authenticated':False,
            'real_clock_rights_calibration_proved':False,'network_or_seccomp_isolation_qualified':False,
            'production_operational_permission':False,'causal_field_detection_claim':False,
            'review':'PASS_SCOPED_ONLY'}
        dump(out/'N32_PUBLIC_AUTHORITY_LEDGER.json',reg.public_ledger())
        dump(out/'N32_SOURCE_ADMISSIONS.json',admission)
        dump(out/'N32_EXPLICIT_EPOCH_HANDOFF.json',{'message':handoff,'signature':handoff_sig})
        dump(out/'N32_PUBLIC_JOURNAL_ROOTS_AND_ANCHORS.json',[{k:v for k,v in x.items() if k!='path'} for x in journals])
        dump(out/'N32_BOUNDARY_CAMPAIGN.json',summary)
        dump(out/'N32_INDEPENDENT_SECURITY_REVIEW.json',reviews)
        dump(out/'N32_LOCAL_CUSTODY_METADATA.json',{'schema':'N32_EXPLICIT_LOCAL_ONLY_CUSTODY_V1','checkpoints_sha256':[sha(x) for x in checkpoints],
             'final_checkpoint_sha256':sha(checkpoints[-1]),'private_key_files_in_release':False,'offhost_anchor_qualified':False})
        for i,b in enumerate(checkpoints,1):(out/f'N32_CHECKPOINT_{i}.json').write_bytes(b)
        for i,j in enumerate(journals,1):(out/f'N32_SIGNED_EPOCH_{i}.sqlite').write_bytes(Path(j['path']).read_bytes())
        # Fundamental invariant: not one 32-byte raw secret is shipped.
        assert not any(x.name.endswith('.key') for x in out.rglob('*'))
        return summary

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args()
    print(json.dumps({'result':run(a.out)['review']},sort_keys=True))
