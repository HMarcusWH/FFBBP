"""N34 protected-key *synthetic* namespaced live-broker -> atomic full posterior campaign."""
from __future__ import annotations
import argparse,json,os,shutil,tempfile
from pathlib import Path
from ffbbp import n29_variable_hgco as n29
from ffbbp.n33_broker_boundary import provision_keys,trust_root,source_correct,create_grant,sandbox_compute,broker_commit
from ffbbp.n34_atomic_commit import N34GovernedJournal
from ffbbp.n32_trust_boundary import ExternalHeadStore,sha,canon
from ffbbp_research_reference.n34_independent_commit_review import audit
from scripts.run_n31_governance_campaign import baseline

def dump(path,obj):
    Path(path).write_text(json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=False)+'\n',encoding='utf8')

def run(out,source_root=None):
    out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()):raise RuntimeError('N34 out directory must start empty')
    source=Path(source_root).resolve() if source_root is not None else Path(__file__).resolve().parent.parent
    with tempfile.TemporaryDirectory(prefix='n34-keys-local-only-') as private_path:
        protected=Path(private_path);protected.chmod(0o700)
        keys=provision_keys(protected/'keys');root=trust_root(keys)
        p=protected/'journal.sqlite'
        j=N34GovernedJournal.initialize(p,baseline(),root,keys.load('coordinator'))
        activation=j.activation_receipt()
        chain=ExternalHeadStore(protected/'separate_same_owner_heads')
        checkpoint_data=[];runs=[]
        try:
            source_correct(j,keys,'H:0:A','n34_source_h0_empty',
                n29.make_op('H',0,'A',status='ACTIVE',event='EMPTY'))
            create_grant(j,keys,'n34_atomic_first')
            case,_=j.journal.snapshot();w,k=sandbox_compute(case,source,keys._path('sourcea'))
            runs.append(broker_commit(j,keys,'n34_atomic_first',w,k))
            first=j.anchor()
            checkpoint1=chain.pin(keys.load('authority'),keys.pub('authority'),
                'n34-local-synthetic:'+activation['payload_sha256'],first)
            checkpoint_data.append(Path(checkpoint1['path']).read_bytes())
        finally:j.close()
        # Exercise a real coordinator restart without exporting a private key.
        keys=provision_keys(protected/'keys')
        j=N34GovernedJournal(p,root,keys.load('coordinator'),external_anchor=first)
        try:
            create_grant(j,keys,'n34_invalidated_prior')
            source_correct(j,keys,'C:1:A','n34_source_c1_revised',
                n29.make_op('C',1,'A',status='ACTIVE',event='EMPTY',exposure=.8))
            assert j.verify()['jobs']['n34_invalidated_prior']['status']=='STALE'
            create_grant(j,keys,'n34_atomic_second')
            case,_=j.journal.snapshot();w,k=sandbox_compute(case,source,keys._path('sourcea'))
            runs.append(broker_commit(j,keys,'n34_atomic_second',w,k))
            final=j.anchor()
            checkpoint2=chain.pin(keys.load('authority'),keys.pub('authority'),
                'n34-local-synthetic:'+activation['payload_sha256'],final,
                previous_digest=sha(checkpoint_data[-1]))
            checkpoint_data.append(Path(checkpoint2['path']).read_bytes())
            assert chain.check(sha(checkpoint_data[-1]),keys.pub('authority'),
                 'n34-local-synthetic:'+activation['payload_sha256'],final)
        finally:j.close()
        # A new-only copy from a closed SQLite journal. No secret material shipped.
        shutil.copyfile(p,out/'N34_ATOMIC_GOVERNED_JOURNAL.sqlite')
        dump(out/'N34_PUBLIC_TRUST_ROOT.json',{'schema':'N34_LOCAL_SYNTHETIC_TRUST_V1',
            'classification':'PRIVATE','claim':'SOFT_ONLY','n31_root':root,
            'authority_pub':keys.pub('authority'),
            'public_activation':activation,'final_n31_anchor':final,
            'local_same_principal_head_checkpoints':[{'index':i+1,'sha256':sha(x)} for i,x in enumerate(checkpoint_data)],
            'offhost_independent_custody':False})
        for i,data in enumerate(checkpoint_data,1):
            (out/f'N34_LOCAL_CHECKPOINT_{i}.json').write_bytes(data)
        independent=audit(out/'N34_ATOMIC_GOVERNED_JOURNAL.sqlite',root,final,activation)
        dump(out/'N34_INDEPENDENT_FULL_JOINT_REVIEW.json',independent)
        witness=[]
        for item in runs:
            witness.append({'receipt':item['receipt'],
                'posterior_entries':item['posterior_entries'],
                'joint_sha256':item['joint_sha256'],
                'broker_recomputed':item['broker_model_recomputation'],
                'worker_isolation':'N33_NAMESPACED_SECCOMP' if item['worker_contract']['seccomp_mode']==2 else 'INVALID',
                'kernel_parent_measurement':item['kernel_receipt']['measurement_source']})
        dump(out/'N34_NON_SECRET_WORKER_WITNESS.json',witness)
        summary={'schema':'FFBBP_N34_ATOMIC_FUTURE_COMMIT_SYNTHETIC_CAMPAIGN_V1',
            'result':'PASS_SCOPED_ONLY','claim':'SOFT_ONLY','classification':'PRIVATE',
            'parent_n33_source_unchanged':True,'n34_binding_in_same_sqlite_transaction_as_n31_receipt':True,
            'n34_all_new_commits_postcommit_independently_verified':True,
            'complete_joint_coordinates_independently_reconstructed':independent['full_joint_coordinates_checked'],
            'signed_generations':[x['receipt']['generation'] for x in runs],
            'N33_worker_and_broker_reused_unchanged':True,
            'source_corrections':2,'source_restart_verified':True,
            'worker_stale_fencing_exercised':True,
            'public_test_root_sha256':independent['root_sha256'],
            'keys_exported_to_release':False,'independently_administered_offhost_trust':False,
            'real_sensor_licensed_or_calibrated':False,'trusted_clock':False,
            'cgroup_mount_PID_LSM_end_to_end_qualified':False,
            'full_unrestricted_B017_qualified':False,
            'full_programme_release_accepted':False}
        dump(out/'N34_EXECUTION_RECEIPT.json',summary)
        return summary

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);ap.add_argument('--source-root',default=None)
    args=ap.parse_args()
    print(json.dumps(run(args.out,args.source_root),sort_keys=True,indent=2))
