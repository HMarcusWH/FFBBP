"""Additive F001/P1 contract pilots; no inference, publication, or security qualification."""
from dataclasses import replace
import pytest
from ffbbp.p1_f001_contracts import (
    SourceDescriptor, PhysicalEpoch, OpportunityRecord, EpochBundle,
    FactorManifest, FactorLedger, ModelProfile, Refusal, digest,
    exposure_fraction, canonical_bytes, SCHEMA,
)

SRC='a'*64

def op(status='ACTIVE_MARKED', **changes):
    kw=dict(opportunity_id='op-1',epoch_id=0,sensor_id='camera-1',channel_id='rgb',
            status=status,exposure='1/2',exposure_unit='s',
            reporting_law_id='reporting-known',clock_law_id='clock-exact',
            raw_event_id='frame-1',mark_ids=('m1',),exact_count=1,
            censored_lower_bound=None)
    if status != 'ACTIVE_MARKED':
        kw.update(raw_event_id='frame-1' if status!='UNAVAILABLE' else None,
                  mark_ids=(),exact_count=None,censored_lower_bound=None)
    if status=='ACTIVE_CENSORED':kw['censored_lower_bound']=2
    kw.update(changes)
    return OpportunityRecord(**kw)


def factor(fid='f1',**kw):
    return replace(FactorManifest(fid,0,('frame-1',),'sr1','likelihood-H','finite-set-Janossy'),**kw)


def profile(**kw):
    return replace(ModelProfile(profile_id='n29-reference',family='JOINT_HGCO',source_model_id='N29_SOURCE_V1',
           model_source_sha256=SRC,base_measure_id='finite-counting-with-gaussian-O',
           prior_law_id='prior-frozen',transition_law_id='T2-shared-state',
           observation_law_ids=('H','C','O'),clock_law_id='clock-exact',
           reporting_law_id='N29-status',acquisition_law_id='acq-fixed',
           support_description='two epochs <=2 labels and conditional 2D O',
           units=(('time','epoch'),('O','units')),
           admission_status='SCOPED_SYNTHETIC_REFERENCE',
           target_quantities=('full_joint','evidence')),
           **kw)

def denies(exc,code):assert exc.value.code==code


def test_canonical_deterministic_order():
    assert canonical_bytes({'a':1,'b':2})==canonical_bytes({'b':2,'a':1})
    assert digest({'a':1,'b':2})==digest({'b':2,'a':1})


def test_float_source_bits_separated():
    assert canonical_bytes({'x':0.0})!=canonical_bytes({'x':-0.0})
    assert digest({'x':0.5})!=digest({'x':0.5000000000000001})

@pytest.mark.parametrize('bad', [float('nan'),float('inf'),-float('inf')])
def test_nonfinite_denied(bad):
    with pytest.raises(Refusal) as e:canonical_bytes({'v':bad})
    denies(e,'NONFINITE_VALUE')


def test_fraction_reduced_and_exact():
    assert str(exposure_fraction('10/20'))=='1/2'
    assert exposure_fraction('0')==0

@pytest.mark.parametrize('bad',['-1','0.2','nan','1/0','01','1e5','',12])
def test_exposure_invalid(bad):
    with pytest.raises(Refusal) as e:exposure_fraction(bad)
    denies(e,'EXPOSURE_INVALID')


def test_exact_epoch_and_multiple_sensors_one_transition():
    a=PhysicalEpoch(0,'2026-10-28T00:00:00','clock-exact','sr1')
    b=EpochBundle(a,(op(),replace(op(),opportunity_id='op-2',sensor_id='camera-2',raw_event_id='frame-2')))
    assert b.epoch.epoch_id==0 and len(b.opportunities)==2


def test_epoch_mismatch_denied():
    with pytest.raises(Refusal) as e:EpochBundle(PhysicalEpoch(1,'t','clock-exact','sr1'),(op(),))
    denies(e,'CLOCK_OR_EPOCH_MISMATCH')


def test_clock_mismatch_denied():
    with pytest.raises(Refusal) as e:EpochBundle(PhysicalEpoch(0,'t','clock-x','sr1'),(op(),))
    denies(e,'CLOCK_OR_EPOCH_MISMATCH')


def test_duplicate_opportunity_denied():
    with pytest.raises(Refusal) as e:EpochBundle(PhysicalEpoch(0,'t','clock-exact','sr1'),(op(),op()))
    denies(e,'DUPLICATE_OPPORTUNITY')


def test_missingness_statuses_do_not_merge():
    v=[op('UNAVAILABLE'),op('SCHEDULED_MISSING'),op('UNKNOWN_AVAILABILITY'),op('ACTIVE_EMPTY')]
    assert len({digest(x.__dict__) for x in v})==4
    assert v[0].raw_event_id is None and v[-1].raw_event_id is not None

@pytest.mark.parametrize('status', ['UNAVAILABLE','SCHEDULED_MISSING','UNKNOWN_AVAILABILITY'])
def test_missingness_cannot_create_mark(status):
    with pytest.raises(Refusal) as e:op(status,mark_ids=('truth',))
    denies(e,'MISSINGNESS_CONFLATED')


def test_unavailable_cannot_claim_active_empty_source():
    with pytest.raises(Refusal) as e:op('UNAVAILABLE',raw_event_id='wrong')
    denies(e,'MISSINGNESS_CONFLATED')


def test_active_empty_cannot_claim_positive_count():
    with pytest.raises(Refusal) as e:op('ACTIVE_EMPTY',exact_count=1)
    denies(e,'INVALID_STATUS')


def test_active_marked_count_parity():
    with pytest.raises(Refusal) as e:op('ACTIVE_MARKED',exact_count=2)
    denies(e,'INVALID_STATUS')


def test_censored_event_is_not_fabricated_two_marks():
    v=op('ACTIVE_CENSORED');assert v.censored_lower_bound==2 and v.exact_count is None and not v.mark_ids


def test_censored_event_cannot_carry_exact_count():
    with pytest.raises(Refusal) as e:op('ACTIVE_CENSORED',exact_count=2)
    denies(e,'INVALID_STATUS')

@pytest.mark.parametrize('over',[(2,None), (None,2)])
def test_zero_exposure_positive_disallowed(over):
    count,censor=over
    with pytest.raises(Refusal) as e:
        op('ACTIVE_CENSORED' if censor is not None else 'ACTIVE_MARKED', exposure='0',exact_count=count,
           mark_ids=('m1','m2') if count==2 else (), censored_lower_bound=censor)
    denies(e,'ZERO_EXPOSURE_CONTRADICTION')


def test_unknown_exposure_not_fabricated_zero():
    v=op('SCHEDULED_MISSING',exposure=None,exposure_unit=None)
    assert v.exposure is None


def test_distinct_likelihoods_on_same_image_not_independent():
    ledger=FactorLedger('sr1');ledger.admit(factor())
    with pytest.raises(Refusal) as e:ledger.admit(factor('f2', likelihood_model_id='derived-reid'))
    denies(e,'DUPLICATE_EVIDENCE')


def test_duplicate_factor_even_different_event_denied():
    ledger=FactorLedger('sr1');ledger.admit(factor())
    with pytest.raises(Refusal) as e:ledger.admit(factor(raw_event_ids=('frame-2',)))
    denies(e,'DUPLICATE_FACTOR')


def test_source_revision_mismatch_denied():
    ledger=FactorLedger('sr1')
    with pytest.raises(Refusal) as e:ledger.admit(factor(source_revision_id='sr2'))
    denies(e,'STALE_REVISION')


def test_shared_nuisance_requires_joint_dependency():
    with pytest.raises(Refusal) as e:factor(shared_nuisance_id='clock-nuisance')
    denies(e,'DEPENDENCE_UNMODELED')


def test_shared_nuisance_cannot_get_independent_second_model():
    l=FactorLedger('sr1');l.admit(factor(shared_nuisance_id='shared',joint_dependency_id='joint-law-A'))
    with pytest.raises(Refusal) as e:l.admit(factor('f2',raw_event_ids=('frame-2',),shared_nuisance_id='shared',joint_dependency_id='joint-law-B'))
    denies(e,'DEPENDENCE_UNMODELED')


def test_licensed_conditional_shared_nuisance_pair():
    l=FactorLedger('sr1');l.admit(factor(shared_nuisance_id='shared',joint_dependency_id='joint-law-A'))
    l.admit(factor('f2',raw_event_ids=('frame-2',),shared_nuisance_id='shared',joint_dependency_id='joint-law-A'))
    assert len(l.snapshot())==2


def test_factor_ledger_commit_independent_admission_order():
    a=factor();b=factor('f2',raw_event_ids=('frame-2',))
    x=FactorLedger('sr1');x.admit(a);x.admit(b)
    y=FactorLedger('sr1');y.admit(b);y.admit(a)
    assert x.commitment()==y.commitment()


def test_truth_partition_rejection():
    with pytest.raises(Refusal) as e:SourceDescriptor('s','r',SRC,'ORACLE','CONFIRM','UNASSESSED',is_truth_bearing=True)
    denies(e,'EVALUATION_LEAKAGE')


def test_real_source_needs_rights_and_calibration():
    with pytest.raises(Refusal) as e:SourceDescriptor('s','r',SRC,'REAL','CONFIRM','UNASSESSED')
    denies(e,'SOURCE_NOT_ADMITTED')
    assert SourceDescriptor('s','r',SRC,'REAL','CONFIRM','GRANTED',calibration_id='c1').source_class=='REAL'


def test_source_hash_rejects_invalid_digest():
    with pytest.raises(Refusal) as e:SourceDescriptor('s','r','not-sha','SYNTHETIC','TRAIN','GRANTED')
    denies(e,'INVALID_DIGEST')


def test_model_digest_changes_with_law():
    p=profile();assert p.identity!=replace(p,prior_law_id='different').identity
    assert p.identity!=replace(p,clock_law_id='clock-error').identity
    assert p.identity!=replace(p,source_model_id='N29_alt').identity


def test_target_cannot_be_promoted_to_real():
    p=profile();assert p.require('SYNTHETIC_REFERENCE')
    with pytest.raises(Refusal) as e:p.require('REAL_WORLD')
    denies(e,'PROFILE_NOT_QUALIFIED')


def test_unqualified_research_law_does_not_satisfy_exact_reference():
    p=profile(admission_status='RESEARCH_ONLY')
    with pytest.raises(Refusal) as e:p.require('SYNTHETIC_REFERENCE')
    denies(e,'PROFILE_NOT_QUALIFIED')


def test_invalid_unit_rejected():
    with pytest.raises(Refusal) as e:profile(units=(('time','epoch'),('time','seconds')))
    denies(e,'INVALID_CONTRACT')


def test_invalid_family_rejected():
    with pytest.raises(Refusal) as e:profile(family='X')
    denies(e,'INVALID_CONTRACT')


def test_schema_identity_static():assert SCHEMA=='FFBBP_P1_CONTRACT_V0_1'


def test_two_sensors_at_one_time_are_one_transition():
    from ffbbp.p1_f001_contracts import EpochRegistry
    e=PhysicalEpoch(0,'t0','exact-clock','sr1')
    reg=EpochRegistry()
    reg.admit(EpochBundle(e,()))
    reg.admit(EpochBundle(e,()))
    assert len(reg.transitions())==1


def test_same_time_cannot_become_two_transitions():
    from ffbbp.p1_f001_contracts import EpochRegistry
    reg=EpochRegistry()
    reg.admit(EpochBundle(PhysicalEpoch(0,'t0','clock','sr1'),()))
    with pytest.raises(Refusal) as e:reg.admit(EpochBundle(PhysicalEpoch(1,'t0','clock','sr1'),()))
    denies(e,'DUPLICATE_PHYSICAL_TRANSITION')


def test_same_epoch_cannot_change_physical_clock():
    from ffbbp.p1_f001_contracts import EpochRegistry
    reg=EpochRegistry()
    reg.admit(EpochBundle(PhysicalEpoch(0,'t0','clock','sr1'),()))
    with pytest.raises(Refusal) as e:reg.admit(EpochBundle(PhysicalEpoch(0,'t1','clock','sr1'),()))
    denies(e,'PHYSICAL_TIME_REDEFINITION')
