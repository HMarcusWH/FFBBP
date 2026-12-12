"""Private source-locked two-revision P1/N34/N33 demonstration.

Example:
  PYTHONPATH=. python scripts/run_p1_n29_integration_campaign.py /path/to/NEW_OUTPUT

Do NOT use output as operational/causal validation. No private key is copied
into the output directory. Signed public roots and SQLite test data are retained.
"""
from __future__ import annotations
import json,os,shutil,sqlite3,sys,tempfile
from pathlib import Path

from ffbbp import n29_variable_hgco as n29
from ffbbp.n33_broker_boundary import (
    provision_keys,trust_root,source_correct,create_grant,sandbox_compute,broker_commit,
)
from ffbbp.p1_n29_contract_bridge import P1N29GovernedJournal,project_case,_model_profile
from ffbbp_research_reference.p1_n29_independent_contract_review import audit as audit_p1
from ffbbp_research_reference.n34_independent_commit_review import audit as audit_n34
from scripts.run_n31_governance_campaign import baseline

SOURCE=Path(__file__).resolve().parent.parent

def canonical(obj):return json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)

def put(path,content):
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    if isinstance(content,(dict,list)):p.write_text(json.dumps(content,sort_keys=True,indent=2,ensure_ascii=False)+'\n','utf8')
    else:p.write_text(str(content),'utf8')


def run(output_dir):
    dst=Path(output_dir).resolve()
    if dst.exists():raise RuntimeError('output must not exist; no overwrites')
    dst.mkdir(parents=True)
    # Private keys exist ONLY in the temporary local sandbox, not in release.
    with tempfile.TemporaryDirectory(prefix='ffbbp_p1_tempkeys_') as td:
        scratch=Path(td);keys=provision_keys(scratch/'private_keys');root=trust_root(keys)
        j=P1N29GovernedJournal.initialize(scratch/'live.sqlite',baseline(),root,keys.load('coordinator'))
        activation34=j.activation_receipt();activation_p1=j.activation_p1()
        receipts=[]
        try:
            changes=[('H:0:A','p1_demo_h0_empty',n29.make_op('H',0,'A',status='ACTIVE',event='EMPTY')),
                     ('C:1:A','p1_demo_c1_mark',n29.make_op('C',1,'A',status='ACTIVE',event='SINGLE',mark=-0.125,exposure=1.0))]
            for i,(slot,event_id,op) in enumerate(changes,1):
                source_correct(j,keys,slot,event_id,op)
                job_id=f'p1_demo_worker_{i}'
                create_grant(j,keys,job_id)
                case,token=j.journal.snapshot()
                worker,kernel=sandbox_compute(case,SOURCE,keys._path('sourcea'))
                committed=broker_commit(j,keys,job_id,worker,kernel)
                typed=project_case(case,token)
                receipts.append({'generation':i,'slot':slot,'source_event_id':event_id,
                    'case_sha256':token['case_sha256'],'joint_sha256':committed['joint_sha256'],
                    'full_joint_coordinates':committed['receipt']['full_posterior_size'],
                    'p1_factor_commitment':typed['factor_commitment'],
                    'p1_factor_count':len(typed['factors']),
                    'p1_source_roots':sum(len(f['raw_event_ids']) for f in typed['factors']),
                    'n33_broker_isolation_summary':{
                        'worker_socket':worker['socket_result'],'worker_seccomp_mode':worker['seccomp_mode'],
                        'worker_private_key_path':worker['protected_path'],
                        'kernel_measurement_source':kernel['measurement_source'],
                        'native_and_oracle_recomputed':committed['broker_model_recomputation']},
                    'claim':committed['receipt']['claim']})
            anchor=j.anchor()
            # Ensure the WAL can be read as an independent immutable standalone copy.
            with sqlite3.connect('file:'+str(scratch/'live.sqlite')+'?mode=ro',uri=True) as src,sqlite3.connect(dst/'P1_N29_TWO_GENERATION_SYNTHETIC_JOURNAL.sqlite') as target:
                src.backup(target)
        finally:j.close()
        put(dst/'PUBLIC_TRUST_ROOT.json',root)
        put(dst/'EXTERNAL_END_ANCHOR_SAME_OWNER.json',anchor)
        put(dst/'N34_ACTIVATION_PUBLIC.json',activation34)
        put(dst/'P1_ACTIVATION_PUBLIC.json',activation_p1)
        put(dst/'TWO_GENERATION_RECEIPTS.json',receipts)
        frozen=dst/'P1_N29_TWO_GENERATION_SYNTHETIC_JOURNAL.sqlite'
        p1=audit_p1(frozen,root,anchor,activation_p1)
        n34=audit_n34(frozen,root,anchor,activation34)
        assert p1['result']=='PASS_SCOPED_ONLY' and p1['source_generations_checked']==2
        assert n34['full_joint_coordinates_checked']==53600
        put(dst/'INDEPENDENT_P1_CONTRACT_REPLAY.json',p1)
        put(dst/'INDEPENDENT_N34_FULL_POSTERIOR_REPLAY.json',n34)
        put(dst/'SCOPE_GATES.json',{'schema':'FFBBP_P1_N29_SCOPED_ONLY_V1',
            'result':'PASS_PRIVATE_SYNTHETIC_ONLY','original_N29_law_unchanged':True,
            'native_worker_and_broker_executed':True,
            'one_posterior_owner':True,'new_independent_likelihoods':0,
            'actual_independent_external_custody':False,
            'real_rights_calibration':False,'real_source_profiles_admitted':False,
            'variable_clock_calibrated':False,'continuous_beta_bound_transferred':False,
            'causal_identification':False,'unrestricted_B017':False,
            'final_release_admitted':False,'claim':'SOFT_ONLY','classification':'PRIVATE'})
        # The source proof includes zero private bytes. Do not copy scratch directory.
        if any(f.suffix in ('.key','.pem') for f in dst.rglob('*') if f.is_file()):
            raise RuntimeError('private key artifact found in release output')
    return {'status':'PASS_SCOPED_ONLY','path':str(dst),'source_revisions':2,
            'full_joint_coordinates_checked':n34['full_joint_coordinates_checked']}

if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('usage: run_p1_n29_integration_campaign.py NEW_OUTPUT_DIR')
    print(canonical(run(sys.argv[1])))
