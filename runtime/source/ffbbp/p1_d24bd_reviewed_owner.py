"""P1/D24BD: synthetic dual-reviewed source + guarded C/O proposals in one owner.

Additive extension of P1/D24BC. The *mathematical* profile remains the original
shared continuous-T W3/W4 law: attestations and verified worker proposals are
provenance/control metadata, never additional independent likelihood factors.
All signer and reviewer keys are publicly reproducible test fixtures.
"""
from __future__ import annotations
from contextlib import closing
from hashlib import sha256
from pathlib import Path
import json,sqlite3

from . import d24bd_admission as adm
from . import d24bd_worker_guard as guard
from . import d24ba_isolated_ports as ports
from . import d24bc_signed_journal as journal
from . import p1_d24bc_continuous_owner as parent

SCHEMA='FFBBP_P1_D24BD_ATOMIC_DUAL_REVIEW_GUARDED_PROFILE_V1'
PROFILE_ID='D24BD_DUAL_REVIEWED_SHARED_CONTINUOUS_HGCO_SYNTHETIC_V1'
CLAIM='PRIVATE_SOFT_ONLY_TEST_FIXTURE_KEYS_LIMITED_SYSCALL_GUARD'
INHERITED_SOURCE_PINS={
 'ffbbp/d24bd_admission.py':'1e56ab9b04ecc6004622c5634e9198944158cfccdc72a40d5a7ed191f9381d42',
 'ffbbp/d24bd_worker_guard.py':'a5884459f29c9fef720c06eb33e1ef07e26f693afd3ed1b3179bf155c4add0ad',
 'scripts/d24bd_guarded_worker.py':'75553cf3c29d77c6543ff7de76fbfa517c00aef8596b99508ad2d202301a7c0b',
 'ffbbp/p1_d24bc_continuous_owner.py':'363d9c9d1e2808d09e8748e94a455a182222e358ba99d661202ac7c309372cca',
}
Refusal=parent.Refusal

def refuse(message):raise Refusal(message)
def canonical(value):return parent.canonical(value)
def sha_text(value):return sha256(value.encode()).hexdigest()

def reviewed_profile(policy,sha):
    base=Path(__file__).resolve().parents[1]
    for path,want in INHERITED_SOURCE_PINS.items():
        if sha256((base/path).read_bytes()).hexdigest()!=want:
            refuse('INHERITED_PROFILE_SOURCE_PIN_MISMATCH:'+path)
    adm.validate_policy(policy,expected_sha256=sha)
    p=parent.model_profile()
    if p.profile_id!=parent.PROFILE_ID or p.source_model_id!=parent.clock.MODEL_SHA[parent.KIND]:
        refuse('unexpected inherited mathematical target')
    return {'schema':SCHEMA,'profile_id':PROFILE_ID,'underlying_math_profile_id':p.profile_id,
            'underlying_math_profile_digest':p.identity,'inherited_source_pins':INHERITED_SOURCE_PINS,
            'underlying_clock_model_digest':parent.clock.MODEL_SHA[parent.KIND],
            'policy_digest':sha,'admission':'SYNTHETIC_TEST_FIXTURE_ONLY',
            'worker_guard':guard.SCHEMA,
            'worker_security':'PINNED_POSTIMPORT_SECCOMP_DENYLIST_C_O_ONLY',
            'not_a_new_likelihood':True,'real_rights_admitted':False,
            'empirically_calibrated_clock':False,'externally_independent_custody':False,
            'not_full_host_or_worker_isolation':True,'claim':CLAIM}

def _guarded_worker(evt):
    if evt.family not in ('C','O'):return None
    got=guard.guarded_factor(evt.family,evt.case)
    if not got.get('native_reference_checked') or got.get('security_scope')!='LIMITED_KERNEL_SYSCALL_DENIAL_ONLY':
        refuse('native factor proposal did not pass limited guard')
    if got.get('claim')!=guard.CLAIM or got['guard_report'].get('policy_id')!=sha256(','.join(guard.DENY).encode()).hexdigest():
        refuse('guard policy mismatch')
    # This parent check is not a signature and does not turn a proposal into an observation.
    ports.verify_proposal(got['factor'],evt.family,evt.case)
    return {'schema':SCHEMA+'_WORKER_RECEIPT',
            'source_case_sha256':adm.digest(evt.case),
            'family':evt.family,'proposal':got['factor'],
            'guard':got['guard_report'],'parent_native_factor_checked':True,
            'proposals_are_not_likelihood_factors':True,
            'not_a_full_sandbox':True}

class P1D24BDReviewedOwner(parent.P1D24BCContinuousOwner):
    """Fresh profile-specific SQLite owner; never migrates an earlier P1 journal."""
    def __init__(self,path,policy,*,expected_policy_sha256, max_lag_epochs=1):
        if type(expected_policy_sha256)!=str:refuse('independently pinned policy digest required')
        self.policy=json.loads(canonical(policy))
        self.policy_sha=expected_policy_sha256
        profile=reviewed_profile(self.policy,self.policy_sha)
        self.profile_card=profile
        self._bd_ready=False
        path=Path(path);is_new=not path.exists()
        # Probe actual host policy, not merely the worker's claimed flag.
        probe=guard.probe_guard()
        if any(x!='EPERM' for x in probe['probes'].values()):refuse('kernel guard probe not enforced')
        self.guard_probe=probe
        trust=adm.trust_registry(self.policy,expected_sha256=self.policy_sha)
        super().__init__(path,kind=parent.KIND,trust_registry=trust,max_lag_epochs=max_lag_epochs)
        with closing(self._db()) as db:
            db.execute('BEGIN IMMEDIATE')
            exists=db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='p1_d24bd_reviews'").fetchone()
            if is_new and not exists:
                db.execute('''CREATE TABLE p1_d24bd_authority(
                    id INTEGER PRIMARY KEY CHECK(id=1), policy_json TEXT NOT NULL,
                    policy_sha TEXT NOT NULL, profile_json TEXT NOT NULL,
                    profile_sha TEXT NOT NULL,guard_probe_json TEXT NOT NULL)''')
                db.execute('''CREATE TABLE p1_d24bd_reviews(
                    generation INTEGER PRIMARY KEY,
                    event_body_sha TEXT NOT NULL,
                    review_json TEXT NOT NULL,review_sha TEXT NOT NULL,
                    policy_sha TEXT NOT NULL,
                    worker_json TEXT, worker_sha TEXT)''')
                auth_s=canonical(self.policy);profile_s=canonical(profile)
                db.execute('INSERT INTO p1_d24bd_authority VALUES(1,?,?,?,?,?)',
                    (auth_s,sha_text(auth_s),profile_s,sha_text(profile_s),canonical(probe)))
                db.execute('''CREATE TRIGGER p1_bd_review_required BEFORE INSERT ON checkpoints
                    WHEN NEW.generation>0 BEGIN SELECT CASE WHEN NOT EXISTS(
                       SELECT 1 FROM p1_d24bd_reviews r WHERE r.generation=NEW.generation
                       AND r.event_body_sha=(SELECT e.body_sha FROM events e WHERE e.generation=NEW.generation))
                       THEN RAISE(ABORT,'P1_D24BD_MISSING_SIGNED_REVIEWS') END; END''')
                for t in ('p1_d24bd_reviews','p1_d24bd_authority'):
                    for op in ('UPDATE','DELETE'):
                        db.execute(f'''CREATE TRIGGER bd_immutable_{t}_{op.lower()}
                          BEFORE {op} ON {t} BEGIN SELECT RAISE(ABORT,'BD_IMMUTABLE'); END''')
            elif not exists:
                db.execute('ROLLBACK');refuse('legacy P1 journal requires distinct D24BD database')
            db.execute('COMMIT')
        self._bd_ready=True
        self.verify_bd()

    def _replay(self,db):
        state=super()._replay(db)
        if not self._bd_ready:return state
        _current,n,_tip,_snapshot=state
        rows=db.execute('''SELECT generation,event_body_sha,review_json,review_sha,policy_sha,
                          worker_json,worker_sha FROM p1_d24bd_reviews ORDER BY generation''').fetchall()
        events=db.execute('SELECT generation,body,body_sha FROM events ORDER BY generation').fetchall()
        authority=db.execute('''SELECT policy_json,policy_sha,profile_json,profile_sha,guard_probe_json
                               FROM p1_d24bd_authority WHERE id=1''').fetchone()
        ptxt=canonical(self.policy);ctxt=canonical(self.profile_card)
        if authority is None or len(db.execute('SELECT id FROM p1_d24bd_authority').fetchall())!=1 or \
           authority[:4]!=(ptxt,sha_text(ptxt),ctxt,sha_text(ctxt)):
            refuse('pinned P1 BD policy or profile changed')
        pr=json.loads(authority[4]);
        if pr.get('probes')!={k:'EPERM' for k in ('read','stat','socket','spawn','write')} or \
           pr.get('guard',{}).get('policy_id')!=sha256(','.join(guard.DENY).encode()).hexdigest():
            refuse('historical guard test record malformed')
        if len(rows)!=n or len(events)!=n:refuse('missing or extra attested generations')
        for (g,body,bsha),stored in zip(events,rows):
            i,event_sha,reviews,reviewsha,policysha,work,worksha=stored
            if i!=g or event_sha!=bsha or policysha!=self.policy_sha or \
               reviewsha!=sha_text(reviews) or (sha_text(work) if work is not None else None)!=worksha:
                refuse('P1 BD signed review hash/crosslink mismatch')
            evt=journal.Revision.parse(json.loads(body),self.trust)
            review=json.loads(reviews)
            adm.admit(evt,review,self.policy,expected_policy_sha256=self.policy_sha)
            if evt.family in ('C','O'):
                if work is None:refuse('missing guarded C/O proposal')
                w=json.loads(work)
                if set(w)!={'schema','source_case_sha256','family','proposal','guard',
                            'parent_native_factor_checked','proposals_are_not_likelihood_factors','not_a_full_sandbox'} or \
                   w['schema']!=SCHEMA+'_WORKER_RECEIPT' or w['family']!=evt.family or \
                   w['source_case_sha256']!=adm.digest(evt.case) or \
                   w['parent_native_factor_checked'] is not True or \
                   w['proposals_are_not_likelihood_factors'] is not True or \
                   w['not_a_full_sandbox'] is not True or \
                   w['guard'].get('policy_id')!=sha256(','.join(guard.DENY).encode()).hexdigest() or \
                   w['guard'].get('loaded') is not True or w['guard'].get('deny_count',0)<25 or \
                   w['guard'].get('claim')!=guard.CLAIM:
                    refuse('worker evidence source/guard mismatch')
                ports.verify_proposal(w['proposal'],evt.family,evt.case)
            elif work is not None:refuse('unexpected guarded proposal on non C/O family')
        return state

    def verify_bd(self):
        v=self.verify_p1()
        return {**v,'bd_schema':SCHEMA,'bd_profile_id':PROFILE_ID,
                'admitted_real_sources':False,'attestation_fixture_only':True,
                'guard_scope':'LIMITED_SYSCALL_DENIAL_NOT_FULL_SANDBOX'}

    def commit(self,evt,reviews,*,expected_generation,fail_at=None):
        if type(expected_generation)!=int or expected_generation<0:refuse('invalid expected generation')
        if not isinstance(evt,journal.Revision) or evt.kind!=parent.KIND:
            refuse('D24BD shared-T typed source revision required')
        adm.admit(evt,reviews,self.policy,expected_policy_sha256=self.policy_sha)
        worker=_guarded_worker(evt)
        body=canonical(evt.record());bodysha=sha_text(body)
        revtxt=canonical(reviews);wkrtxt=canonical(worker) if worker is not None else None
        with closing(self._db()) as db:
            db.execute('BEGIN IMMEDIATE')
            try:
                active,n,tip,_=self._replay(db)
                old=active.get(evt.family)
                if old and evt.revision==old.revision:
                    oldrev=db.execute('SELECT review_json FROM p1_d24bd_reviews WHERE generation=(SELECT MAX(generation) FROM events WHERE json_extract(body,\'$.family\')=?)',(evt.family,)).fetchone()
                    if old.record()==evt.record() and oldrev is not None and oldrev[0]==revtxt:
                        db.execute('ROLLBACK');return {'idempotent':True,**self.verify_bd()}
                    refuse('conflicting signed review or revision')
                if n!=expected_generation:refuse('stale optimistic generation')
                if evt.revision!=(old.revision+1 if old else 1) or evt.supersedes!=(old.revision if old else None):
                    refuse('incorrect source revision/supersedes')
                last=max((x.event_epoch for x in active.values()),default=evt.event_epoch)
                if last-evt.event_epoch>self.lag:refuse('revision exceeds replay lag')
                fresh={**active,evt.family:evt}
                gen=n+1;tip2=journal.tip_hash(gen,tip,body)
                projection=canonical(parent.project(fresh,gen,tip2,self.trust))
                joint=parent.full_joint(fresh,self.trust)
                jointtxt=canonical(joint) if joint is not None else None
                snap=canonical(journal.snapshot(fresh,parent.KIND,self.trust))
                if fail_at:fail_at('AFTER_PREPARE')
                db.execute('INSERT INTO events VALUES(?,?,?,?,?)',(gen,body,bodysha,tip,tip2))
                if fail_at:fail_at('AFTER_EVENT')
                db.execute('INSERT INTO p1_d24bc_binding VALUES(?,?,?,?,?,?,?)',(gen,bodysha,projection,
                    sha_text(projection),jointtxt,sha_text(jointtxt) if jointtxt is not None else None,
                    parent.model_profile().identity))
                if fail_at:fail_at('AFTER_P1_BINDING')
                db.execute('INSERT INTO p1_d24bd_reviews VALUES(?,?,?,?,?,?,?)',
                    (gen,bodysha,revtxt,sha_text(revtxt),self.policy_sha,wkrtxt,
                     sha_text(wkrtxt) if wkrtxt is not None else None))
                if fail_at:fail_at('AFTER_DUAL_REVIEW')
                db.execute('INSERT INTO checkpoints VALUES(?,?,?)',(gen,snap,sha_text(snap)))
                if fail_at:fail_at('AFTER_CHECKPOINT')
                db.execute('COMMIT')
                if fail_at:fail_at('AFTER_COMMIT')
            except BaseException:
                if db.in_transaction:db.execute('ROLLBACK')
                raise
        # Fail closed when independently scoped review does not finish. The already
        # atomic journal remains on disk for a later independent read-only audit.
        from tools.verify_p1_d24bd_independent import verify
        result=verify(self.path,self.policy,self.policy_sha,full=True)
        if result['generations']!=gen:refuse('independent reviewer generation changed')
        return {'idempotent':False,'generation':gen,'tip_sha256':tip2,
                'signed_reviews_sha256':sha_text(revtxt),'worker_guard_present':worker is not None,
                'reviewed':True,'claim':CLAIM,'independent_review':result}
