"""N33 private bounded namespaced inference and trusted N31 commit-broker campaign.

Key custody is local, protected and retained for coordinator reopen within one
synthetic campaign; never shipped in source release.  No off-host independent
trust operator, licensed sensor or certified clock is presumed.
"""
from __future__ import annotations
import argparse,hashlib,json,os,shutil,sys,tempfile,time
from pathlib import Path
from ffbbp import n29_variable_hgco as n29
from ffbbp import n31_governed_worker as n31
from ffbbp.n32_os_worker import launch
from ffbbp.n32_trust_boundary import ExternalHeadStore,sha,sign,canon,verify
from ffbbp.n33_broker_boundary import (provision_keys,trust_root,create_grant,source_correct,
    sandbox_compute,broker_commit,Refusal)
from scripts.run_n31_governance_campaign import baseline
from ffbbp_research_reference.n33_independent_broker_review import review

def dump(path,obj):Path(path).write_text(json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=False)+'\n',encoding='utf8')

def run(out,source_root=None,private_base=None):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()):raise RuntimeError('refusing nonempty evidence output')
    root=Path(source_root).resolve() if source_root is not None else Path(__file__).resolve().parent.parent
    with tempfile.TemporaryDirectory(prefix='n33-root-keys-never-exported-',dir=private_base) as tmp:
        private=Path(tmp);private.chmod(0o700)
        keys=provision_keys(private/'protected_keys');r=trust_root(keys)
        before={name:keys.pub(name) for name in ('authority','sourcea','sourceb','coordinator','broker_attestation')}
        db=private/'signed_governed.sqlite'
        j=n31.GovernedJournal.initialize(db,baseline(),r)
        checkpoint_store=ExternalHeadStore(private/'separate_checkpoint_custodian')
        runs=[];checkpoint_bytes=[];negative={}
        try:
            source_correct(j,keys,'H:0:A','n33_h0_empty_update',n29.make_op('H',0,'A',status='ACTIVE',event='EMPTY'))
            create_grant(j,keys,'n33_first_committable')
            case,_=j.journal.snapshot()
            w1,k1=sandbox_compute(case,root,keys._path('sourcea'))
            record1=broker_commit(j,keys,'n33_first_committable',w1,k1)
            runs.append(record1)
            first=j.anchor();x=checkpoint_store.pin(keys.load('authority'),keys.pub('authority'),'n33-static-trust-root:'+n31.digest(r),first)
            checkpoint_bytes.append(Path(x['path']).read_bytes())
        finally:j.close()
        # Demonstrate that persistent protected identity survives coordinator restart;
        # the private seed is NOT copied into any release evidence file.
        keys=provision_keys(private/'protected_keys')
        assert {n:keys.pub(n) for n in before}==before
        j=n31.GovernedJournal(db,r,external_anchor=first)
        try:
            create_grant(j,keys,'n33_worker_invalidated')
            oldcase,oldtok=j.journal.snapshot()
            second=source_correct(j,keys,'C:1:A','n33_c1_revised_update',
                n29.make_op('C',1,'A',status='ACTIVE',event='EMPTY',exposure=.8))
            negative['late_epoch0_and_epoch1_source_change_fences_worker']=j.verify()['jobs']['n33_worker_invalidated']['status']=='STALE'
            try:
                broker_commit(j,keys,'n33_worker_invalidated',w1,k1)
                negative['stale_worker_commit_refused']=False
            except (Refusal,n31.Stale,n31.Refusal):negative['stale_worker_commit_refused']=True
            create_grant(j,keys,'n33_second_committable')
            case,_=j.journal.snapshot();w2,k2=sandbox_compute(case,root,keys._path('sourcea'))
            runs.append(broker_commit(j,keys,'n33_second_committable',w2,k2))
            current=j.anchor();x=checkpoint_store.pin(keys.load('authority'),keys.pub('authority'),
               'n33-static-trust-root:'+n31.digest(r),current,sha(checkpoint_bytes[-1]))
            checkpoint_bytes.append(Path(x['path']).read_bytes())
            negative['latest_head_pinned_separately_from_db']=checkpoint_store.check(sha(checkpoint_bytes[-1]),
               keys.pub('authority'),'n33-static-trust-root:'+n31.digest(r),current)
        finally:j.close()
        assert all(negative.values())
        # Trusted privileged coordinator and worker processes have separate file
        # permissions. The worker is never given a journal fd, key or authority.
        with tempfile.TemporaryDirectory(prefix='n33-untrusted-killed-',dir='/tmp') as path:
            scratch=Path(path);scratch.chmod(0o755)
            killer=launch(['/usr/bin/unshare','--user','--map-root-user','--net','--',sys.executable,
                 '-c','import time;time.sleep(60)'],cwd=scratch,wall_seconds=.2,memory_bytes=192<<20)
        negative['watchdog_kills_namespaced_process']=killer['timed_out'] and killer['returncode']<0
        # Reopen requires the separately held final root+head.
        j=n31.GovernedJournal(db,r,external_anchor=current)
        try:
            negative['restart_anchor_verifies']=j.anchor()==current
            try:n31.GovernedJournal(db,r,external_anchor=first)
            except (n31.Corrupt,n31.Stale,n31.Refusal):negative['old_external_head_refused']=True
            else:negative['old_external_head_refused']=False
            finalcase,_=j.journal.snapshot()
        finally:j.close()
        assert all(negative.values()),negative
        snapshot=out/'N33_GOVERNED_JOURNAL.sqlite'
        shutil.copyfile(db,snapshot)
        for i,b in enumerate(checkpoint_bytes,1):(out/f'N33_CHECKPOINT_{i}.json').write_bytes(b)
        public={'schema':'FFBBP_N33_PUBLIC_SYNTHETIC_TRUST_V1','classification':'PRIVATE','claim':'SOFT_ONLY',
                'trust_root':r,'authority_pub':keys.pub('authority'),
                'broker_attestation_key_role':'PRIVILEGED_GATEWAY_NOT_SANDBOX_WORKER',
                'source_key_provenance':'RANDOM_LOCAL_PROTECTED_NOT_OFF_HOST',
                'checkpoints':[{'seq':i,'sha256':sha(b)} for i,b in enumerate(checkpoint_bytes,1)],
                'final_governance_anchor':current,'initial_post_commit_anchor':first}
        dump(out/'N33_PUBLIC_TRUST_AND_ANCHORS.json',public)
        policy={'schema':'FFBBP_N33_SECURITY_SCOPE_V1','claim':'SOFT_ONLY','classification':'PRIVATE',
           'worker_kernel':{'linux_user_namespace':True,'linux_network_namespace':True,
             'host_outer_uid':65534,'seccomp_syscall_deny_policy':True,
             'rlimit_cpu_memory_file':True,'parent_wait4_measurement':True,
             'linux_cgroup_enforced':False,'trusted_clock':False,'offhost_independent_operator':False,
             'source_license_authenticated':False,'enforced_host_mount_file_isolation':False},
           'broker':{'worker_has_db_write':False,'worker_holds_signing_key':False,
             'trusted_broker_recomputes_complete_n29_and_oracle':True,
             'privileged_n31_commit_executes_outside_sandbox':True,
             'resource_receipts_hardware_attested':False},
           'full_dev50_regression_rerun':False,'full_B017_qualified':False,
           'real_world_causal_mechanism_validated':False}
        dump(out/'N33_SCOPE_GATE.json',policy)
        audit=review(snapshot,public,checkpoint_bytes,runs,negative,policy)
        dump(out/'N33_INDEPENDENT_BROKER_REVIEW.json',audit)
        dump(out/'N33_WORKER_AND_BROKER_WITNESS.json',{'schema':'N33_NON_SECRET_PUBLIC_PROCESS_WITNESS_V1','runs':runs,'negative':negative})
        receipt={'schema':'FFBBP_N33_LOCAL_SYNTHETIC_BROKER_CAMPAIGN_V1','claim':'SOFT_ONLY','classification':'PRIVATE',
            'model_sha256':n29.model_digest(),'run_count':len(runs),'journal_generations':[x['receipt']['generation'] for x in runs],
            'joint_coordinates_checked':sum(x['posterior_entries'] for x in runs),
            'source_correction_count':2,'source_keys_persisted_across_coordinator_reopen':True,
            'worker_isolated_uid_network_seccomp':all(x['worker_contract']['socket_result']=='DENIED_BY_SECCOMP' and x['worker_contract']['protected_path']=='ACCESS_DENIED' for x in runs),
            'trusted_broker_recomputed':all(x['broker_model_recomputation'] for x in runs),
            'negative_controls':negative,'latest_public_checkpoint_sha256':sha(checkpoint_bytes[-1]),
            'independent_review_result':audit['result'],
            'keys_exported_to_release':False,'offhost_independently_administered_custody':False,
            'cloud_mirror_can_be_added_later_but_is_not_independent_root_authority':True,
            'host_cgroup_v2_writeable':os.access('/sys/fs/cgroup/cgroup.procs',os.W_OK),
            'unrestricted_b017_or_real_source_qualified':False}
        dump(out/'N33_BOUNDARY_CAMPAIGN.json',receipt)
        return receipt

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);p.add_argument('--source-root');a=p.parse_args()
    print(json.dumps({'result':run(a.out,a.source_root)['independent_review_result']},sort_keys=True))
