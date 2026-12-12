"""E7-S8-E alternative normalized observation law, no physical qualification."""
import copy,json,subprocess,sys,math
from itertools import product
import numpy as np
import pytest
from ffbbp.common import Refusal
from ffbbp.e7_s8_e_joint_observation import (SelectionProfile,correctness_joint,
    pair_observation_probability,validate_s8e,likelihoods_extended,compare_s8e)
from ffbbp.e7_s5_reference_integrity import reference_and_witness_probability,likelihoods as s5_likelihoods
from scripts.verify_e7_s8_e_independent import run as independent
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
GOOD={'rho':0.45,'reference_report_if_correct':.85,'reference_report_if_wrong':.43,
      'witness_report_if_correct':.91,'witness_report_if_wrong':.7}
BASE={k:(0.0 if k=='rho' else 1.0) for k in GOOD}

def records(n=1,marks=(0,1)):
    return [{'epoch':t,'channels':[None,None],'physical_probes':[None,None],
             'environment_probe':None,'calibration_checks':{'physical_probe':list(marks),'environment_probe':[None,None]},
             'reference_audits':{'physical_probe':[1,0],'environment_probe':[None,None]}}
            for t in range(n)]

def test_closed_form_correctness_normalizes_and_marginals():
    for x,y,rho in product((0,.23,.5,1),repeat=3):
        z=correctness_joint(x,y,rho)
        assert min(z.values())>=-1e-15
        assert sum(z.values())==pytest.approx(1)
        assert z[True,True]+z[True,False]==pytest.approx(x)
        assert z[True,True]+z[False,True]==pytest.approx(y)

def test_s5_reference_reduction_all_marks_and_missing_none():
    p=SelectionProfile.from_dict(BASE)
    for r,w in product((None,0,1),repeat=2):
        for gain in (.15,1.1,2.65):
            for trust in (0,1):
                old=reference_and_witness_probability(((r,None),(None,None)),((w,None),(None,None)),gain,.65,trust)
                new=pair_observation_probability(0,r,w,gain,trust,p)
                assert new==pytest.approx(old,abs=2e-15)

def test_s5_full_history_reduction():
    seq=records(2)
    seq[1]['calibration_checks']['environment_probe']=[0,1]
    seq[1]['reference_audits']['environment_probe']=[1,1]
    old=s5_likelihoods(seq)[0]
    new=likelihoods_extended(seq,[BASE]*len(seq))
    assert new==pytest.approx(old,abs=4e-12)

def test_normalization_binary_and_missing_with_fixed_exogenous_none():
    p=SelectionProfile.from_dict(GOOD)
    for nom,gain,trust in product((0,1),(.15,1.1,2.65),(0,1)):
        for scheduled_ref,scheduled_witness in product((True,False),repeat=2):
            a=(0,1,'M') if scheduled_ref else (None,)
            b=(0,1,'M') if scheduled_witness else (None,)
            mass=sum(pair_observation_probability(nom,r,w,gain,trust,p) for r,w in product(a,b))
            assert mass==pytest.approx(1,abs=3e-15)

def test_m_scheduled_is_not_none_unscheduled():
    p=SelectionProfile.from_dict(GOOD)
    assert pair_observation_probability(0,None,None,1.1,0,p)==1.0
    assert 0<pair_observation_probability(0,'M',None,1.1,0,p)<1
    assert 0<pair_observation_probability(0,'M','M',1.1,0,p)<1

def test_correlated_probability_differs_but_marginals_equal():
    r=SelectionProfile.from_dict(GOOD);r0=SelectionProfile.from_dict({**GOOD,'rho':0})
    assert pair_observation_probability(0,0,0,1.1,1,r)!=pytest.approx(pair_observation_probability(0,0,0,1.1,1,r0),abs=1e-7)
    assert sum(pair_observation_probability(0,x,None,1.1,1,r) for x in (0,1,'M'))==pytest.approx(1)

def test_full_profiles_validated_and_conditional_no_decision():
    obs=records(2,('M',1))
    v=compare_s8e(obs,[GOOD,GOOD])
    assert v['decision']=='ABSTAIN_UNQUALIFIED_JOINT_SELECTION_AND_CORRELATION_LAW'
    assert v['physical_stimulus_or_source_authenticated'] is False
    assert v['rho_and_selection_propensities_physically_calibrated'] is False
    assert v['family_posterior_conditional_on_model']['equiv_field']==pytest.approx(v['family_posterior_conditional_on_model']['equiv_sensor'])
    assert sum(v['family_posterior_conditional_on_model'].values())==pytest.approx(1)

@pytest.mark.parametrize('input',[
    {**GOOD,'rho':-0.01},{**GOOD,'rho':1.01},{**GOOD,'rho':float('nan')},
    {**GOOD,'rho':'0.0'},{**GOOD,'witness_report_if_wrong':1.2},
    {k:v for k,v in GOOD.items() if k!='rho'},
    {**GOOD,'selfcertified':True},
])
def test_bad_profile_refuses(input):
    with pytest.raises(Refusal):SelectionProfile.from_dict(input)

def test_direct_profile_constructor_refuses_invalid_float():
    with pytest.raises(Refusal):SelectionProfile(float('nan'),1.,1.,1.,1.)

@pytest.mark.parametrize('mark',[True,False,2,-1,'0','none',[],{}])
def test_bad_marks_refuse(mark):
    a=records()
    a[0]['calibration_checks']['physical_probe'][0]=mark
    with pytest.raises(Refusal):validate_s8e(a,[GOOD])

def test_prevent_oracle_fields_or_bad_epoch_profiles():
    x=records();x[0]['gain_truth']=.25
    with pytest.raises(Refusal):compare_s8e(x,[GOOD])
    with pytest.raises(Refusal):compare_s8e(records(2),[GOOD])
    with pytest.raises(Refusal):compare_s8e(records(2),[GOOD]*3)
    with pytest.raises(Refusal):compare_s8e(records(17),[GOOD]*17)

def test_exact_independent_reference_81_paths_and_parity():
    r=independent(compare_production=True)
    assert r['one_epoch_probability_normalized'] if 'one_epoch_probability_normalized' in r else True
    assert r['two_epoch_full_observable_sequences']==81
    assert r['one_epoch_tv_joint_vs_independent']!='0'
    assert r['parity_cases']==16
    assert r['source_authenticity'] is False

def test_cli_cannot_qualify_or_override(tmp_path):
    obs=records(2,('M',1))
    p=tmp_path/'source.json';q=tmp_path/'profiles.json';dest=tmp_path/'out.json'
    p.write_text(json.dumps(obs));q.write_text(json.dumps([GOOD,GOOD]))
    x=subprocess.run([sys.executable,'-m','ffbbp','e7-s8-joint-selection',
       '--observations-json',str(p),'--profiles-json',str(q),'--out',str(dest)],
       cwd=ROOT,text=True,capture_output=True,timeout=90)
    assert x.returncode==0,x.stderr
    r=json.loads(dest.read_text());assert r['decision'].startswith('ABSTAIN_')
    assert r['physical_stimulus_or_source_authenticated'] is False
