"""Bounded authenticated-host *backend* for FFBBP P1-C3 synthetic local jobs.

Only the registered P1-C1/P1-C2 product fixture law is executable. The local
WSGI front end owns authentication; this library does not itself grant remote
access, independent authority, new model laws, or arbitrary-source ingestion.
"""
from __future__ import annotations
import json, os, re, sqlite3, time, urllib.parse
from contextlib import closing
from pathlib import Path

from . import p1_c1_contracts as c1
from . import p1_c1_operator as op
from . import p1_c2_contracts as c2
from . import p1_product_gateway_v4 as gateway
from . import p1_product_admission_v1 as product
from . import d24bd_admission as review
from . import d24bc_signed_journal as native
from . import d24bc_source_authority as authority
from .p1_c3_store import Store, STEPS, Refusal, canonical, sha, CLAIM

SCHEMA='FFBBP_P1_C3_SYNTHETIC_JOB_REQUEST_V1'
STEP_SCHEMA='FFBBP_P1_C3_MUTATION_REQUEST_V1'
SOURCE_CLASS='SYNTHETIC'
PARTITION='RESEARCH'
FIXTURE='C3_PUBLIC_SYNTHETIC_SEVEN_REVISION_V1'
PROFILE=product.PROFILE_ID
QUANTITIES=('full_soft_posterior','factor_provenance','independent_verification')
IDENT=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,95}\Z')
JOB_RE=re.compile(r'job-[0-9a-f]{32}\Z')
CREATE_KEYS={'schema','request_id','idempotency_key','profile_id','model_digest',
             'source_class','partition','fixture_id','requested_quantities','budget','claim_scope'}
MUTATE_KEYS={'schema','request_id','idempotency_key','job_id','step','expected_generation'}
CANCEL_KEYS={'schema','request_id','idempotency_key','job_id','expected_generation'}
SPECS=(('HG',1,{}),('C',1,{}),('O',1,{}),('CC',1,{}),
       ('CC',2,{'b_status':'SCHEDULED_MISSING','a_time':.62}),
       ('C',2,{'b_status':'UNAVAILABLE'}),('C',3,{}))


def _strict_ident(value):
    return type(value) is str and IDENT.fullmatch(value) is not None


def _keys(value,keys,code='C3_INVALID_REQUEST_SHAPE'):
    if type(value) is not dict or set(value)!=keys:raise Refusal(code)
    if not _strict_ident(value.get('request_id')) or not _strict_ident(value.get('idempotency_key')):
        raise Refusal('C3_INVALID_REQUEST_OR_IDEMPOTENCY_ID')


def _target_step(index):
    if type(index) is not int or not 0<=index<len(STEPS):raise Refusal('C3_STEP_INDEX_OUT_OF_RANGE')
    return STEPS[index]


class SyntheticService:
    def __init__(self,private_root):
        matrix=c2.read_c1()   # independent source and model SHA validation
        card=next(x for x in matrix['registered_profiles'] if x['profile_id']==PROFILE)
        self.card_sha=card['registered_card_sha256']
        self.profile=PROFILE
        portfolio=c2.build_portfolio()
        frozen=c2.read_pinned_portfolio() if hasattr(c2,'read_pinned_portfolio') else None
        if frozen is None:
            f=c1.SOURCE_ROOT/'release/P1_C2_PORTFOLIO_CONTRACT.json'
            if f.is_symlink() or not f.is_file():raise Refusal('C3_PORTFOLIO_LOCK_MISSING')
            frozen=json.loads(f.read_text('utf8'))
        if portfolio!=frozen:raise Refusal('C3_PORTFOLIO_NOT_SOURCE_PINNED')
        self.portfolio_sha=c2.digest(frozen)
        self.policies=op._policies()
        self.store=Store(private_root,profile_id=PROFILE,model_sha=self.card_sha,
                         contract_sha=self.portfolio_sha)

    def _validate_create(self,req):
        _keys(req,CREATE_KEYS)
        if req['schema']!=SCHEMA or req['profile_id']!=PROFILE or req['model_digest']!=self.card_sha:
            raise Refusal('C3_UNREGISTERED_PROFILE_OR_MODEL')
        if req['source_class']!=SOURCE_CLASS or req['partition']!=PARTITION or req['fixture_id']!=FIXTURE:
            raise Refusal('C3_REAL_OR_UNADMITTED_SOURCE_REFUSED')
        if type(req['requested_quantities']) is not list or req['requested_quantities']!=list(QUANTITIES):
            raise Refusal('C3_UNSUPPORTED_QUANTITY_SET')
        if req['claim_scope']!='PRIVATE_SOFT_ONLY_ABSTAIN':raise Refusal('C3_CLAIM_PROMOTION_REFUSED')
        budget=req['budget']
        if type(budget) is not dict or set(budget)!={'max_native_events','deadline_ns'}:
            raise Refusal('C3_INVALID_BUDGET_CONTRACT')
        if type(budget['max_native_events']) is not int or budget['max_native_events']!=7:
            raise Refusal('C3_EXACT_SYNTHETIC_EVENT_BUDGET_REQUIRED')
        # Relative to local non-trusted wall time. This is a soft admission deadline,
        # not a measured computation or kernel-enforced resource bound.
        deadline=budget['deadline_ns']
        now=time.time_ns()
        if type(deadline) is not int or not now+1_000_000_000<=deadline<=now+86_400_000_000_000:
            raise Refusal('C3_LOCAL_DEADLINE_INVALID')
        return deadline

    def make_request(self,request_id='request-1',idempotency_key='create-1',deadline_ns=None):
        if deadline_ns is None:deadline_ns=time.time_ns()+3_600_000_000_000
        return {'schema':SCHEMA,'request_id':request_id,'idempotency_key':idempotency_key,
                'profile_id':PROFILE,'model_digest':self.card_sha,
                'source_class':SOURCE_CLASS,'partition':PARTITION,'fixture_id':FIXTURE,
                'requested_quantities':list(QUANTITIES),
                'budget':{'max_native_events':7,'deadline_ns':deadline_ns},
                'claim_scope':'PRIVATE_SOFT_ONLY_ABSTAIN'}

    def submit(self,req):
        deadline=self._validate_create(req)
        job_id,new=self.store.create(req,sha(req),create_key=req['idempotency_key'],deadline_ns=deadline)
        state=self.store.status(job_id)
        return {'schema':'FFBBP_P1_C3_JOB_ACCEPTED_V1','job_id':job_id,
                'new':new,'state':state['status'],'generation':state['generation'],
                'profile_id':PROFILE,'model_digest':self.card_sha,
                'source_revision_ids':{},'partition':PARTITION,
                'budget_scope':'SEVEN_SYNTHETIC_NATIVE_EVENTS_ONLY',
                'posterior_scope':'SYNTHETIC_SOFT_ONLY','numerical_status':'NOT_YET_COMPUTED',
                'refusal_reason':None,'superseded_by':None,
                'claim_ceiling':CLAIM,'real_source_permissions':0,'audit_head':state['audit_head']}

    def _validate_mutation(self,req,job_id,step):
        _keys(req,MUTATE_KEYS)
        if req['schema']!=STEP_SCHEMA or req['job_id']!=job_id or not JOB_RE.fullmatch(job_id):
            raise Refusal('C3_WRONG_JOB_OR_MUTATION_SCHEMA')
        if req['step']!=step or step not in STEPS:
            raise Refusal('C3_SOURCE_ACTION_OR_STEP_NOT_ADMITTED')
        if type(req['expected_generation']) is not int or not 0<=req['expected_generation']<=6:
            raise Refusal('C3_INVALID_EXPECTED_GENERATION')

    def mutation_request(self,job_id,step,expected_generation,request_id=None,idempotency_key=None):
        return {'schema':STEP_SCHEMA,'job_id':job_id,'step':step,
                'request_id':request_id or 'request-'+str(expected_generation),
                'idempotency_key':idempotency_key or 'step-'+str(expected_generation),
                'expected_generation':expected_generation}

    def native_path(self,job_id):
        if not JOB_RE.fullmatch(job_id):raise Refusal('C3_UNKNOWN_JOB')
        state=self.store.get(job_id)
        p=self.store.root/state['native_path']
        if p.parent.is_symlink() or p.is_symlink() or p.parent.resolve()!=p.parent.absolute():
            raise Refusal('C3_NATIVE_JOURNAL_SYMLINK_OR_PATH_SWAP')
        if p.parent.stat().st_mode & 0o077:
            raise Refusal('C3_NATIVE_JOURNAL_DIR_NOT_PRIVATE')
        return p

    def native_owner(self,job_id):
        rp,rh,p,ph=self.policies
        path=self.native_path(job_id)
        return gateway.open_owner(PROFILE,path,create=not path.exists(),
                                  review_policy=rp,review_sha=rh,
                                  product_policy=p,product_sha=ph)

    @staticmethod
    def issue(step):
        index=STEPS.index(step)
        family,revision,opts=SPECS[index]
        return native.issue(family,revision,
                  signer=authority.test_signer_only() if family=='CC' else None, **opts)

    def native_generation(self,job_id):
        p=self.native_path(job_id)
        if not p.exists():return 0
        uri='file:'+urllib.parse.quote(str(p.resolve()))+'?mode=ro'
        with closing(sqlite3.connect(uri,uri=True)) as db:
            return db.execute('SELECT COUNT(*) FROM events').fetchone()[0]

    def _assert_native_latest(self,job_id,step,expected_generation):
        path=self.native_path(job_id)
        uri='file:'+urllib.parse.quote(str(path.resolve()))+'?mode=ro'
        with closing(sqlite3.connect(uri,uri=True)) as db:
            r=db.execute('SELECT body FROM events WHERE generation=?',(expected_generation+1,)).fetchone()
        if r is None:raise Refusal('C3_MISSING_NATIVE_COMMIT')
        actual=json.loads(r[0]);expected=self.issue(step).record()
        if actual!=expected:raise Refusal('C3_NATIVE_SOURCE_STEP_CONTENT_SUBSTITUTION')

    def readback(self,job_id,*,include_coordinates=False):
        path=self.native_path(job_id)
        if not path.is_file():raise Refusal('C3_NATIVE_JOURNAL_MISSING')
        result=op.inspect(path,full=True,include_coordinates=include_coordinates)
        if result['real_source_admitted'] is not False or result['claim']!=CLAIM:
            raise Refusal('C3_SOURCE_OR_CLAIM_PROMOTION')
        return result

    def step(self,job_id,req,step):
        self._validate_mutation(req,job_id,step)
        digest=sha(req)
        prev=self.store.reserve(job_id,step=step,request_key=req['idempotency_key'],
                       input_sha=digest,expected_generation=req['expected_generation'])
        if prev is not None:return prev
        start=time.perf_counter_ns()
        # A crash between native commit and job-ledger settlement leaves an
        # intentionally fenced PENDING state. Recovery re-verifies exact source
        # and complete posterior, not just the declared generation number.
        try:
            owner=self.native_owner(job_id)
            item=self.issue(step)
            rp,rh,p,ph=self.policies
            admission=product.make_receipt(item,p,ph)
            result=owner.commit(item,review.fixture_reviews(item),
                        admission_receipt=admission,
                        expected_generation=req['expected_generation'])
            if result['generation']!=req['expected_generation']+1 or result.get('reviewed') is not True:
                raise Refusal('C3_NATIVE_COMMIT_NOT_INDEPENDENTLY_REVIEWED')
            self._assert_native_latest(job_id,step,req['expected_generation'])
            verified=self.readback(job_id)
            if verified['generation']!=result['generation']:
                raise Refusal('C3_NATIVE_READBACK_GENERATION_CHANGED')
            return self.store.finish(job_id,step=step,request_key=req['idempotency_key'],
                    input_sha=digest,native_generation=verified['generation'],
                    native_joint_sha=verified['full_joint_content_sha256'],
                    wall_ns=time.perf_counter_ns()-start)
        except BaseException:
            # Do not call mark_retry here: the native COMMIT may have succeeded.
            # The explicit recover operation inspects the true committed state.
            raise

    def recover(self,job_id):
        j=self.store.get(job_id)
        if j['status']!='PENDING_NATIVE' or j['pending_step'] is None:
            return {'status':'NO_PENDING_WORK','job_id':job_id,'generation':j['generation'],
                    'claim_ceiling':CLAIM}
        step=j['pending_step'];native_gen=self.native_generation(job_id)
        if native_gen==j['generation']:
            state=self.store.mark_retry(job_id,step)
            return {'status':'NO_NATIVE_COMMIT_RETRY_REQUIRED','job_id':job_id,
                    'state':state,'generation':j['generation'],'claim_ceiling':CLAIM}
        if native_gen!=j['generation']+1:
            self.store.quarantine(job_id,'UNEXPECTED_NATIVE_GENERATION')
            raise Refusal('C3_UNEXPECTED_NATIVE_HISTORY_QUARANTINED')
        try:
            self._assert_native_latest(job_id,step,j['generation'])
            checked=self.readback(job_id)
            if checked['generation']!=native_gen:raise Refusal('C3_RECOVERY_NATIVE_READBACK_CHANGED')
        except Exception:
            self.store.quarantine(job_id,'INDEPENDENT_RECOVERY_MISMATCH')
            raise
        return self.store.finish(job_id,step=step,request_key=j['pending_key'],
              input_sha=j['pending_sha'],native_generation=native_gen,
              native_joint_sha=checked['full_joint_content_sha256'],wall_ns=0,recovered=True)

    def cancel(self,job_id,req):
        _keys(req,CANCEL_KEYS)
        if req['schema']!=STEP_SCHEMA or req['job_id']!=job_id or not JOB_RE.fullmatch(job_id):
            raise Refusal('C3_CANCEL_SCHEMA_INVALID')
        if type(req['expected_generation']) is not int:raise Refusal('C3_INVALID_EXPECTED_GENERATION')
        return self.store.cancel(job_id,req['idempotency_key'],sha(req),req['expected_generation'])

    def status(self,job_id):
        s=self.store.status(job_id)
        return {'schema':'FFBBP_P1_C3_JOB_STATUS_V1','job_id':job_id,'state':s['status'],
                'generation':s['generation'],'expected_next_step':(
                    STEPS[s['generation']] if s['generation']<7 and s['status'] in ('ACTIVE','QUEUED') else None),
                'pending_step':s['pending_step'],'cancel_requested':bool(s['cancel_requested']),
                'source_revision_ids':self.source_revisions(s['generation']),
                'profile_id':PROFILE,'model_digest':self.card_sha,'partition':PARTITION,
                'posterior_scope':'SYNTHETIC_SOFT_ONLY','numerical_status':'SCOPED_INDEPENDENT_REPLAY_ONLY',
                'spent_native_steps':s['spent_native_steps'],
                'budget_max_native_events':7,'last_native_wall_ns':s['last_native_wall_ns'],
                'refusal_reason':None,'superseded_by':None,
                'audit_head':s['audit_head'],'claim_ceiling':CLAIM,'real_source_permissions':0}

    @staticmethod
    def source_revisions(generation):
        mapping={}
        for i in range(generation):
            f,revision,_=SPECS[i];mapping[f]=revision
        return {k:mapping[k] for k in sorted(mapping)}

    def posterior(self,job_id,*,generation=None):
        job=self.store.get(job_id)
        if job['status'] in ('PENDING_NATIVE','QUARANTINED'):
            raise Refusal('C3_PENDING_OR_QUARANTINED_POSTERIOR')
        if job['generation']<4:raise Refusal('C3_COMPLETE_SOURCE_FAMILIES_REQUIRED')
        target=job['generation'] if generation is None else generation
        if type(target) is not int or target<4 or target>job['generation']:
            raise Refusal('C3_UNAUTHORIZED_REVISION_VIEW')
        latest=self.readback(job_id,include_coordinates=(target==job['generation']))
        if latest['generation']!=job['generation']:
            raise Refusal('C3_STORE_NATIVE_GENERATION_DRIFT')
        if target==job['generation']:
            posterior=latest['posterior'];posterior_hash=latest['full_joint_content_sha256']
        else:
            path=self.native_path(job_id)
            uri='file:'+urllib.parse.quote(str(path.resolve()))+'?mode=ro'
            with closing(sqlite3.connect(uri,uri=True)) as db:
                r=db.execute('SELECT full_joint_json,full_joint_sha FROM p1_d24bc_binding WHERE generation=?',
                             (target,)).fetchone()
            if r is None or r[0] is None or sha(r[0])!=r[1]:raise Refusal('C3_SUPERSEDED_SNAPSHOT_MISSING')
            posterior=json.loads(r[0]);posterior_hash=r[1]
        if posterior.get('coordinate_count')!=10000 or len(posterior.get('coordinates',[]))!=10000:
            raise Refusal('C3_FULL_SOFT_POSTERIOR_REQUIRED')
        return {'schema':'FFBBP_P1_C3_POSTERIOR_VIEW_V1','job_id':job_id,
                'generation':target,'latest_generation':job['generation'],
                'revision_status':'CURRENT' if target==job['generation'] else 'SUPERSEDED',
                'model_digest':self.card_sha,'source_revision_ids':self.source_revisions(target),
                'posterior':posterior,'full_soft_posterior_coordinates':10000,
                'posterior_content_sha256':posterior_hash,
                'independent_native_replay':latest['independent_referee'],
                'profile_id':PROFILE,'posterior_scope':'SYNTHETIC_SOFT_ONLY',
                'numerical_status':'INDEPENDENT_REPLAY_CHECKED_NOT_SCIENTIFICALLY_QUALIFIED',
                'refusal_reason':None,
                'superseded_by':job['generation'] if target<job['generation'] else None,
                'real_source_permissions':0,'claim_ceiling':CLAIM}

    def replay(self,job_id):
        j=self.store.get(job_id)
        if j['status'] in ('PENDING_NATIVE','QUARANTINED'):
            raise Refusal('C3_PENDING_NATIVE_REPLAY_REFUSED')
        if j['generation']==0:
            return {'job_id':job_id,'generation':0,'status':'NO_NATIVE_EVENTS_TO_REPLAY',
                    'claim_ceiling':CLAIM}
        checked=self.readback(job_id)
        if checked['generation']!=j['generation']:
            raise Refusal('C3_NATIVE_GENERATION_DIVERGES_FROM_JOB')
        if checked['full_joint_content_sha256']!=j['last_joint_sha']:
            raise Refusal('C3_NATIVE_POSTERIOR_CONTENT_CHANGED')
        return {'schema':'FFBBP_P1_C3_INTERNAL_REPLAY_V1','job_id':job_id,
                'generation':j['generation'],'status':'INTERNAL_REPLAY_VERIFIED',
                'active_source_revisions':checked['active_source_revisions'],
                'full_joint_coordinates_recomputed':checked['independent_referee'].get('full_joint_coordinates_recomputed'),
                'native_posterior_sha256':checked['full_joint_content_sha256'],
                'external_no_refit_validation':'NOT_PERFORMED',
                'profile_id':PROFILE,'model_digest':self.card_sha,
                'source_revision_ids':self.source_revisions(j['generation']),
                'posterior_scope':'SYNTHETIC_SOFT_ONLY',
                'numerical_status':'SCOPED_INDEPENDENT_REPLAY_ONLY',
                'refusal_reason':None,'superseded_by':None,
                'real_source_permissions':0,'claim_ceiling':CLAIM}

    def claims(self,job_id):
        j=self.store.get(job_id)
        return {'schema':'FFBBP_P1_C3_CLAIM_DECISION_V1','job_id':job_id,
                'generation':j['generation'],'status':'SOFT_ONLY_ABSTAIN',
                'allowed':['SYNTHETIC_INTERNAL_POSTERIOR_INSPECTION','SOURCE_REVISION_REPLAY'],
                'denied':['REAL_SOURCE_INFERENCE','ACTOR_IDENTIFICATION','HARD_ASSOCIATION',
                          'CAUSAL_FIELD_IDENTIFICATION','FULL_PROGRAMME_RELEASE'],
                'external_rights_verified':False,'physical_clock_measured':False,
                'profile_id':PROFILE,'model_digest':self.card_sha,
                'source_revision_ids':self.source_revisions(j['generation']),
                'posterior_scope':'SYNTHETIC_SOFT_ONLY','numerical_status':'NOT_FULLY_QUALIFIED',
                'refusal_reason':'C3_NO_REAL_OR_HARD_CLAIM_AUTHORITY','superseded_by':None,
                'independent_admin_enrolled':False,'claim_ceiling':CLAIM}

    def evidence(self,job_id):
        j=self.store.status(job_id)
        return {'schema':'FFBBP_P1_C3_JOB_EVIDENCE_V1','job_id':job_id,
                'generation':j['generation'],'model_digest':self.card_sha,
                'audit_head':j['audit_head'],'audit_head_externally_anchored':False,
                'native_posterior_sha256':j['last_joint_sha'],
                'native_revision_ids':self.source_revisions(j['generation']),
                'offline_replay_available':j['generation']>0 and j['status']!='PENDING_NATIVE',
                'source_authentication':'LOCAL_PUBLIC_FIXTURE_ONLY',
                'profile_id':PROFILE,'source_revision_ids':self.source_revisions(j['generation']),
                'posterior_scope':'SYNTHETIC_SOFT_ONLY','numerical_status':'SCOPED_EVIDENCE_ONLY',
                'refusal_reason':None,'superseded_by':None,'claim_ceiling':CLAIM,
                'release_claim':CLAIM}

    def profiles(self):
        return {'schema':'FFBBP_P1_C3_SERVICE_PROFILES_V1',
                'runnable':[{'profile_id':PROFILE,'registered_card_sha256':self.card_sha,
                 'source_class':'SYNTHETIC','partition':PARTITION,'fixture_id':FIXTURE,
                 'native_events':len(STEPS),'production_qualified':False}],
                'target_portfolio_profiles':11,'target_profiles_runnable':0,
                'real_source_permissions':0,'claim_ceiling':CLAIM}
