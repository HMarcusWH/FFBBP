"""P1 synthetic D24BC continuous-time H/G/C/O journal integration.

Separate normalized model from D24BB's *atomic* two-cell discrete clock.
D24BC integrates true T~Uniform[0,2] at likelihood level (Gaussian Y|T),
then normalizes ONE W3/W4 full history posterior. This P1 extension commits
source/factor/clock lineage and all 10k W3 paths in the *same SQLite transaction*
as the inherited D24BC journal's event/checkpoint. This does not grant real
source identity, trusted clock calibration, off-host custody or N31/N34 authority.
"""
from __future__ import annotations
from dataclasses import asdict
from contextlib import closing
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
import json, math, sqlite3

from . import d24ba_native_joint as base
from . import d24bc_source_authority as auth
from . import d24bc_continuous_clock as clock
from . import d24bc_signed_journal as journal
from .p1_f001_contracts import (SourceDescriptor, PhysicalEpoch, EpochBundle,
        EpochRegistry, OpportunityRecord, FactorManifest, FactorLedger,
        ModelProfile, digest)

SCHEMA='FFBBP_P1_D24BC_CONTINUOUS_CLOCK_ATOMIC_FULL_POSTERIOR_V1'
PROFILE_ID='D24BC_SHARED_CONTINUOUS_GAUSSIAN_TIME_HGCO_V1'
KIND='SHARED_CONTINUOUS_TIME'
CLOCK_LAW='D24BC_T_UNIFORM_0_2_GAUSSIAN_REPORTED_TIMESTAMPS_SHARED'
CLAIM='PRIVATE_SOFT_ONLY_SIGNED_SYNTHETIC_TEST_ONLY'
PINS={
'd24ba_native_joint.py':'4f9c3627cb764bb6d93a51518088a23c50afb0c24ee2a4e5c598f43a3250d690',
'd24bc_source_authority.py':'4fd2db456efb6af916d50eebf6c59de3418e90de2797ea775d6521fc7a75681f',
'd24bc_continuous_clock.py':'7a71d8d9134bc87a76b9b462edef982a16e1a48208b96f86d8bd6d34b8dd9444',
'd24bc_signed_journal.py':'52ad694d6c249e0bb6420fb8a14400ebcbdf0fe36ce84cc4168356709ebcc71d',
'p1_f001_contracts.py':'f8e4bac67a462053a70c7e81f07de78122ffd261330c3e118da8efd01a2f55c1',
}
class Refusal(journal.Refusal): pass

def canonical(x):return auth.stable(x)
def sha_text(s):return sha256(s.encode()).hexdigest()

def model_profile():
    for name,expected in PINS.items():
        if sha256((Path(__file__).parent/name).read_bytes()).hexdigest()!=expected:
            raise Refusal('P1_D24BC_SOURCE_PIN_MISMATCH:'+name)
    base.check_source_pins()
    if clock.MODEL_CARDS[KIND]['source_rights']!='SIGNED_SYNTHETIC_ONLY':
        raise Refusal('P1_D24BC_SOURCE_ROLE_CHANGED')
    return ModelProfile(profile_id=PROFILE_ID,family='JOINT_HGCO',
       source_model_id=clock.MODEL_SHA[KIND],model_source_sha256=PINS['d24bc_continuous_clock.py'],
       base_measure_id='W3_W4_HGCO_PLUS_MARKED_COUNTS_AND_GAUSSIAN_TIMESTAMP_DENSITY',
       prior_law_id='W3_S0_AND_MARKOV_S1_WITH_T_UNIFORM_ON_0_2',
       transition_law_id='W3_PHYSICAL_STATES_S0_S1_ONLY',
       observation_law_ids=('W3_HG_MARKED','W4_C_MARKED_COUNT','W4_O_TERMINAL_GAUSSIAN',
                            'D24BC_SOURCE_SIGNED_SYNTHETIC_MARKED_COUNT_AND_TIMESTAMP'),
       clock_law_id=CLOCK_LAW,
       reporting_law_id='W3_W4_NATIVE_REPORTING_AND_D24BC_SIGNED_CC_REPORTING',
       acquisition_law_id='D24BC_PUBLIC_TEST_KEY_AND_FROZEN_SYNTHETIC_NATIVE_BYTES_ONLY',
       support_description='T continuous uniform [0,2]; S0 for [0,1), S1 for [1,2]; Y|T Gaussian; shared T for A,B; O reported t=2 sees S1',
       units=(('physical_epoch','W3_discrete'),('continuous_T','synthetic_time'),
              ('timestamp_Y','synthetic_time'),('sigma','synthetic_time'),
              ('exposure','synthetic_exposure'),('operator_reading','synthetic_units')),
       admission_status='SCOPED_SYNTHETIC_REFERENCE',
       target_quantities=('full_10000_state_path_posterior_after_integrating_T',
           'shared_continuous_time_bin_posterior','terminal_H_G_C_marginals',
           'O_conditional_Gaussian_mixture'))

def native_rows(fam,case):
    if fam in ('HG','C'):
        for i,b in enumerate(case['epochs']):
            for row in b['opportunities']:yield i,row
    else:
        for row in case['opportunities']:yield 1,row # report t=2, no S2 transition

def native_status(fam,row):
    status=row['status']
    if status in ('UNAVAILABLE','SCHEDULED_MISSING'):return status,None,()
    if status!='ACTIVE':raise Refusal('P1_D24BC_UNKNOWN_SOURCE_STATUS')
    if fam=='O':return 'ACTIVE_MARKED',1,(f'O:{row["sensor"]}:reading',)
    n=row.get('count',len(row.get('marks',())))
    return ('ACTIVE_EMPTY',0,()) if n==0 else ('ACTIVE_MARKED',n,tuple(
                f'{fam}:{row["sensor"]}:mark:{i}' for i in range(n)))

def _clock_descriptor(active):
    """Validated synthetic CC envelope, no source permission transference."""
    r=active['CC']
    if r.kind!=KIND or r.model_digest!=clock.MODEL_SHA[KIND]:
        raise Refusal('P1_D24BC_WRONG_CLOCK_SOURCE_MODEL')
    # Signed validation also occurs in inherited owner using *pinned trust*.
    src=r.case['unsigned_source'];rows={row['sensor']:row for row in src['opportunities']}
    calibration=src['calibration']; auth.validate_calibration(calibration)
    return {'signed_source_sha256':src['source_sha256'],
            'signature_key_id':r.case['attestation']['key_id'],
            'synthetic_source_revision':src['source_revision'],
            'observation_density':'Y_S|T~NORMAL(T,SIGMA_S^2)_WHEN_ACTIVE',
            'true_time_prior':'UNIFORM_0_2_DENSITY_1_2',
            'shared_true_time':True,'time_support':[0,2],
            'state_epochs':[[0,1],[1,2]],
            'calibration_sha256':auth.digest(calibration),
            'sigma_A_float64_hex':float(calibration['sigma_A']).hex(),
            'sigma_B_float64_hex':float(calibration['sigma_B']).hex(),
            'reports':[{'sensor':s,'status':rows[s]['status'],
                   'raw_origin_id':rows[s]['raw_origin_id'],
                   'exposure_float64_hex':float(rows[s]['exposure']).hex(),
                   'timestamp_float64_hex':(float(rows[s]['timestamp']).hex() if rows[s]['timestamp'] is not None else None),
                   'exact_count':rows[s]['count'],
                   'mark_count':len(rows[s]['marks']),
                   'timestamp_likelihood_present':rows[s]['status']=='ACTIVE'} for s in ('A','B')],
            'B_scheduled_missing_has_reporting_likelihood':rows['B']['status']=='SCHEDULED_MISSING',
            'B_unavailable_has_no_observation_factor':rows['B']['status']=='UNAVAILABLE'}

def project(active,generation,tip,trust):
    if type(generation)!=int or generation<1 or type(tip)!=str or len(tip)!=64:
        raise Refusal('P1_D24BC_INVALID_GENERATION')
    profile=model_profile(); profile.require('SYNTHETIC_REFERENCE')
    epochs=EpochRegistry()
    for i in (0,1):
        epochs.admit(EpochBundle(PhysicalEpoch(i,f'W3_S{i}',CLOCK_LAW,tip),()))
    assert len(epochs.transitions())==2
    ledger=FactorLedger(tip);sources=[];native_opps=[];roots=set()
    extra=None
    for fam in journal.FAMILIES:
        if fam not in active:continue
        r=active[fam]
        if r.kind!=KIND or r.model_digest!=clock.MODEL_SHA[KIND]:
            raise Refusal('P1_D24BC_CROSS_LAW_SUBSTITUTION')
        r.validate(trust)
        sources.append(asdict(SourceDescriptor(source_id=f'D24BC_{fam}',
            revision_id=f'{fam}:{r.revision}:{tip}',byte_root_sha256=auth.digest(r.case),
            source_class='SYNTHETIC',partition='RESEARCH',rights_status='UNASSESSED',
            calibration_id=(auth.CALIBRATION_SCHEMA if fam=='CC' else None),
            is_truth_bearing=False)))
        if fam=='CC':
            extra=_clock_descriptor(active)
            active_roots=tuple(sorted(x['raw_origin_id'] for x in extra['reports'] if x['raw_origin_id'] is not None))
            if len(set(active_roots))!=len(active_roots) or set(active_roots)&roots:
                raise Refusal('P1_D24BC_DUPLICATE_CC_ROOT')
            roots.update(active_roots)
            # Epoch 0 is an *administrative* ledger anchor; the likelihood
            # spans BOTH state epochs and integrates T before normalization.
            ledger.admit(FactorManifest(factor_id='D24BC_CC_SHARED_T_JOINT',epoch_id=0,
               raw_event_ids=active_roots,source_revision_id=tip,
               likelihood_model_id='D24BC_INTEGRATED_GAUSSIAN_TIMESTAMP_AND_MARKED_COUNTS',
               base_measure_id=auth.BASE_MEASURE,
               shared_nuisance_id='SHARED_CONTINUOUS_T',
               joint_dependency_id='W3_PHYSICAL_PATH_S0_S1'))
            continue
        grouped={}
        for ep,row in native_rows(fam,r.case):
            raw=row.get('raw_origin_id',row.get('source_id'))
            if raw is not None:
                if raw in roots:raise Refusal('P1_D24BC_DUPLICATE_NATIVE_ROOT')
                roots.add(raw)
            st,cnt,markids=native_status(fam,row)
            exp=row.get('exposure') if fam=='C' else None
            exq=str(Fraction.from_float(float(exp))) if exp is not None else None
            o=OpportunityRecord(opportunity_id=f'{fam}:{ep}:{row["sensor"]}',epoch_id=ep,
                sensor_id=row['sensor'],channel_id=fam,status=st,
                exposure=exq,exposure_unit='SYNTHETIC_EXPOSURE' if exq is not None else None,
                reporting_law_id=f'D24BC_NATIVE_{fam}_REPORTING',clock_law_id=CLOCK_LAW,
                raw_event_id=raw,mark_ids=markids,exact_count=cnt)
            native_opps.append(asdict(o))
            grouped.setdefault(ep,[]).append(raw)
        for ep,raws in grouped.items():
            present=tuple(sorted(set(x for x in raws if x is not None)))
            if not present:continue
            ledger.admit(FactorManifest(factor_id=f'D24BC:{fam}:{ep}',epoch_id=ep,
                raw_event_ids=present,source_revision_id=tip,
                likelihood_model_id=f'D24BC_NATIVE_{fam}_PINNED_CONDITIONAL',
                base_measure_id=base.MEASURES[fam],
                shared_nuisance_id=(f'W3_FIELD_U_EPOCH_{ep}' if fam in ('HG','C') else 'W4_O_JOINT_GAUSSIAN'),
                joint_dependency_id=(f'W3_STATE_{ep}_HG_C' if fam in ('HG','C') else 'W3_TERMINAL_S1_W4_OPERATOR_X')))
    return {'schema':SCHEMA,'claim':CLAIM,'model_profile_id':PROFILE_ID,
            'model_profile_digest':profile.identity,'clock_model_digest':clock.MODEL_SHA[KIND],
            'generation':generation,'source_chain_tip_sha256':tip,
            'physical_transition_epoch_ids':[0,1],'O_reported_t2_conditions_on_S1':True,
            'continuous_T_is_not_a_physical_transition':True,
            't_integrated_before_path_normalization':True,
            'no_derived_proposals_as_independent_evidence':True,
            'cc_factor_epoch_id_is_administrative_only':True,
            'source_cards':sources,'native_opportunities':sorted(native_opps,key=lambda x:x['opportunity_id']),
            'clock_source':extra,'factor_ledger':[asdict(x) for x in ledger.snapshot()],
            'factor_commitment':ledger.commitment(),
            'model_complete':set(active)==set(journal.FAMILIES),
            'not_independent_legal_rights_or_clock_calibration':True}

def full_joint(active,trust):
    if set(active)!=set(journal.FAMILIES):return None
    cases={f:active[f].case for f in base.FAMILIES}
    report,joint=clock.calculate(cases,active['CC'].case,kind=KIND,
                                 trust_registry=trust,return_joint=True)
    rows=[{'s0':list(a),'s1':list(b),'probability_binary64_hex':float(p).hex()}
          for (a,b),p in sorted(joint.items())]
    if len(rows)!=10000 or abs(math.fsum(float.fromhex(x['probability_binary64_hex']) for x in rows)-1)>5e-12:
        raise Refusal('P1_D24BC_NOT_COMPLETE_NORMALIZED_JOINT')
    return {'schema':SCHEMA+'_FULL_JOINT','profile_id':PROFILE_ID,
       'coordinates':rows,'coordinate_count':len(rows),
       'clock_source_sha256':report['source_payload_sha256'],
       'clock_law_card_sha256':report['model_card_sha256'],
       'calibration_sha256':report['calibration_sha256'],
       'conditional_added_evidence_float64_hex':float(report['conditional_added_evidence_density']).hex(),
       'evidence_density_float64_hex':float(report['evidence_density']).hex(),
       'clock_bin_posterior_float64_hex':{k:float(v).hex() for k,v in report['clock_posterior'].items()},
       'continuous_T_has_been_marginalized':True,
       'not_full_continuous_T_posterior':True,'not_real_clock_calibrated':True}

class P1D24BCContinuousOwner(journal.SignedPosteriorOwner):
    def __init__(self,path,*,kind=KIND,trust_registry=None,max_lag_epochs=1):
        if kind!=KIND:raise Refusal('P1_D24BC_SHARED_CLOCK_ONLY_UNREGISTERED_RIVAL')
        model_profile()
        if trust_registry is None:raise Refusal('P1_D24BC_EXPLICIT_TRUST_REGISTRY_REQUIRED')
        self._p1_ready=False
        path=Path(path);fresh=not path.exists()
        super().__init__(path,kind=kind,trust_registry=trust_registry,max_lag_epochs=max_lag_epochs)
        with closing(self._db()) as db:
            db.execute('BEGIN IMMEDIATE')
            exists=db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='p1_d24bc_binding'").fetchone()
            if fresh and not exists:
                db.execute('''CREATE TABLE p1_d24bc_binding(
                    generation INTEGER PRIMARY KEY,
                    event_body_sha TEXT NOT NULL,
                    projection_json TEXT NOT NULL,
                    projection_sha TEXT NOT NULL,
                    full_joint_json TEXT,
                    full_joint_sha TEXT,
                    profile_digest TEXT NOT NULL)''')
                db.execute('''CREATE TRIGGER p1_d24bc_required BEFORE INSERT ON checkpoints
                 WHEN NEW.generation>0 BEGIN SELECT CASE WHEN NOT EXISTS
                  (SELECT 1 FROM p1_d24bc_binding b WHERE b.generation=NEW.generation
                    AND b.event_body_sha=(SELECT body_sha FROM events WHERE generation=NEW.generation))
                 THEN RAISE(ABORT,'P1_D24BC_MISSING_ATOMIC_BINDING') END; END''')
                for operation in ('UPDATE','DELETE'):
                    db.execute(f'''CREATE TRIGGER p1_d24bc_no_{operation.lower()}
                        BEFORE {operation} ON p1_d24bc_binding
                        BEGIN SELECT RAISE(ABORT,'P1_D24BC_IMMUTABLE_BINDING'); END''')
            elif not exists:
                db.execute('ROLLBACK');raise Refusal('P1_D24BC_LEGACY_ONLY_JOURNAL_REFUSED')
            db.execute('COMMIT')
        self._p1_ready=True
        self.verify_p1()

    def _replay(self,db):
        state=super()._replay(db)
        if not self._p1_ready:return state
        _active,n,tip,_snap=state
        evs=db.execute('SELECT generation,body,body_sha,tip_sha FROM events ORDER BY generation').fetchall()
        rows=db.execute('''SELECT generation,event_body_sha,projection_json,projection_sha,
                      full_joint_json,full_joint_sha,profile_digest
                      FROM p1_d24bc_binding ORDER BY generation''').fetchall()
        if len(rows)!=n:raise Refusal('P1_D24BC_MISSING_HISTORICAL_BINDING')
        active={}
        for (g,body,bsha,tiphash),stored in zip(evs,rows):
            r=journal.Revision.parse(json.loads(body),self.trust)
            active[r.family]=r
            projection=canonical(project(active,g,tiphash,self.trust))
            f=full_joint(active,self.trust)
            joint_text=canonical(f) if f is not None else None
            expected=(g,bsha,projection,sha_text(projection),joint_text,
                  sha_text(joint_text) if joint_text is not None else None,
                  model_profile().identity)
            if stored!=expected:raise Refusal('P1_D24BC_COMMIT_CONTENT_REPLAY_MISMATCH')
        return state

    def verify_p1(self):
        v=self.verify()
        v['p1_schema']=SCHEMA
        v['profile_id']=PROFILE_ID
        v['complete_joint_coordinates']=(10000 if v['snapshot']['status']=='JOINT_SYNTHETIC_SOFT_ONLY' else 0)
        return v

    def commit(self,evt,*,expected_generation,fail_at=None):
        if type(expected_generation)!=int or expected_generation<0:
            raise Refusal('P1_D24BC_INVALID_EXPECTED_GENERATION')
        if not isinstance(evt,journal.Revision):raise Refusal('P1_D24BC_TYPED_EVENT_REQUIRED')
        evt.validate(self.trust)
        if evt.kind!=KIND:raise Refusal('P1_D24BC_MODEL_KIND_MISMATCH')
        body=canonical(evt.record());bsha=sha_text(body)
        with closing(self._db()) as db:
            db.execute('BEGIN IMMEDIATE')
            try:
                active,n,tip,_=self._replay(db)
                old=active.get(evt.family)
                if old is not None and evt.revision==old.revision:
                    if evt.record()==old.record():
                        db.execute('ROLLBACK');return {'idempotent':True,**self.verify_p1()}
                    raise Refusal('P1_D24BC_CONFLICTING_REVISION')
                if n!=expected_generation:raise Refusal('P1_D24BC_STALE_GENERATION')
                if evt.revision!=(old.revision+1 if old else 1) or evt.supersedes!=(old.revision if old else None):
                    raise Refusal('P1_D24BC_REVISION_GAP')
                latest=max((r.event_epoch for r in active.values()),default=evt.event_epoch)
                if latest-evt.event_epoch>self.lag:raise Refusal('P1_D24BC_OUTSIDE_REPLAY_LAG')
                new={**active,evt.family:evt}
                gen=n+1;tip2=journal.tip_hash(gen,tip,body)
                projection=canonical(project(new,gen,tip2,self.trust))
                full=full_joint(new,self.trust)
                joint_text=canonical(full) if full is not None else None
                snap=canonical(journal.snapshot(new,KIND,self.trust))
                if fail_at:fail_at('AFTER_PREPARE')
                db.execute('INSERT INTO events VALUES (?,?,?,?,?)',(gen,body,bsha,tip,tip2))
                if fail_at:fail_at('AFTER_EVENT')
                db.execute('INSERT INTO p1_d24bc_binding VALUES (?,?,?,?,?,?,?)',
                    (gen,bsha,projection,sha_text(projection),joint_text,
                     sha_text(joint_text) if joint_text is not None else None,model_profile().identity))
                if fail_at:fail_at('AFTER_P1_BINDING_BEFORE_CHECKPOINT')
                db.execute('INSERT INTO checkpoints VALUES (?,?,?)',(gen,snap,sha_text(snap)))
                if fail_at:fail_at('AFTER_CHECKPOINT_BEFORE_COMMIT')
                db.execute('COMMIT')
            except BaseException:
                if db.in_transaction:db.execute('ROLLBACK')
                raise
        # Independent review is intentionally separate from our own writer/replay.
        from tools.verify_p1_d24bc_independent import verify
        audit=verify(self.path,KIND,self.trust)
        if audit['generations']!=gen:raise Refusal('P1_D24BC_POSTCOMMIT_AUDIT_GENERATION_MISMATCH')
        return {'idempotent':False,'generation':gen,'tip_hash':tip2,
            'p1_projection_sha':sha_text(projection),
            'full_joint_sha':sha_text(joint_text) if joint_text else None,
            'verified':True,'independent_review':audit}
