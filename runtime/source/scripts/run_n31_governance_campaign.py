"""N31 synthetic engineering sample; PUBLIC DERIVABLE TEST KEY SEEDS, NOT SECURITY CREDENTIALS.

The signing keys below are deliberately reconstructible by reviewers. The sample
proves gate logic and byte custody, NOT authentication of real external sources.
"""
from __future__ import annotations
import argparse,copy,hashlib,json,tempfile,time,os,signal,sqlite3,multiprocessing
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization
from ffbbp import n31_governed_worker as gov
from ffbbp import n29_variable_hgco as n29
from ffbbp_research_reference import n30_independent_offline

SEED_PREFIX=b'N31_PUBLIC_TEST_ONLY_NO_REAL_AUTHORITY:'
EXPIRY_NS=4102444800000000000 # 2100-01-01; test-only synthetic grant, no production use

def test_key(name):return Ed25519PrivateKey.from_private_bytes(hashlib.sha256(SEED_PREFIX+name.encode()).digest())
def pub(k):return k.public_key().public_bytes(encoding=serialization.Encoding.Raw,format=serialization.PublicFormat.Raw).hex()
SOURCE_A=test_key('source_A');SOURCE_B=test_key('source_B')
COORD=test_key('coordinator');WORKER=test_key('worker');UNTRUSTED=test_key('unauthorized')

def root():
    return {'schema':gov.ROOT_SCHEMA,'classification':'PRIVATE','claim':'SOFT_ONLY','model_sha256':n29.model_digest(),
            'coordinator_pub':pub(COORD),
            'source_keys':{'A_synthetic':{'pub':pub(SOURCE_A),'slots':['H:0:A','H:1:A','C:0:A','C:1:A','O:1:A']},
                           'B_synthetic':{'pub':pub(SOURCE_B),'slots':['H:0:B','H:1:B','C:0:B','C:1:B','O:1:B']}}}

def baseline():
    p=Path(__file__).resolve().parent.parent/'evidence/n29/N29_OBSERVATIONS_ONLY.json'
    return copy.deepcopy(json.loads(p.read_text())['cases'][0])

def source_message(journal,slot,action,op,event_id,source_id=None):
    _,t=journal.journal.snapshot()
    key='A_synthetic' if slot.endswith(':A') else 'B_synthetic'
    if source_id is not None:key=source_id
    return {'schema':'N31_SOURCE_EVENT_V1','source_id':key,'model_sha256':n29.model_digest(),
        'event_id':event_id,'slot':slot,'revision':t['revisions'][slot]+1,'action':action,'op':op,
        'physical_time':float(100+int(slot.split(':')[1])),
        'expected_generation':t['generation'],'expected_head':t['head']}

def commit_source(journal,slot,action,op,event_id):
    m=source_message(journal,slot,action,op,event_id)
    k=SOURCE_A if m['source_id']=='A_synthetic' else SOURCE_B
    return journal.accept_source(m,gov.sign_message(k,m))

def grant_to(journal,job_id,worker_key=WORKER,cpu_ns=180_000_000_000,wall_ns=180_000_000_000,rss_kib=8_000_000,expiry_ns=EXPIRY_NS):
    _,t=journal.journal.snapshot()
    gr={'schema':'N31_TYPED_WORKER_GRANT_V1','role':'POSTERIOR_REPLAY','grant_id':job_id,
        'model_sha256':n29.model_digest(),'worker_pub':pub(worker_key),'generation':t['generation'],
        'head':t['head'],'case_sha256':t['case_sha256'],
        'cpu_budget_ns':cpu_ns,'wall_budget_ns':wall_ns,'rss_budget_kib':rss_kib,'expires_unix_ns':expiry_ns}
    journal.grant(gr,gov.sign_message(COORD,gr))
    return gr

def submit_claim(journal,gr,worker_key=WORKER,claim=True):
    proposal={'schema':'N31_WORKER_PROPOSAL_V1','job_id':gr['grant_id'],'grant_id':gr['grant_id'],
              'role':'POSTERIOR_REPLAY','generation':gr['generation'],'head':gr['head'],'case_sha256':gr['case_sha256']}
    journal.submit(proposal,gov.sign_message(worker_key,proposal))
    if claim:
        req={'schema':'N31_WORKER_CLAIM_V1','job_id':gr['grant_id'],'grant_id':gr['grant_id'],
             'generation':gr['generation'],'head':gr['head'],'attempt':1}
        journal.claim(req,gov.sign_message(worker_key,req))
    return proposal

def finish(journal,job_id,worker_key=WORKER):
    prepared,measurements=journal.compute_measured(job_id)
    result={'schema':'N31_SIGNED_WORKER_RESULT_V1','job_id':job_id,'generation':prepared['generation'],'head':prepared['head'],
            'prepared_sha256':gov.digest(prepared),'measurements':measurements,'claim':'SOFT_ONLY'}
    receipt=journal.commit_result(job_id,prepared,measurements,result,gov.sign_message(worker_key,result))
    return {'generation':prepared['generation'],'case_sha256':prepared['case_sha'],'source_head':prepared['head'],
            'joint_sha256':prepared['joint_sha'],'oracle_result':prepared['review']['result'],
            'receipt_sha256':receipt['receipt_sha256'],'entries':prepared['report']['joint_size'],
            'measured_cpu_ns':measurements['cpu_ns'],'measured_wall_ns':measurements['wall_ns'],
            'measured_rss_peak_kib':measurements['max_rss_kib']}

def cancel(journal,job_id):
    msg={'schema':'N31_COORDINATOR_CANCEL_V1','job_id':job_id,'reason':'synthetic_coordinator_cancel_before_result'}
    return journal.cancel(msg,gov.sign_message(COORD,msg))

def run(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    db=out/'N31_SAMPLE_GOVERNED.sqlite'
    if db.exists():db.unlink()
    j=gov.GovernedJournal.initialize(db,baseline(),root())
    events=[];results=[]
    try:
        # Cancellation persists across full restart and invalidates prepared work.
        gr=grant_to(j,'job-cancel-before');submit_claim(j,gr)
        cancel(j,'job-cancel-before');events.append('CANCEL_BEFORE_RESULT')
        anchor=j.anchor();j.close();j=gov.GovernedJournal(db,root(),anchor)
        assert j.verify()['jobs']['job-cancel-before']['status']=='CANCELLED'
        # Claim one job, let a late physical-epoch-0 correction invalidate it.
        gr=grant_to(j,'job-stale-on-late-h0');submit_claim(j,gr)
        commit_source(j,'H:0:A','CORRECT',n29.make_op('H',0,'A',status='ACTIVE',event='EMPTY'),'source-correct-physical0')
        assert j.verify()['jobs']['job-stale-on-late-h0']['status']=='STALE'
        events.append('LATE_PHYSICAL_EPOCH0_CORRECTION_FENCES_WORKER')
        # A genuinely new, scoped worker computes full posterior at generation one.
        gr=grant_to(j,'job-gen1');submit_claim(j,gr);results.append(finish(j,'job-gen1'))
        # Another physical observation is corrected after a posterior was committed.
        commit_source(j,'C:1:A','CORRECT',n29.make_op('C',1,'A',status='ACTIVE',event='EMPTY',exposure=.8),'source-correct-physical1')
        assert j.journal.latest_receipt() is None
        events.append('SOURCE_CHANGE_INVALIDATES_LATEST_POSTERIOR')
        gr=grant_to(j,'job-gen2');submit_claim(j,gr);results.append(finish(j,'job-gen2'))
        # Withdrawal/reinsert requires monotone source revision and reapplication.
        commit_source(j,'H:0:A','WITHDRAW',None,'source-withdraw-physical0')
        gr=grant_to(j,'job-gen3');submit_claim(j,gr);results.append(finish(j,'job-gen3'))
        anchor=j.anchor();events.append('THREE_SEPARATE_ACCEPTED_VERIFIED_POSTERIORS')
    finally:j.close()
    # A clean new process must verify the independent trust root plus external head.
    j=gov.GovernedJournal(db,root(),anchor)
    try:
        state=j.verify(anchor)
        assert state['signed_sources']==3 and state['source_generation']==3
        assert sum(x['status']=='COMMITTED' for x in state['jobs'].values())==3
        case,offline=n30_independent_offline.replay(db,anchor['source_head'])
        independent=n30_independent_offline.check_full_posterior(db,expected_head=anchor['source_head'])
        assert independent['result']=='PASS_SCOPED_ONLY' and offline['case_sha256']==anchor['case_sha256']
        review={'schema':'FFBBP_N31_ENGINEERING_CAMPAIGN_V1','claim':'SOFT_ONLY','classification':'PRIVATE',
            'source_model_sha256':n29.model_digest(),'root_sha256':gov.digest(root()),
            'accepted_source_revisions':3,'worker_grants':len(state['grants']),'worker_jobs':len(state['jobs']),
            'committed_workers':3,'cancelled_workers':1,'stale_workers':1,
            'posterior_receipts':results,'final_external_anchor':anchor,
            'offline_latest':independent,'scenario_events':events,
            'resource_claim':'MEASURED_PROCESS_SELF_REPORTED_NOT_PLATFORM_ATTESTED',
            'security_claim':'TEST_ONLY_PUBLICLY_DERIVABLE_SIGNING_KEYS_NOT_EXTERNAL_SOURCE_AUTHENTICATION',
            'physical_science_claim':'NOT_QUALIFIED','result':'PASS_SCOPED_ONLY'}
        (out/'N31_GOVERNANCE_CAMPAIGN.json').write_text(json.dumps(review,sort_keys=True,indent=2)+'\n')
        (out/'N31_EXTERNAL_HEAD_AND_ROOT.json').write_text(json.dumps({'schema':'FFBBP_N31_EXPORTED_ANCHOR_V1','trust_root':root(),'root_sha256':gov.digest(root()),'latest':anchor},sort_keys=True,indent=2)+'\n')
        stable={k:review[k] for k in ('schema','claim','classification','source_model_sha256','root_sha256','accepted_source_revisions','worker_grants','worker_jobs','committed_workers','cancelled_workers','stale_workers','offline_latest','scenario_events','security_claim','physical_science_claim','result')}
        stable['final_source_identity']={k:anchor[k] for k in ('root_sha256','source_generation','source_head','case_sha256','governance_seq')}
        stable['posterior_receipts']=[{k:v[k] for k in ('generation','case_sha256','source_head','joint_sha256','oracle_result','receipt_sha256','entries')} for v in results]
        (out/'N31_STABLE_POSTERIOR_REPLAY.json').write_text(json.dumps(stable,sort_keys=True,indent=2)+'\n')
        return review
    finally:j.close()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args()
    print(json.dumps({'result':run(a.out)['result']},sort_keys=True))
