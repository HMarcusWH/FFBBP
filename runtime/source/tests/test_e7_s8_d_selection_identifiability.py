"""S8-D source-specific tests; all are synthetic, never physical truth proofs."""
import base64,copy,json,subprocess,sys
from fractions import Fraction
from pathlib import Path
import pytest
from ffbbp.common import Refusal
from ffbbp.e7_s8_d_selection_identifiability import (finite_roster_bounds,
    observed_categorical_law,population_identified_interval,
    indistinguishable_selection_pair,audit_s8d)
from ffbbp.e7_s8_b_source_admission import audit_s8b
from scripts.e7_s8_b_synthetic_generator import build_synthetic_signed, all_unavailable_records

ROOT=Path(__file__).resolve().parents[1]

@pytest.mark.parametrize('n,o,k,low,high',[
    (20,10,8,'2/5','9/10'),(100,100,80,'4/5','4/5'),
    (100,0,0,'0','1'),(2,1,0,'0','1/2'),(2,1,1,'1/2','1')])
def test_exact_sharp_finite_bounds(n,o,k,low,high):
    r=finite_roster_bounds(n,o,k)
    assert r['sharp_realized_lower']==low and r['sharp_realized_upper']==high
    assert r['not_population_confidence_interval'] and r['not_verified_physical_truth']

@pytest.mark.parametrize('args',[(0,0,0),(-1,0,0),(12,13,5),(12,6,7),(12,3,-1),(True,1,1),(2.1,1,1)])
def test_bad_roster_is_refused(args):
    with pytest.raises(Refusal):finite_roster_bounds(*args)

def test_sharp_partial_identification_and_pair():
    w=indistinguishable_selection_pair()
    assert w['real_correctness_prevalence_gap']=='3/10'
    assert w['identical_observable_CIM']=={'C':'2/5','I':'1/10','M':'1/2'}
    assert w['population_identified_interval']['lower']=='2/5'
    assert w['population_identified_interval']['upper']=='9/10'
    for t in (1,2,4,8,16):
        a={k:Fraction(v) for k,v in w['physical_law_A'].items()}
        b={k:Fraction(v) for k,v in w['physical_law_B'].items()}
        l1=observed_categorical_law(**a)
        l2=observed_categorical_law(**b)
        for outcome in ('C','I','M'):
            assert l1[outcome]**t==l2[outcome]**t

def test_propensity_bounds_if_externally_assumed():
    C,I=Fraction(2,5),Fraction(1,10)
    d=population_identified_interval(C,I,
              propensity_a=(Fraction(1,2),Fraction(4,5)),
              propensity_b=(Fraction(1,5),Fraction(1,2)))
    assert (d['lower'],d['upper'])==('1/2','4/5')
    # Do not let a model-assumption check purport to authenticate assumptions.
    assert d['external_propensity_envelope_verified'] is False
    d=population_identified_interval(C,I,
              propensity_a=(Fraction(1,2),Fraction(1,2)),
              propensity_b=(Fraction(1,2),Fraction(1,2)))
    assert d['lower']==d['upper']=='4/5'
    with pytest.raises(Refusal):population_identified_interval(C,I,
              propensity_a=(Fraction(9,10),Fraction(1)),
              propensity_b=(Fraction(9,10),Fraction(1)))

@pytest.mark.parametrize('mode',['complete','drop_failures','drop_every_seventh'])
def test_s8b_abstention_never_rehabilitated(mode):
    observations=all_unavailable_records()
    trust,dossier=build_synthetic_signed(observations,run_id='S8D_'+mode,n=1200,
        correct_numerator=4,correct_denominator=10,missing_style=mode)
    old=audit_s8b(observations,dossier,trust)
    d=audit_s8d(observations,dossier,trust)
    assert d['source_s8b_status']==old['status']
    assert d['physical_truth_certified'] is False
    assert d['field_probability'] is None
    assert d['original_s8b_decision_unchanged'] is True
    assert len(d['blocks'])==4
    if mode=='complete':
        assert not d['has_missing']
        assert d['decision']=='REFER_TO_UNCHANGED_S8B_AND_S8C_GATES'
    else:
        assert d['has_missing']
        assert d['decision']=='ABSTAIN_S8B_MISSING_OR_SELECTED_CALIBRATION_TRIALS'
        assert all(Fraction(r['sharp_realized_upper'])>Fraction(r['sharp_realized_lower']) for r in d['blocks'])

def test_tampered_signatures_refused():
    obs=all_unavailable_records()
    trust,dossier=build_synthetic_signed(obs,run_id='S8D_TAMPER',n=1200)
    bad=copy.deepcopy(dossier)
    bad['measurements']['blocks'][0]['response_b64']=base64.b64encode(b'\x00'*150).decode()
    with pytest.raises(Refusal,match='signature'):audit_s8d(obs,bad,trust)

def test_different_observations_refused():
    obs=all_unavailable_records()
    trust,dossier=build_synthetic_signed(obs,run_id='S8D_ORIGIN',n=1200)
    obs2=copy.deepcopy(obs);obs2[0]['environment_probe']=1
    with pytest.raises(Refusal,match='digest'):audit_s8d(obs2,dossier,trust)

def test_no_source_never_runs():
    obs=all_unavailable_records()
    assert not audit_s8d(obs,None,None)['source_signature_verified']
    assert audit_s8d(obs,None,None)['blocks']==[]


def test_complete_signed_fraud_not_physically_certified():
    obs=all_unavailable_records()
    trust,dossier=build_synthetic_signed(obs,run_id='S8D_SIGNED_FRAUD',n=1200,correct_numerator=8)
    d=audit_s8d(obs,dossier,trust)
    assert d['decision']=='REFER_TO_UNCHANGED_S8B_AND_S8C_GATES'
    assert d['real_sensor_calibration_certified'] is False
    assert d['physical_truth_certified'] is False


def test_cli_outputs_signed_marginal_without_field_claim(tmp_path):
    obs=all_unavailable_records()
    trust,dossier=build_synthetic_signed(obs,run_id='S8D_CLI',n=1200,correct_numerator=4,missing_style='drop_failures')
    args=[]
    for label,obj in [('observations',obs),('signed_source',dossier),('trust',trust)]:
        file=tmp_path/(label+'.json');file.write_text(json.dumps(obj))
        args.extend(['--'+label.replace('_','-')+'-json',str(file)])
    dest=tmp_path/'result.json'
    p=subprocess.run([sys.executable,'-m','ffbbp','e7-s8-missingness-identifiability',*args,'--out',str(dest)],cwd=ROOT,capture_output=True,text=True,timeout=90)
    assert p.returncode==0,p.stderr
    r=json.loads(dest.read_text())
    assert r['decision']=='ABSTAIN_S8B_MISSING_OR_SELECTED_CALIBRATION_TRIALS'
    assert r['exact_nonidentifiability_reference']['real_correctness_prevalence_gap']=='3/10'
    assert r['field_probability'] is None

@pytest.mark.parametrize('outcome',[(0,0,0),(1,1,1),(Fraction(1,2),Fraction(1,3),Fraction(2,3))])
def test_normalized_three_cell_law(outcome):
    v=tuple(Fraction(x) for x in outcome)
    law=observed_categorical_law(*v)
    assert sum(law.values())==1
    assert all(Fraction(0)<=p<=1 for p in law.values())

def test_distinct_population_same_full_three_cell_paths():
    from itertools import product
    a=observed_categorical_law(Fraction(1,2),Fraction(4,5),Fraction(1,5))
    b=observed_categorical_law(Fraction(4,5),Fraction(1,2),Fraction(1,2))
    for length in range(1,5):
        total=Fraction(0)
        for path in product('CIM',repeat=length):
            x=y=Fraction(1)
            for sym in path:x*=a[sym];y*=b[sym]
            assert x==y
            total+=x
        assert total==1

def test_invalid_population_boundary_and_envelopes():
    with pytest.raises(Refusal):population_identified_interval(Fraction(0),Fraction(1,10))
    with pytest.raises(Refusal):population_identified_interval(Fraction(1,2),Fraction(1,2))
    with pytest.raises(Refusal):population_identified_interval(Fraction(2,5),Fraction(1,10),propensity_a=(Fraction(1,2),Fraction(4,5)))
    with pytest.raises(Refusal):population_identified_interval(Fraction(2,5),Fraction(1,10),propensity_a=(Fraction(0),Fraction(4,5)),propensity_b=(Fraction(1,5),Fraction(1,2)))

def test_no_source_self_proof_with_trust_registry_only():
    obs=all_unavailable_records()
    trust,_=build_synthetic_signed(obs,run_id='S8D_ONLY_REGISTRY',n=1200)
    r=audit_s8d(obs,None,trust)
    assert r['field_probability'] is None
    assert r['mathematical_status']=='NO_SIGNED_AUDITABLE_TRIAL_STREAM'


def _resign_synthetic_dossier(trust,dossier):
    """Test-only fixture resigner; deterministic public seeds, never production."""
    import hashlib
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from scripts.e7_s8_b_synthetic_generator import h,can,DOM
    runid=dossier['schedule']['run_id']
    dossier['stimuli']['schedule_sha256']=h(dossier['schedule'])
    dossier['measurements']['schedule_sha256']=h(dossier['schedule'])
    dossier['measurements']['stimuli_sha256']=h(dossier['stimuli'])
    trust['expected_schedule_sha256']=h(dossier['schedule'])
    for role,key in [('scheduler','schedule'),('stimulus','stimuli'),('collector','measurements')]:
        private=Ed25519PrivateKey.from_private_bytes(hashlib.sha256((runid+'/'+role+'/TEST_ONLY').encode()).digest())
        dossier['signatures'][role]=base64.b64encode(private.sign(DOM+role.encode()+b'\x00'+can(dossier[key]).encode())).decode()


def test_validly_signed_unsupported_sampling_design_remains_abstained():
    obs=all_unavailable_records()
    trust,dossier=build_synthetic_signed(obs,run_id='S8D_BAD_DECLARATION',n=1200)
    dossier['schedule']['design']['iid_within_block_declared']=False
    _resign_synthetic_dossier(trust,dossier)
    baseline=audit_s8b(obs,dossier,trust)
    assert baseline['status']=='ABSTAIN_UNSUPPORTED_SOURCE_SAMPLING_ASSUMPTIONS'
    result=audit_s8d(obs,dossier,trust)
    assert result['source_signature_verified']
    assert result['has_missing'] is False
    assert result['decision']==baseline['status']
    assert result['field_probability'] is None


def test_validly_signed_unbalanced_stimulus_remains_abstained():
    obs=all_unavailable_records()
    trust,dossier=build_synthetic_signed(obs,run_id='S8D_UNBALANCED',n=1200)
    dossier['stimuli']['blocks'][0]['stimulus_b64']=base64.b64encode(b'\x00'*150).decode()
    _resign_synthetic_dossier(trust,dossier)
    baseline=audit_s8b(obs,dossier,trust)
    assert baseline['status']=='ABSTAIN_UNBALANCED_KNOWN_STIMULI'
    d=audit_s8d(obs,dossier,trust)
    assert d['decision']==baseline['status']
    assert not d['physical_truth_certified']
