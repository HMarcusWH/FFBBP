"""Independent read-only N33 source/journal & sealed process-claim verifier.

Deliberately avoids imports from ffbbp.n33_broker_boundary and its producer.
N31's separately implemented exact-history reviewer remains authoritative for
posterior coordinates and signed N31 historical events.
"""
from __future__ import annotations
import hashlib,json,sqlite3
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from ffbbp_research_reference.n31_independent_audit import independent_audit

def enc(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def review(sqlite_path,public,checkpoint_bytes,runs,negative,policy):
    assert public['schema']=='FFBBP_N33_PUBLIC_SYNTHETIC_TRUST_V1'
    assert public['classification']=='PRIVATE' and public['claim']=='SOFT_ONLY'
    assert public['broker_attestation_key_role']=='PRIVILEGED_GATEWAY_NOT_SANDBOX_WORKER'
    assert public['source_key_provenance']=='RANDOM_LOCAL_PROTECTED_NOT_OFF_HOST'
    assert len(checkpoint_bytes)==len(runs)==2
    assert policy['classification']=='PRIVATE' and policy['claim']=='SOFT_ONLY'
    for f in ('linux_cgroup_enforced','trusted_clock','offhost_independent_operator',
        'source_license_authenticated','enforced_host_mount_file_isolation'):
        assert policy['worker_kernel'][f] is False
    assert policy['broker']['privileged_n31_commit_executes_outside_sandbox']
    assert policy['broker']['worker_holds_signing_key'] is False
    prior=None
    for i,b in enumerate(checkpoint_bytes):
        assert sha(b)==public['checkpoints'][i]['sha256']
        o=json.loads(b);m=o['message'];sig=o['signature']
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(public['authority_pub'])).verify(bytes.fromhex(sig),enc(m))
        assert m['seq']==i and m['claim']=='SOFT_ONLY' and m['classification']=='PRIVATE'
        assert m['previous_digest']==prior and m['n31_anchor']==[public['initial_post_commit_anchor'],public['final_governance_anchor']][i]
        prior=sha(b)
    r=independent_audit(Path(sqlite_path),public['trust_root'],public['final_governance_anchor'],review_all_posteriors=True)
    assert r['result']=='PASS_SCOPED_ONLY'
    entries=sum(int(x['posterior_entries']) for x in r['past_independent_full_joint'])
    assert entries==sum(x['posterior_entries'] for x in runs) and entries>0
    assert len(r['past_independent_full_joint'])==len(runs)==2
    for index,x in enumerate(runs):
        record=x['worker_contract'];m=x['kernel_receipt']
        assert record['schema']=='N33_UNTRUSTED_NAMESPACE_POSTERIOR_V1'
        assert record['socket_result']=='DENIED_BY_SECCOMP' and record['protected_path']=='ACCESS_DENIED'
        assert record['seccomp_mode']==2 and record['classification']=='PRIVATE' and record['claim']=='SOFT_ONLY'
        assert m['measurement_source']=='PARENT_WAIT4_KERNEL_NOT_WORKER_SELF_REPORT'
        assert m['uid']==65534 and m['gid']==65534 and m['returncode']==0 and not m['timed_out']
        assert record['posterior_entries']==x['posterior_entries']
        assert x['receipt']['generation']==r['past_independent_full_joint'][index]['generation']
        with sqlite3.connect('file:'+str(Path(sqlite_path).resolve())+'?mode=ro',uri=True) as db:
            row=db.execute('SELECT joint_sha FROM verified_receipts WHERE generation=?',(x['receipt']['generation'],)).fetchone()
        assert row and x['joint_sha256']==row[0]
        assert x['broker_model_recomputation'] is True
    assert all(negative.values())
    return {'schema':'FFBBP_N33_INDEPENDENT_PUBLIC_REVIEW_V1','result':'PASS_SCOPED_ONLY',
       'classification':'PRIVATE','claim':'SOFT_ONLY','signed_checkpoint_count':2,
       'historical_posterior_count':len(r['past_independent_full_joint']),
       'full_joint_coordinates_recomputed':entries,
       'governance_events_independently_verified':r['audit_events'],
       'source_keys_exported':False,'external_independent_trust_operator':False,
       'os_isolation_scope':'HOST_UID_USER_NET_NS_SECCOMP_RLIMIT_WAIT4_ONLY',
       'full_n31_privileged_commit_isolated':False,'independent_cloud_root_and_clock_established':False}
