"""P1 bridge: one *new*, source-pinned D24BB shared-discrete-clock H/G/C/O law.

PRIVATE / SOFT_ONLY / synthetic model only.  Separate model from N29.
D24BB's *original* 4-source posterior owner is preserved.  This extension
adds one atomic contract row and the COMPLETE 10k-coordinate posterior to
EACH joint checkpoint.  The clock event at recorded t=.5 is NOT an extra
physical transition; O's reported t=2 observes terminal S1, not S2.

This DB does not gain N31 signatures, N34 worker isolation, or independently
administered trust from being source-pinned and SHA-linked.
"""
from __future__ import annotations
from dataclasses import asdict, dataclass
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
import json, math, sqlite3
from contextlib import closing

from . import d24ba_native_joint as base, d24bb_registered_clock as clock
from . import d24bb_clock_journal as inherited
from .p1_f001_contracts import (SourceDescriptor, PhysicalEpoch, OpportunityRecord,
    EpochBundle, EpochRegistry, FactorLedger, FactorManifest, ModelProfile, digest)

SCHEMA='FFBBP_P1_D24BB_CROSS_EPOCH_FACTOR_OWNER_V1'
PROFILE_ID='D24BB_SHARED_DISCRETE_CLOCK_HGCO_V1'
KIND='SHARED_CLOCK'
CLOCK_LAW='D24BB_SHARED_CLOCK_TWO_EPOCH_PRIOR_2_5_3_5'
TARGET='PRIVATE_SOFT_ONLY_SYNTHETIC_NOT_OPERATIONAL'
MODULE_PINS={
    'd24ba_native_joint.py':'4f9c3627cb764bb6d93a51518088a23c50afb0c24ee2a4e5c598f43a3250d690',
    'd24bb_registered_clock.py':'5cb607d63b0ba34660194a24d0cba87a255d94e3c5a807f636cda9c05f32d934',
    'd24bb_clock_journal.py':'15e062e1eed8f5aad8566ada16c5a07ed04aaae5a178c2403310a408ffbea960',
    'p1_f001_contracts.py':'f8e4bac67a462053a70c7e81f07de78122ffd261330c3e118da8efd01a2f55c1',
}

class Refusal(inherited.Refusal): pass

def canon(x):return inherited.canonical(x)
def sha(x):return sha256(canon(x).encode()).hexdigest()

def model_profile():
    for filename,expected in MODULE_PINS.items():
        path=Path(__file__).parent/filename
        if not expected or sha256(path.read_bytes()).hexdigest()!=expected:
            raise Refusal('P1_D24BB_MODEL_SOURCE_PIN_MISMATCH:'+filename)
    base.check_source_pins()
    clock.validate_card(KIND,clock.CARDS[KIND])
    return ModelProfile(profile_id=PROFILE_ID,family='JOINT_HGCO',
        source_model_id=clock.CARD_SHA[KIND],
        model_source_sha256=MODULE_PINS['d24bb_registered_clock.py'],
        base_measure_id='H_G_C_O_PLUS_CLOCKED_COUNT_COMPOSITE_REFERENCE',
        prior_law_id='W3_HG_NORMALIZED_S0_AND_W3_K_TRANSITION',
        transition_law_id='W3_TWO_PHYSICAL_STATES_T0_T1_ONLY',
        observation_law_ids=('W3_HG','W4_C_CONDITIONAL_W3_F_U',
                             'W4_O_CONDITIONAL_W3_F_G','D24BB_SHARED_CC_MARKED_COUNT'),
        clock_law_id=CLOCK_LAW,reporting_law_id='D24BB_C_AND_W3_W4_NATIVE_REPORTING',
        acquisition_law_id='FROZEN_SEPARATE_SYNTHETIC_SOURCES_ONLY',
        support_description='two S epochs, terminal O reading at t2, CC latent clock in {0,1}',
        units=(('W3_epoch','integer'),('CC_recorded_time','synthetic_time'),
               ('C_exposure','synthetic_exposure'),('O_reading','synthetic_units')),
        admission_status='SCOPED_SYNTHETIC_REFERENCE',
        target_quantities=('full_W3_path_posterior','shared_clock_posterior',
                          'terminal_H_G_C_marginals','conditional_O_Gaussian_mixture'))


def _records_for_native(fam,case):
    if fam in ('HG','C'):
        for epoch,block in enumerate(case['epochs']):
            for row in block['opportunities']:
                yield epoch,row
    else:
        for row in case['opportunities']:
            yield 1,row  # O reading occurs t=2, conditional on terminal S1.

def _map_status(row,fam):
    st=row['status']
    if st in ('UNAVAILABLE','SCHEDULED_MISSING'):
        return st,None,()
    if st!='ACTIVE':raise Refusal('P1_D24BB_UNKNOWN_NATIVE_STATUS')
    if fam=='O':return 'ACTIVE_MARKED',1,(f"O:{row['sensor']}:reading",)
    n=row.get('count',len(row['marks']))
    if n==0:return 'ACTIVE_EMPTY',0,()
    return 'ACTIVE_MARKED',n,tuple(f'{fam}:{row["sensor"]}:mark:{i}' for i in range(n))

def project(active,generation,tip):
    """Deterministic source->factor ledger.  No likelihood is computed here."""
    if type(generation)!=int or generation<1 or type(tip)!=str or len(tip)!=64:
        raise Refusal('P1_D24BB_BAD_GENERATION_HEAD')
    profile=model_profile();profile.require('SYNTHETIC_REFERENCE')
    ep=EpochRegistry();epochs=[]
    for i in (0,1):
        e=PhysicalEpoch(i,f'D24BB_W3_PHYSICAL_STATE_{i}',CLOCK_LAW,tip)
        ep.admit(EpochBundle(e,()))
        epochs.append(asdict(e))
    if len(ep.transitions())!=2:raise Refusal('P1_D24BB_BAD_TRANSITIONS')
    ledger=FactorLedger(tip)
    source_cards=[];opps=[];root_used=set();clocked=[]
    for fam in ('HG','C','O','CC'):
        if fam not in active:continue
        r=active[fam];r.validate()
        if r.model_kind!=KIND or r.model_card_digest!=clock.CARD_SHA[KIND]:
            raise Refusal('P1_D24BB_CROSS_MODEL_SUBSTITUTION')
        root_digest=r.record()['case_digest']
        source_cards.append(asdict(SourceDescriptor(
            source_id=f'D24BB_NATIVE_SOURCE_{fam}',revision_id=f'{fam}:{r.revision}:{tip}',
            byte_root_sha256=root_digest,source_class='SYNTHETIC',partition='RESEARCH',
            rights_status='UNASSESSED',is_truth_bearing=False)))
        if fam=='CC':
            rows=clock.validate_source(r.case)
            for sensor in ('A','B'):
                row=rows[sensor];raw=row['raw_origin_id']
                if raw is not None:
                    if raw in root_used:raise Refusal('P1_D24BB_DUPLICATE_PHYSICAL_ROOT')
                    root_used.add(raw)
                clocked.append({'sensor':sensor,'raw_event_id':raw,'status':row['status'],
                    'exposure_float64':float(row['exposure']).hex(),
                    'count':row['count'],'mark_count':len(row['marks']),
                    'recorded_time':0.5,'latent_epoch_support':[0,1],
                    'shared_clock_prior':[[2,5],[3,5]],
                    'source_digest':root_digest})
            continue
        by_epoch={}
        for epoch,row in _records_for_native(fam,r.case):
            root=row.get('raw_origin_id',row.get('source_id'))
            if root is not None:
                if root in root_used:raise Refusal('P1_D24BB_DUPLICATE_PHYSICAL_ROOT')
                root_used.add(root)
            status,count,marks=_map_status(row,fam)
            exposure=None
            if fam=='C' and row.get('exposure') is not None:
                exposure=str(Fraction.from_float(float(row['exposure'])))
            o=OpportunityRecord(opportunity_id=f'{fam}:{epoch}:{row["sensor"]}',
                epoch_id=epoch,sensor_id=row['sensor'],channel_id=fam,status=status,
                exposure=exposure,exposure_unit='SYNTHETIC_EXPOSURE' if exposure else None,
                reporting_law_id=f'D24BB_NATIVE_{fam}_REPORTING',clock_law_id=CLOCK_LAW,
                raw_event_id=root,mark_ids=marks,exact_count=count)
            opps.append(asdict(o));by_epoch.setdefault(epoch,[]).append(o)
        for epoch,items in sorted(by_epoch.items()):
            ids=tuple(sorted(o.raw_event_id for o in items if o.raw_event_id is not None))
            if ids:
                ledger.admit(FactorManifest(factor_id=f'D24BB:{fam}:{epoch}',epoch_id=epoch,
                    raw_event_ids=ids,source_revision_id=tip,
                    likelihood_model_id=f'D24BB_NATIVE_{fam}_CONDITIONAL',
                    base_measure_id=base.MEASURES[fam],
                    shared_nuisance_id=(f'W3_FIELD_U_STATE_{epoch}' if fam in ('HG','C') else 'W4_OPERATOR_SHARED_NOISE'),
                    joint_dependency_id=(f'W3_JOINT_S{epoch}' if fam in ('HG','C') else 'W3_TERMINAL_S1_WITH_OPERATOR_X')))
    if set(active)==set(inherited.FAMILIES):
        _eh,_ec,_eo,lineage=base.inspect_bundle({f:active[f].case for f in base.FAMILIES})
        if len(lineage)!=10:raise Refusal('P1_D24BB_NATIVE_SOURCE_LINEAGE_INCOMPLETE')
    cc_roots=tuple(sorted(c['raw_event_id'] for c in clocked if c['raw_event_id'] is not None))
    if set(active)==set(inherited.FAMILIES) and not cc_roots:
        raise Refusal('P1_D24BB_MISSING_CLOCK_ANCHOR')
    return {'schema':SCHEMA,'claim':TARGET,'real_world_qualified':False,
        'model_profile_id':PROFILE_ID,'model_profile_digest':profile.identity,
        'd24bb_clock_card_sha':clock.CARD_SHA[KIND],
        'source_generation':generation,'source_chain_tip_sha':tip,
        'physical_transition_epoch_ids':[0,1],
        'O_reported_t2_conditions_on_state_epoch':1,
        'clocked_t_half_does_not_create_a_transition':True,
        'epochs':epochs,'native_opportunities':sorted(opps,key=lambda x:x['opportunity_id']),
        'clocked_opportunities':clocked,
        'cross_epoch_clock_factor':({'factor_id':'D24BB_CC_JOINT_SHARED_CLOCK',
            'raw_event_ids':list(cc_roots),'clock_support':[0,1],
            'prior_mass':['2/5','3/5'],'conditional_dependency':'S0_S1_JOINT',
            'integrated_at_path_level_before_normalization':True} if cc_roots else None),
        'source_cards':source_cards,'factors':[asdict(x) for x in ledger.snapshot()],
        'factor_commitment':ledger.commitment(),
        'no_derived_proposals_as_evidence':True,
        'model_complete':set(active)==set(inherited.FAMILIES)}


def full_joint(active):
    if set(active)!=set(inherited.FAMILIES):return None
    case={f:active[f].case for f in base.FAMILIES}
    report,joint=clock.calculate(case,active['CC'].case,kind=KIND,return_joint=True)
    rows=[{'s0':list(k[0]),'s1':list(k[1]),'probability_binary64_hex':float(p).hex()}
          for k,p in sorted(joint.items())]
    if len(rows)!=10000 or abs(math.fsum(float.fromhex(r['probability_binary64_hex']) for r in rows)-1)>5e-12:
        raise Refusal('P1_D24BB_INCOMPLETE_JOINT')
    return {'schema':SCHEMA+'_FULL_JOINT','model_profile_id':PROFILE_ID,
        'coordinates':rows,'source_digests':report['native_source_sha256'],
        'clock_source_digest':report['extra_raw_clock_source_sha256'],
        'evidence_density_float64_hex':float(report['evidence_density']).hex(),
        'shared_clock_posterior_float64_hex':{k:float(v).hex() for k,v in report['clock_posterior'].items()},
        'complete_coordinate_count':len(rows),'not_scientific_causality_or_real_calibration':True}


class P1D24BBClockOwner(inherited.ClockPosteriorOwner):
    def __init__(self,path,*,kind=KIND,max_lag_epochs=1):
        if kind!=KIND:raise Refusal('P1_D24BB_PROFILE_IS_SHARED_ONLY')
        model_profile()
        self._p1_active=False
        path=Path(path);is_fresh=not path.exists()
        super().__init__(path,kind=kind,max_lag_epochs=max_lag_epochs)
        with closing(self.connect()) as db:
            db.execute('BEGIN IMMEDIATE')
            row=db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='p1_d24bb_binding'").fetchone()
            if is_fresh and row is None:
                db.execute('''CREATE TABLE p1_d24bb_binding(
                    generation INTEGER PRIMARY KEY, event_body_sha TEXT NOT NULL,
                    projection_json TEXT NOT NULL, projection_sha TEXT NOT NULL,
                    full_joint_json TEXT, full_joint_sha TEXT,
                    model_profile_digest TEXT NOT NULL)''')
                db.execute('''CREATE TRIGGER p1_d24bb_required BEFORE INSERT ON checkpoints
                    WHEN NEW.generation>0 BEGIN SELECT CASE WHEN NOT EXISTS
                    (SELECT 1 FROM p1_d24bb_binding b WHERE b.generation=NEW.generation
                      AND b.event_body_sha=(SELECT body_sha FROM events WHERE generation=NEW.generation))
                    THEN RAISE(ABORT,'P1_D24BB_MISSING_ATOMIC_BINDING') END; END''')
                for v in ('UPDATE','DELETE'):
                    db.execute(f'''CREATE TRIGGER p1_d24bb_no_{v.lower()} BEFORE {v} ON p1_d24bb_binding
                       BEGIN SELECT RAISE(ABORT,'P1_D24BB_IMMUTABLE_BINDING'); END''')
            elif row is None:
                db.execute('ROLLBACK')
                raise Refusal('P1_D24BB_UNBOUND_LEGACY_JOURNAL_REJECTED')
            db.execute('COMMIT')
        self._p1_active=True
        self.verify()

    def _replay(self,db):
        state=super()._replay(db)
        if not self._p1_active:return state
        _last,n,_tip,_snap=state
        evs=db.execute('SELECT generation,body,body_sha,tip_sha FROM events ORDER BY generation').fetchall()
        bindings=db.execute('''SELECT generation,event_body_sha,projection_json,projection_sha,
                            full_joint_json,full_joint_sha,model_profile_digest
                            FROM p1_d24bb_binding ORDER BY generation''').fetchall()
        if len(evs)!=len(bindings):raise Refusal('P1_D24BB_MISSING_HISTORIC_BINDING')
        active={}
        for (gen,body,bsha,tip),row in zip(evs,bindings):
            evt=inherited.Revision.parse(json.loads(body));active[evt.family]=evt
            projection=canon(project(active,gen,tip))
            joint=full_joint(active)
            joint_text=canon(joint) if joint is not None else None
            expected=(gen,bsha,projection,sha256(projection.encode()).hexdigest(),
                      joint_text,sha256(joint_text.encode()).hexdigest() if joint_text else None,
                      model_profile().identity)
            if row!=expected:raise Refusal('P1_D24BB_FACTOR_OR_FULL_POSTERIOR_BINDING_FAILED')
        return state

    def verify_p1(self):
        v=self.verify()
        v['p1_schema']=SCHEMA
        v['profile_id']=PROFILE_ID
        v['full_joint_coordinate_count']=(10000 if set(v['active_families'])==set(inherited.FAMILIES) else 0)
        return v

    def commit(self,evt,*,expected_generation,fail_at=None):
        inherited.strict_int(expected_generation)
        if not isinstance(evt,inherited.Revision):raise Refusal('P1_D24BB_TYPED_EVENT_REQUIRED')
        evt.validate()
        if evt.model_kind!=KIND:raise Refusal('P1_D24BB_CROSS_MODEL_EVENT')
        body=canon(evt.record());bsha=inherited.sha_bytes(body)
        with closing(self.connect()) as db:
            db.execute('BEGIN IMMEDIATE')
            try:
                active,n,tip,_=self._replay(db)
                previous=active.get(evt.family)
                if previous and evt.revision==previous.revision:
                    if evt.record()==previous.record():
                        db.execute('ROLLBACK');return {'idempotent':True,**self.verify_p1()}
                    raise Refusal('P1_D24BB_CONFLICTING_SOURCE_REVISION')
                if n!=expected_generation:raise Refusal('P1_D24BB_STALE_GENERATION')
                if evt.revision!=(previous.revision+1 if previous else 1) or \
                   evt.supersedes!=(previous.revision if previous else None):
                    raise Refusal('P1_D24BB_REVISION_GAP')
                latest=max((r.event_epoch for r in active.values()),default=evt.event_epoch)
                if latest-evt.event_epoch>self.max_lag_epochs:raise Refusal('P1_D24BB_OUTSIDE_LAG')
                newer={**active,evt.family:evt};gen=n+1;newtip=inherited.tip_hash(gen,tip,bsha)
                projection=canon(project(newer,gen,newtip))
                joint=full_joint(newer);joint_text=canon(joint) if joint is not None else None
                snap=canon(inherited.snapshot(newer,self.kind))
                if fail_at:fail_at('AFTER_PREPARE')
                db.execute('INSERT INTO events VALUES (?,?,?,?,?,?,?)',
                           (gen,evt.family,evt.revision,body,bsha,tip,newtip))
                db.execute('INSERT OR REPLACE INTO active VALUES (?,?,?,?,?)',
                           (evt.family,evt.revision,gen,body,bsha))
                db.execute('INSERT INTO p1_d24bb_binding VALUES (?,?,?,?,?,?,?)',
                           (gen,bsha,projection,sha256(projection.encode()).hexdigest(),
                            joint_text,sha256(joint_text.encode()).hexdigest() if joint_text else None,
                            model_profile().identity))
                if fail_at:fail_at('AFTER_P1_BINDING_BEFORE_CHECKPOINT')
                db.execute('INSERT INTO checkpoints VALUES(?,?,?)',
                           (gen,snap,inherited.sha_bytes(snap)))
                if fail_at:fail_at('AFTER_CHECKPOINT_BEFORE_COMMIT')
                db.execute('COMMIT')
                if fail_at:fail_at('AFTER_COMMIT')
            except BaseException:
                if db.in_transaction:db.execute('ROLLBACK')
                raise
        # Fail closed if the committed artifact cannot be checked. Do not return VERIFIED.
        verified=self.verify_p1()
        return {'idempotent':False,'generation':gen,'tip_sha256':newtip,
                'verified':True,'checkpoint':json.loads(snap),
                'p1_contract_sha256':sha256(projection.encode()).hexdigest(),
                'full_joint_sha256':sha256(joint_text.encode()).hexdigest() if joint_text else None,
                'verification':{'generation':verified['generation'],
                                'coordinates':verified['full_joint_coordinate_count']}}
