"""Append-only P1 synthetic source-admission journal for the reviewed D24BD owner.

Each signed synthetic event, factor/full posterior, role review, guarded proposal,
source/clock contract and checkpoint shares one SQLite transaction. The only
admitted new profile is a synthetic test fixture. No real-source permission.
"""
from __future__ import annotations
from contextlib import closing
from hashlib import sha256
from pathlib import Path
import json

from . import d24bd_admission as review
from . import d24bc_signed_journal as journal
from . import p1_d24bd_reviewed_owner as previous
from . import p1_product_admission_v1 as product

SCHEMA='FFBBP_P1_ATOMIC_PRODUCT_SOURCE_GATE_V1'
PROFILE_ID=product.PROFILE_ID
Refusal=product.Refusal


def _sha(s):return sha256(s.encode('utf-8')).hexdigest()


class P1ProductAdmittedOwner(previous.P1D24BDReviewedOwner):
    """New journal type; old D24BD/N29/D24BC journals stay immutable."""
    def __init__(self,path,review_policy,product_policy,*,review_sha,product_sha):
        product.validate_policy(product_policy,product_sha)
        self.product_policy=json.loads(previous.canonical(product_policy))
        self.product_sha=product_sha
        self._product_ready=False
        path=Path(path)
        fresh=not path.exists()
        super().__init__(path,review_policy,expected_policy_sha256=review_sha)
        with closing(self._db()) as db:
            db.execute('BEGIN IMMEDIATE')
            exists=db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='p1_product_admission' ").fetchone()
            if fresh and not exists:
                ptxt=previous.canonical(self.product_policy)
                db.execute('''CREATE TABLE p1_product_authority(
                   id INTEGER PRIMARY KEY CHECK(id=1),
                   policy_json TEXT NOT NULL,policy_sha TEXT NOT NULL,
                   profile_id TEXT NOT NULL,underlying_digest TEXT NOT NULL)''')
                db.execute('''INSERT INTO p1_product_authority VALUES(1,?,?,?,?)''',
                   (ptxt,_sha(ptxt),PROFILE_ID,self.product_policy['underlying_profile_digest']))
                db.execute('''CREATE TABLE p1_product_admission(
                   generation INTEGER PRIMARY KEY,
                   event_body_sha TEXT NOT NULL,
                   receipt_json TEXT NOT NULL,receipt_sha TEXT NOT NULL,
                   policy_sha TEXT NOT NULL)''')
                db.execute('''CREATE TRIGGER p1_product_receipt_required BEFORE INSERT ON checkpoints
                   WHEN NEW.generation>0 BEGIN SELECT CASE WHEN NOT EXISTS(
                    SELECT 1 FROM p1_product_admission a WHERE a.generation=NEW.generation
                      AND a.event_body_sha=(SELECT e.body_sha FROM events e WHERE e.generation=NEW.generation)
                      AND a.policy_sha=(SELECT policy_sha FROM p1_product_authority WHERE id=1)
                    ) THEN RAISE(ABORT,'P1_PRODUCT_ADMISSION_MISSING') END; END''')
                for tab in ('p1_product_authority','p1_product_admission'):
                    for op in ('UPDATE','DELETE'):
                        db.execute('''CREATE TRIGGER immutable_%s_%s BEFORE %s ON %s
                            BEGIN SELECT RAISE(ABORT,'P1_PRODUCT_ADMISSION_IMMUTABLE'); END'''
                            %(tab,op.lower(),op,tab))
            elif not exists:
                db.execute('ROLLBACK')
                raise Refusal('OLD_PROFILE_JOURNAL_CANNOT_SILENTLY_UPGRADE')
            db.execute('COMMIT')
        self._product_ready=True
        self.verify_product()

    def _replay(self,db):
        state=super()._replay(db)
        if not self._product_ready:return state
        active,n,tip,_=state
        expected=self.product_policy
        auth=db.execute('''SELECT policy_json,policy_sha,profile_id,underlying_digest
                           FROM p1_product_authority WHERE id=1''').fetchone()
        ptxt=previous.canonical(expected)
        if (auth!=(ptxt,_sha(ptxt),PROFILE_ID,expected['underlying_profile_digest']) or
            db.execute('SELECT COUNT(*) FROM p1_product_authority').fetchone()[0]!=1):
            raise Refusal('P1_PRODUCT_POLICY_AUTHORITY_CHANGED')
        events=db.execute('SELECT generation,body,body_sha FROM events ORDER BY generation').fetchall()
        rows=db.execute('''SELECT generation,event_body_sha,receipt_json,receipt_sha,policy_sha
                           FROM p1_product_admission ORDER BY generation''').fetchall()
        if len(rows)!=n or len(events)!=n:
            raise Refusal('P1_PRODUCT_ADMISSION_MISSING_OR_EXTRA_GENERATION')
        for (gen,body,bsha),(g,sha,receipt,receipt_sha,psha) in zip(events,rows):
            if (gen!=g or bsha!=sha or psha!=self.product_sha or _sha(receipt)!=receipt_sha):
                raise Refusal('P1_PRODUCT_ADMISSION_BROKEN_CROSSLINK')
            evt=journal.Revision.parse(json.loads(body),self.trust)
            product.validate_receipt(evt,json.loads(receipt),expected,self.product_sha)
        return state

    def verify_product(self):
        v=self.verify_bd()
        return {**v,'product_schema':SCHEMA,'product_profile_id':PROFILE_ID,
                'real_source_admission':'DENIED_PENDING_INDEPENDENT_EXTERNAL_ENROLLMENT',
                'clock_calibration':'SYNTHETIC_DECLARED_ONLY',
                'product_receipts_verified':v['generation']}

    def commit(self,evt,reviews,*,admission_receipt,expected_generation,fail_at=None):
        if type(expected_generation)!=int or expected_generation<0:
            raise Refusal('INVALID_EXPECTED_GENERATION')
        if not isinstance(evt,journal.Revision) or evt.kind!=previous.parent.KIND:
            raise Refusal('P1_PRODUCT_SHARED_CONTINUOUS_REVISION_REQUIRED')
        product.validate_receipt(evt,admission_receipt,self.product_policy,self.product_sha)
        review.admit(evt,reviews,self.policy,expected_policy_sha256=self.policy_sha)
        worker=previous._guarded_worker(evt)
        body=previous.canonical(evt.record());bodysha=_sha(body)
        reviews_txt=previous.canonical(reviews)
        worker_txt=previous.canonical(worker) if worker is not None else None
        receipt_txt=previous.canonical(admission_receipt)
        with closing(self._db()) as db:
            db.execute('BEGIN IMMEDIATE')
            try:
                active,n,tip,_=self._replay(db)
                old=active.get(evt.family)
                if old and evt.revision==old.revision:
                    prior=db.execute('''SELECT r.review_json,a.receipt_json
                        FROM p1_d24bd_reviews r JOIN p1_product_admission a
                         ON r.generation=a.generation WHERE r.generation=(
                          SELECT MAX(generation) FROM events
                          WHERE json_extract(body,'$.family')=?)''',(evt.family,)).fetchone()
                    if old.record()==evt.record() and prior==(reviews_txt,receipt_txt):
                        db.execute('ROLLBACK')
                        return {'idempotent':True,**self.verify_product()}
                    raise Refusal('CONFLICTING_ADMISSION_OR_REVISION')
                if n!=expected_generation:raise Refusal('STALE_ADMISSION_COMMIT')
                if evt.revision!=(old.revision+1 if old else 1) or evt.supersedes!=(old.revision if old else None):
                    raise Refusal('BAD_SOURCE_REVISION_CHAIN')
                last=max((x.event_epoch for x in active.values()),default=evt.event_epoch)
                if last-evt.event_epoch>self.lag:raise Refusal('REVISION_OUTSIDE_REPLAY_LAG')
                fresh={**active,evt.family:evt}
                gen=n+1;tip2=journal.tip_hash(gen,tip,body)
                projection=previous.canonical(previous.parent.project(fresh,gen,tip2,self.trust))
                joint=previous.parent.full_joint(fresh,self.trust)
                joint_txt=previous.canonical(joint) if joint is not None else None
                snap=previous.canonical(journal.snapshot(fresh,previous.parent.KIND,self.trust))
                if fail_at:fail_at('AFTER_PREPARE')
                db.execute('INSERT INTO events VALUES(?,?,?,?,?)',(gen,body,bodysha,tip,tip2))
                if fail_at:fail_at('AFTER_EVENT')
                db.execute('INSERT INTO p1_d24bc_binding VALUES(?,?,?,?,?,?,?)',(
                    gen,bodysha,projection,_sha(projection),joint_txt,
                    _sha(joint_txt) if joint_txt is not None else None,
                    previous.parent.model_profile().identity))
                if fail_at:fail_at('AFTER_P1_BINDING')
                db.execute('INSERT INTO p1_d24bd_reviews VALUES(?,?,?,?,?,?,?)',(
                    gen,bodysha,reviews_txt,_sha(reviews_txt),self.policy_sha,
                    worker_txt,_sha(worker_txt) if worker_txt is not None else None))
                if fail_at:fail_at('AFTER_DUAL_REVIEW')
                db.execute('INSERT INTO p1_product_admission VALUES(?,?,?,?,?)',(
                    gen,bodysha,receipt_txt,_sha(receipt_txt),self.product_sha))
                if fail_at:fail_at('AFTER_PRODUCT_ADMISSION')
                db.execute('INSERT INTO checkpoints VALUES(?,?,?)',(gen,snap,_sha(snap)))
                if fail_at:fail_at('AFTER_CHECKPOINT')
                db.execute('COMMIT')
                if fail_at:fail_at('AFTER_COMMIT')
            except BaseException:
                if db.in_transaction:db.execute('ROLLBACK')
                raise
        # No caller-overridable reviewer. Failed review returns failure, leaving the
        # already committed complete transaction on disk for independent recovery.
        from tools.verify_p1_product_admission_independent import verify
        independent=verify(self.path,self.policy,self.policy_sha,
                          self.product_policy,self.product_sha,full=True)
        if independent['generations']!=gen:
            raise Refusal('INDEPENDENT_ADMISSION_REVIEW_GENERATION_CHANGED')
        return {'idempotent':False,'generation':gen,'tip_sha256':tip2,
                'reviewed':True,'admission_receipt_sha256':_sha(receipt_txt),
                'profile_id':PROFILE_ID,'real_source_authorized':False,
                'independent_review':independent}
