"""E7-S8B test-only signing roots; cryptographic identity != physical truth."""
import copy,base64,hashlib,json,subprocess,sys
from pathlib import Path
import pytest
from ffbbp.common import Refusal
from ffbbp.e7_s8_b_source_admission import audit_s8b,compare_s8b
from scripts.e7_s8_b_synthetic_generator import build_synthetic_signed,all_unavailable_records
from ffbbp.e7_s8_independent_calibration import audit_calibration,SCHEMA as S8A_SCHEMA
from ffbbp.e7_mechanism_reference import sha
ROOT=Path(__file__).resolve().parents[1]

@pytest.fixture
def setup():
    records=all_unavailable_records()
    trust,dossier=build_synthetic_signed(records,n=4000,run_id='S8B_TEST_NORMAL')
    return records,trust,dossier

def test_signed_complete_source_admission_and_s8a_nondisturbance(setup):
    records,trust,dossier=setup
    x=audit_s8b(records,dossier,trust)
    assert x['status']=='CONDITIONALLY_ADMITTED_PINNED_SIGNED_COMPLETE_ROSTER'
    assert x['blocks']==4 and x['trials']==16000
    assert not x['real_sensor_source_authenticated'] and not x['physical_truth_certified']
    b=compare_s8b(records,dossier,trust)
    assert b['admission']['source_signature_verified']
    assert b['physical_field_class_probability'] is not None
    assert b['calibration']['status']=='NOT_REJECTED_CONDITIONAL'
    assert b['s8_conditional_decision']==b['unmodified_s6_decision']
    assert b['claim']=='SOFT_ONLY'

def test_weak_sensor_rejected_conditionally(setup):
    records,_,_=setup
    trust,dossier=build_synthetic_signed(records,n=4000,correct_numerator=4,
                                         run_id='S8B_WEAK')
    b=compare_s8b(records,dossier,trust)
    assert b['calibration']['status']=='ABSTAIN_BELOW_SUPPORTED_CALIBRATION'
    assert b['s8_conditional_decision']=='ABSTAIN_BELOW_SUPPORTED_CALIBRATION'
    assert len(b['calibration']['out_of_support_blocks'])==4

def test_missing_or_selected_trials_abstain(setup):
    records,_,_=setup
    for style in ('drop_failures','drop_every_seventh'):
        trust,dossier=build_synthetic_signed(records,n=4000,correct_numerator=4,
                run_id='S8B_'+style,missing_style=style)
        x=audit_s8b(records,dossier,trust)
        assert x['status']=='ABSTAIN_MISSING_OR_SELECTED_CALIBRATION_TRIALS'
        assert len(x['missing_blocks'])==4
        b=compare_s8b(records,dossier,trust)
        assert b['physical_field_class_probability'] is None
        assert b['s8_conditional_decision']==x['status']

def test_missing_source_or_trust_fails_closed(setup):
    records,trust,dossier=setup
    assert compare_s8b(records,None,trust)['s8_conditional_decision']=='ABSTAIN_MISSING_PINNED_SOURCE_EVIDENCE'
    assert compare_s8b(records,dossier,None)['s8_conditional_decision']=='ABSTAIN_MISSING_PINNED_SOURCE_EVIDENCE'

def test_calibration_support_claim_is_never_authenticated(setup):
    records,trust,dossier=setup
    trust=copy.deepcopy(trust);trust['synthetic_test_only']=False
    b=compare_s8b(records,dossier,trust)
    assert b['admission']['source_signature_verified']
    assert b['calibration']['source_mode']=='DECLARED_EXTERNAL_UNVERIFIED'
    assert b['source_authenticity_realworld']=='NOT_ESTABLISHED'
    assert not b['external_stimulus_truth_certified']

def test_tamper_one_measurement_response_refuses_signature(setup):
    records,trust,dossier=setup
    a=copy.deepcopy(dossier);a['measurements']['blocks'][0]['response_b64']='AA=='
    with pytest.raises(Refusal,match='signature'):audit_s8b(records,a,trust)

def test_forged_label_refuses_signature(setup):
    records,trust,dossier=setup
    a=copy.deepcopy(dossier);a['stimuli']['blocks'][0]['stimulus_b64']='AA=='
    with pytest.raises(Refusal,match='signature'):audit_s8b(records,a,trust)

def test_signatures_not_swappable_across_roles(setup):
    records,trust,dossier=setup
    a=copy.deepcopy(dossier)
    a['signatures']['collector'],a['signatures']['scheduler']=a['signatures']['scheduler'],a['signatures']['collector']
    with pytest.raises(Refusal,match='signature'):audit_s8b(records,a,trust)

def test_precommit_schedule_is_separate_from_signature(setup):
    records,trust,dossier=setup
    a=copy.deepcopy(trust);a['expected_schedule_sha256']='0'*64
    with pytest.raises(Refusal,match='precommit'):audit_s8b(records,dossier,a)

def test_observation_source_binding_rejects_changes(setup):
    records,trust,dossier=setup
    new=copy.deepcopy(records);new[0]['physical_probes'][0]=0
    with pytest.raises(Refusal,match='observation/source'):audit_s8b(new,dossier,trust)

def test_unknown_keys_and_oracle_injection_refused(setup):
    records,trust,dossier=setup
    a=copy.deepcopy(dossier);a['hidden_mechanism']='physical_field'
    with pytest.raises(Refusal,match='strict'):audit_s8b(records,a,trust)
    a=copy.deepcopy(trust);a['oracle_truth']=True
    with pytest.raises(Refusal,match='strict'):audit_s8b(records,dossier,a)

def test_key_role_collisions_refused(setup):
    records,trust,dossier=setup
    a=copy.deepcopy(trust);a['roles']['collector']['public_key_hex']=a['roles']['scheduler']['public_key_hex']
    with pytest.raises(Refusal,match='distinct'):audit_s8b(records,dossier,a)

def test_untrusted_source_declarations_never_certified(setup):
    records,trust,dossier=setup
    a=copy.deepcopy(dossier)
    a['schedule']['design']['nonselective_fixed_roster_declared']=False
    # Without the signing key any post hoc change is rejected, not treated as evidence.
    with pytest.raises(Refusal,match='signature'):audit_s8b(records,a,trust)

def test_selection_censoring_can_fool_unchecked_s8a_but_not_s8b(setup):
    records,_,_=setup
    trust,dossier=build_synthetic_signed(records,n=4000,
      correct_numerator=4,missing_style='drop_failures',run_id='S8B_BIASED_4000')
    assert audit_s8b(records,dossier,trust)['status']=='ABSTAIN_MISSING_OR_SELECTED_CALIBRATION_TRIALS'
    # Deliberately wrong method: throw away failures and advertise 1600/1600.
    invalid={'schema':S8A_SCHEMA,'mode':'DECLARED_EXTERNAL_UNVERIFIED',
        'observations_sha256':sha(records),
        'calibration_source_id':'ANY_STATED_INDEPENDENT_SOURCE',
        'observation_sensor_ids':{'physical_probe':'A','environment_probe':'B'},
        'design':dict(known_true_stimulus_independently_declared=True,
            fixed_trial_schedule=True,iid_within_epoch_blocks_declared=True,
            constant_gain_within_epoch_block_declared=True,calibration_selection_known=True),
        'blocks':[{'epoch':t,'sensor':s,'correct':1600,'trials':1600}
                  for t in range(2) for s in ('physical_probe','environment_probe')]}
    assert audit_calibration(records,invalid)['status']=='NOT_REJECTED_CONDITIONAL'

def test_undersized_signed_complete_trial_blocks_still_refused_by_s8a(setup):
    records,_,_=setup
    t,d=build_synthetic_signed(records,n=1000,run_id='S8B_1000',correct_numerator=4)
    assert audit_s8b(records,d,t)['status']=='CONDITIONALLY_ADMITTED_PINNED_SIGNED_COMPLETE_ROSTER'
    assert compare_s8b(records,d,t)['calibration']['status']=='ABSTAIN_BELOW_SUPPORTED_CALIBRATION'

def test_separate_cli_requires_external_trust_file(setup,tmp_path):
    records,trust,dossier=setup
    (tmp_path/'obs.json').write_text(json.dumps(records))
    (tmp_path/'signed.json').write_text(json.dumps(dossier))
    (tmp_path/'trust.json').write_text(json.dumps(trust))
    dest=tmp_path/'out.json'
    p=subprocess.run([sys.executable,'-m','ffbbp','e7-s8-source-admission',
        '--observations-json',str(tmp_path/'obs.json'),
        '--signed-calibration-json',str(tmp_path/'signed.json'),
        '--pinned-trust-json',str(tmp_path/'trust.json'),
        '--out',str(dest)],cwd=ROOT,capture_output=True,text=True,timeout=50)
    assert p.returncode==0,p.stderr
    d=json.loads(dest.read_text());assert d['claim']=='SOFT_ONLY'
    assert d['admission']['status']=='CONDITIONALLY_ADMITTED_PINNED_SIGNED_COMPLETE_ROSTER'
    assert d['source_authenticity_realworld']=='NOT_ESTABLISHED'
    # A forged trust registry cannot borrow the different schedule precommit.
    spoof=copy.deepcopy(trust);spoof['expected_schedule_sha256']='f'*64
    (tmp_path/'trust.json').write_text(json.dumps(spoof))
    p=subprocess.run([sys.executable,'-m','ffbbp','e7-s8-source-admission',
        '--observations-json',str(tmp_path/'obs.json'),
        '--signed-calibration-json',str(tmp_path/'signed.json'),
        '--pinned-trust-json',str(tmp_path/'trust.json'),
        '--out',str(dest)],cwd=ROOT,capture_output=True,text=True,timeout=50)
    assert p.returncode!=0

# Additional negative cases signed by intentionally public synthetic test keys.
def _test_resign(dossier,roles):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from scripts.e7_s8_b_synthetic_generator import DOM,can,h
    run=dossier['schedule']['run_id']
    for role in roles:
        priv=Ed25519PrivateKey.from_private_bytes(hashlib.sha256((run+'/'+role+'/TEST_ONLY').encode()).digest())
        section={'scheduler':'schedule','stimulus':'stimuli','collector':'measurements'}[role]
        sig=priv.sign(DOM+role.encode()+b'\x00'+can(dossier[section]).encode())
        dossier['signatures'][role]=base64.b64encode(sig).decode()


def test_signed_outside_window_is_not_accepted(setup):
    records,trust,dossier=setup
    altered=copy.deepcopy(dossier)
    altered['measurements']['blocks'][0]['captured_start_utc']='2026-10-14T22:00:00Z'
    altered['measurements']['blocks'][0]['captured_end_utc']='2026-10-14T22:01:00Z'
    _test_resign(altered,['collector'])
    with pytest.raises(Refusal,match='outside precommitted window'):
        audit_s8b(records,altered,trust)


def test_complete_but_false_signed_sampling_declaration_forces_abstention(setup):
    from scripts.e7_s8_b_synthetic_generator import h
    records,trust,dossier=setup
    alt=copy.deepcopy(dossier)
    alt['schedule']['design']['nonselective_fixed_roster_declared']=False
    trust=copy.deepcopy(trust)
    trust['expected_schedule_sha256']=h(alt['schedule'])
    alt['stimuli']['schedule_sha256']=h(alt['schedule'])
    alt['measurements']['schedule_sha256']=h(alt['schedule'])
    alt['measurements']['stimuli_sha256']=h(alt['stimuli'])
    _test_resign(alt,['scheduler','stimulus','collector'])
    assert audit_s8b(records,alt,trust)['status']=='ABSTAIN_UNSUPPORTED_SOURCE_SAMPLING_ASSUMPTIONS'


def test_signed_recorded_response_in_missing_trial_rejected(setup):
    records,_,_=setup
    trust,d=build_synthetic_signed(records,run_id='SIGNED_MISSING_RECORD',
       missing_style='drop_every_seventh')
    altered=copy.deepcopy(d)
    original=base64.b64decode(altered['measurements']['blocks'][0]['response_b64'])
    q=bytearray(original);q[0]|=1 # bit zero is scheduled missing
    altered['measurements']['blocks'][0]['response_b64']=base64.b64encode(q).decode()
    _test_resign(altered,['collector'])
    with pytest.raises(Refusal,match='response bit recorded where opportunity missing'):
        audit_s8b(records,altered,trust)
