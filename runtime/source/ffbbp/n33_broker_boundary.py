"""N33 bounded *synthetic* namespaced posterior / trusted commit-broker boundary.

Process: unprivileged outer UID/GID -> new user and network namespaces ->
libseccomp deny rules, RLIMITs, no-new-privs, wait4 parent resource receipt.
The worker receives observation-only JSON and never holds private keys or DB FD.
The trusted coordinator verifies its *untrusted* digest, then independently
recomputes the N29/N31 full-posterior oracle before any signed N31 commit.
This is NOT cgroup/container/HSM/independently operated cloud authority.
"""
from __future__ import annotations
import hashlib,json,os,sys,tempfile,time
from pathlib import Path
from ffbbp.n32_os_worker import launch
from ffbbp.n32_trust_boundary import KeyStore,sign,public,sha,canon
from ffbbp import n31_governed_worker as n31
from ffbbp import n29_variable_hgco as n29
from ffbbp import n30_durable_replay as n30

SCHEMA='FFBBP_N33_SYNTHETIC_NAMESPACED_BROKER_V1'
class Refusal(ValueError):pass

def provision_keys(root):
    """Create once; on later process/coordinator restart, only load existing keys."""
    store=KeyStore(root)
    for name in ('authority','sourcea','sourceb','coordinator','broker_attestation'):
        if not store._path(name).exists():store.new(name)
    return store

def trust_root(store):
    return {'schema':n31.ROOT_SCHEMA,'classification':'PRIVATE','claim':'SOFT_ONLY','model_sha256':n29.model_digest(),
      'coordinator_pub':store.pub('coordinator'),
      'source_keys':{
        'sourcea':{'pub':store.pub('sourcea'),'slots':['H:0:A','H:1:A','C:0:A','C:1:A','O:1:A']},
        'sourceb':{'pub':store.pub('sourceb'),'slots':['H:0:B','H:1:B','C:0:B','C:1:B','O:1:B']}}}

def create_grant(j,store,job_id):
    _,t=j.journal.snapshot()
    grant={'schema':'N31_TYPED_WORKER_GRANT_V1','role':'POSTERIOR_REPLAY','grant_id':job_id,
      'model_sha256':n29.model_digest(),'worker_pub':store.pub('broker_attestation'),
      'generation':t['generation'],'head':t['head'],'case_sha256':t['case_sha256'],
      'cpu_budget_ns':180_000_000_000,'wall_budget_ns':180_000_000_000,
      'rss_budget_kib':8_000_000,'expires_unix_ns':time.time_ns()+600_000_000_000}
    j.grant(grant,sign(store.load('coordinator'),grant))
    proposal={'schema':'N31_WORKER_PROPOSAL_V1','job_id':job_id,'grant_id':job_id,
      'role':'POSTERIOR_REPLAY','generation':grant['generation'],'head':grant['head'],
      'case_sha256':grant['case_sha256']}
    j.submit(proposal,sign(store.load('broker_attestation'),proposal))
    claim={'schema':'N31_WORKER_CLAIM_V1','job_id':job_id,'grant_id':job_id,
      'generation':grant['generation'],'head':grant['head'],'attempt':1}
    j.claim(claim,sign(store.load('broker_attestation'),claim))
    return grant

def source_correct(j,store,slot,event_id,op):
    _,tok=j.journal.snapshot()
    m={'schema':'N31_SOURCE_EVENT_V1','source_id':'sourcea','model_sha256':n29.model_digest(),
       'event_id':event_id,'slot':slot,'revision':tok['revisions'][slot]+1,'action':'CORRECT','op':op,
       'physical_time':float(100+int(slot.split(':')[1])),
       'expected_generation':tok['generation'],'expected_head':tok['head']}
    j.accept_source(m,sign(store.load('sourcea'),m))
    return j.anchor()

def sandbox_compute(case,source_root,secret_probe,*,uid=65534,wall_seconds=15):
    if sys.platform!='linux' or os.geteuid()!=0:raise Refusal('LINUX_ROOT_TEST_SCOPE_REQUIRED')
    root=Path(source_root).resolve();payload=root/'scripts/n33_isolated_payload.py'
    if not payload.is_file():raise Refusal('missing source-locked worker')
    with tempfile.TemporaryDirectory(prefix='n33-observation-only-',dir='/tmp') as t:
        scratch=Path(t);scratch.chmod(0o755)
        p=scratch/'observation.json';p.write_bytes(canon(case));p.chmod(0o644)
        own_net=os.readlink('/proc/self/ns/net')
        command=['/usr/bin/unshare','--user','--map-root-user','--net','--',sys.executable,
            str(payload),str(p),own_net,str(secret_probe)]
        r=launch(command,cwd=scratch,uid=uid,gid=uid,cpu_seconds=15,wall_seconds=wall_seconds,
                 memory_bytes=1<<30,file_bytes=1<<20)
        if r['returncode']!=0 or r['timed_out']:raise Refusal('WORKER_FAILURE_OR_TIMEOUT: '+r['stderr'][-400:])
        try:result=json.loads(r['stdout'])
        except (ValueError,TypeError) as e:raise Refusal('WORKER_MALFORMED_JSON') from e
        if (result.get('schema')!='N33_UNTRUSTED_NAMESPACE_POSTERIOR_V1' or
            result.get('case_sha256')!=case['case_sha256'] or result.get('classification')!='PRIVATE' or
            result.get('claim')!='SOFT_ONLY' or result.get('seccomp_mode')!=2 or
            result.get('socket_result')!='DENIED_BY_SECCOMP' or
            result.get('protected_path')!='ACCESS_DENIED' or
            result.get('network_namespace')==own_net or not result.get('host_uid_mapped')):
            raise Refusal('worker isolation or evidence contract failed')
        return result,{k:v for k,v in r.items() if k not in ('stdout','stderr')}

def broker_commit(j,store,job_id,worker_result,kernel_receipt):
    """Only the trusted broker signs for the N31 grant identity after verification.

    This is a broker-held *attestation* key; the sandbox worker does not sign.
    The broker performs a SECOND complete native + independent oracle replay.
    """
    if (kernel_receipt.get('measurement_source')!='PARENT_WAIT4_KERNEL_NOT_WORKER_SELF_REPORT'
        or kernel_receipt.get('uid')!=65534 or kernel_receipt.get('gid')!=65534
        or kernel_receipt.get('returncode')!=0 or kernel_receipt.get('timed_out') is not False
        or not all(type(kernel_receipt.get(k))==int and kernel_receipt[k]>=0
            for k in ('wall_ns','cpu_user_ns','cpu_system_ns','max_rss_kib'))):
        raise Refusal('invalid parent-owned kernel measurement')
    if (worker_result.get('schema')!='N33_UNTRUSTED_NAMESPACE_POSTERIOR_V1'
        or worker_result.get('claim')!='SOFT_ONLY' or worker_result.get('classification')!='PRIVATE'
        or worker_result.get('socket_result')!='DENIED_BY_SECCOMP'
        or worker_result.get('protected_path')!='ACCESS_DENIED'
        or worker_result.get('seccomp_mode')!=2):
        raise Refusal('invalid untrusted worker control receipt')
    s=j.verify();job=s['jobs'].get(job_id)
    if job is None or job['status']!='CLAIMED':raise Refusal('stale or invalidated worker')
    case,tok=j.journal.snapshot()
    if job['head']!=tok['head'] or job['generation']!=tok['generation']:raise Refusal('stale journal generation')
    prepared=j.journal.prepare_verified(tok)
    if (worker_result.get('case_sha256')!=tok['case_sha256'] or
        worker_result.get('joint_sha256')!=prepared['joint_sha'] or
        worker_result.get('report_sha256')!=n30.digest(prepared['report']) or
        worker_result.get('posterior_entries')!=prepared['report']['joint_size']):
        raise Refusal('worker posterior differs from trusted independently reviewed recomputation')
    m={'wall_ns':int(kernel_receipt['wall_ns']),'cpu_ns':int(kernel_receipt['cpu_user_ns']+kernel_receipt['cpu_system_ns']),
       'max_rss_kib':int(kernel_receipt['max_rss_kib']),'pre_rss_kib':0}
    signed={'schema':'N31_SIGNED_WORKER_RESULT_V1','job_id':job_id,'generation':tok['generation'],
         'head':tok['head'],'prepared_sha256':n31.digest(prepared),'measurements':m,'claim':'SOFT_ONLY'}
    result=j.commit_result(job_id,prepared,m,signed,sign(store.load('broker_attestation'),signed))
    return {'receipt':result,'posterior_entries':prepared['report']['joint_size'],
            'joint_sha256':prepared['joint_sha'],'worker_contract':worker_result,
            'kernel_receipt':kernel_receipt,'broker_model_recomputation':True}
