"""S8-F exact-rational robust reference, never a real-source/field certificate."""
from pathlib import Path
from fractions import Fraction as F
from itertools import product
import copy,json,subprocess,sys
import pytest
from ffbbp.common import Refusal
from ffbbp.e7_s8_f_parameter_envelope import (Interval,parse_box,parse_epochs,emit_report,
    certificate,evidence_interval,pair_enclosure,PARAM_KEYS)
from ffbbp.e7_s8_e_joint_observation import compare_s8e
from ffbbp.e7_mechanism_reference import default_bank,initial_distribution,transition_matrix,hidden_states
from ffbbp.e7_s2_probe import emission
from scripts.verify_e7_s8_f_independent import evaluate,exact_single
from scripts.e7_s8_f_source_grid_diagnostic import run as source_diagnostic

ROOT=Path(__file__).resolve().parents[1]
EVIDENCE=ROOT/'evidence'/'e7_s8_f_uncertainty'


def scenario(name):return json.loads((EVIDENCE/f'SCENARIO_{name}.json').read_text())

def test_exact_rational_interval_arithmetic():
    a=Interval(F(1,5),F(2,5));b=Interval(F(2,3),F(7,8))
    assert a*b==Interval(F(2,15),F(7,20))
    assert a+b==Interval(F(13,15),F(51,40))

@pytest.mark.parametrize('input',[
    {},{'rho':[0,1]},
    {**scenario('WIDE')['parameter_box'],'rho':[-1,1]},
    {**scenario('WIDE')['parameter_box'],'rho':['0','1.1']},
    {**scenario('WIDE')['parameter_box'],'rho':['2/3','1/3']},
    {**scenario('WIDE')['parameter_box'],'rho':[0.0,1.0]},
    {**scenario('WIDE')['parameter_box'],'rho':[True,False]},
    {**scenario('WIDE')['parameter_box'],'rho':['nan','1']},
    {**scenario('WIDE')['parameter_box'],'rho':['1/0','1']},
    {**scenario('WIDE')['parameter_box'],'self_certified':True},
])
def test_bad_uncertainty_box_refused(input):
    with pytest.raises(Refusal):parse_box(input)

@pytest.mark.parametrize('mutation',[
    lambda a:a.append(copy.deepcopy(a[-1])),
    lambda a:a[0].update({'gain_truth':'SECRET'}),
    lambda a:a[0]['pairs'][0].update({'oracle_truth':1}),
    lambda a:a[0]['pairs'][0].update({'reference':'0'}),
    lambda a:a[0]['pairs'][0].update({'reference':True}),
    lambda a:a[0]['pairs'][0].update({'witness':'BAD'}),
    lambda a:a[0]['pairs'][0].update({'nominal':True}),
    lambda a:a[0]['pairs'][0].update({'sensor':'environment_probe'}),
    lambda a:a[0]['pairs'].pop(),
    lambda a:a[1].update({'epoch':0}),
])
def test_bad_epoch_shapes_refuse(mutation):
    ep=copy.deepcopy(scenario('WIDE')['epochs']);mutation(ep)
    with pytest.raises(Refusal):parse_epochs(ep)

@pytest.mark.parametrize('bad_budget',[0,-1,True,1.0,65,'4',None])
def test_bad_budget_refuses(bad_budget):
    s=scenario('WIDE');s['max_leaves']=bad_budget
    with pytest.raises(Refusal):emit_report(s)


def test_singleton_fraction_forward_bounds_are_point_probabilities():
    s=scenario('NARROW')
    s['parameter_box']={k:[v[0],v[0]] for k,v in s['parameter_box'].items()}
    s['max_leaves']=32
    r=emit_report(s)
    assert r['A_evidence_interval'][0]==r['A_evidence_interval'][1]
    assert r['equal_prior_A_conditional_posterior_interval'][0]==r['equal_prior_A_conditional_posterior_interval'][1]
    assert r['number_of_subboxes']==1
    assert r['decision'].startswith('ABSTAIN_')


def test_box_subdivision_never_widens_probability_interval():
    s=scenario('WIDE');ep=parse_epochs(s['epochs']);box=parse_box(s['parameter_box'])
    a=certificate(ep,box,1);b=certificate(ep,box,16)
    for k in ('enclosure_evidence_A','enclosure_evidence_B','enclosure_equal_prior_A_posterior'):
        assert a[k].lo<=b[k].lo<=b[k].hi<=a[k].hi


def test_source_locked_frozen_wide_and_narrow_envelopes_replay():
    for name in ('WIDE','NARROW'):
        s=scenario(name)
        frozen=(EVIDENCE/f'CERTIFICATE_{name}.json').read_bytes()
        report=json.dumps(emit_report(s),sort_keys=True,indent=2).encode()+b'\n'
        assert frozen==report
        assert emit_report(s)['decision'].startswith('ABSTAIN_')


def test_independent_no_source_import_reference_sampled_exact_points():
    for name in ('WIDE','NARROW'):
        r=evaluate(emit_report(scenario(name)),scenario(name))
        assert r['sampled_box_profiles_checked']==243
        assert r['two_epoch_point_word_diagnostics']==81
        assert r['two_epoch_rho_alias_reference_only_histories']==9


def test_sharp_source_rho_alias_when_witness_not_scheduled():
    # This is an algebraic marginalization identity, not a claim about when
    # a scheduled witness is missing: M can be informative via selection.
    p={k:F(a) for k,a in [('rho','0'),('reference_report_if_correct','3/4'),
       ('reference_report_if_wrong','1/4'),('witness_report_if_correct','4/5'),
       ('witness_report_if_wrong','1/5')]}
    for r in (0,1,'M'):
        assert exact_single(0,r,None,F(3,4),p)==exact_single(0,r,None,F(3,4),{**p,'rho':F(1)})
    assert exact_single(0,0,'M',F(3,4),p)!=exact_single(0,0,'M',F(3,4),{**p,'rho':F(1)})


def test_source_calibration_only_conditional_factorization():
    # Algebraic source-specific theorem: all physical mark emissions =1,
    # all physical HMMs normalized, calibration state law shared.
    for m in default_bank():
        pi=initial_distribution(m);t=transition_matrix(m)
        assert sum(pi)==pytest.approx(1)
        for row in t:assert sum(row)==pytest.approx(1)
        for state in hidden_states(m):
            assert emission(m,state,((None,None),(None,None),None))==1
    for n in (1,2,4,8,16):
        profiles=[{k:float(sum(F(x) for x in scenario('WIDE')['parameter_box'][k])/2)
                   for k in PARAM_KEYS} for _ in range(n)]
        obs=[{'epoch':i,'channels':[None,None],'physical_probes':[None,None],
           'environment_probe':None,'calibration_checks':{'physical_probe':[0,1],'environment_probe':['M',1]},
           'reference_audits':{'physical_probe':[0,'M'],'environment_probe':[0,1]}} for i in range(n)]
        result=compare_s8e(obs,profiles)
        v=result['physical_field_class_probability_conditional_on_assumed_law']
        assert v==pytest.approx(2/7,abs=1e-12)
        assert max(result['family_log_evidence'].values())-min(result['family_log_evidence'].values())<1e-11


def test_finite_source_sensitivity_grid_is_not_certification():
    for name in ('WIDE','NARROW'):
        a=source_diagnostic(scenario(name))
        b=json.loads((EVIDENCE/f'SOURCE_DIAGNOSTIC_{name}.json').read_text())
        assert a==b
        assert a['NO_GLOBAL_BOUND_FROM_FINITE_GRID'] is True
        assert a['samples']==33
        assert a['sampled_field_class_probability_min']==pytest.approx(2/7,abs=1e-12)


def test_nonclaims_no_field_decision_and_cross_model_refusal():
    a=scenario('NARROW');r=emit_report(a)
    assert r['robust_evidence_order_only']=='A_GREATER_THAN_B_FOR_ALL_ADMISSIBLE_PARAMETERS'
    assert r['nonclaims']['full_S5_18_state_or_7_mechanism_global_envelope'] is False
    assert r['nonclaims']['physical_source_or_witness_authenticated'] is False
    assert r['decision']=='ABSTAIN_UNQUALIFIED_PARAMETER_ENVELOPE_AND_SOURCE_AUTHENTICITY'
    with pytest.raises(Refusal):emit_report({**a,'actor_identity':'ORACLE'})


def test_cli_read_only_contract(tmp_path):
    src=EVIDENCE/'SCENARIO_NARROW.json';out=tmp_path/'out.json'
    p=subprocess.run([sys.executable,'-m','ffbbp','e7-s8-parameter-envelope',
        '--scenario-json',str(src),'--out',str(out)],cwd=ROOT,capture_output=True,text=True,timeout=60)
    assert p.returncode==0,p.stderr
    a=json.loads(out.read_text());b=emit_report(json.loads(src.read_text()))
    assert a==b and a['decision'].startswith('ABSTAIN_')


def test_frozen_eight_artifacts_byte_identical():
    from scripts.e7_s8_f_frozen_reference import run,FILES
    a=run('replay')
    assert a['stage_count']==len(FILES)==8
    assert a['status']=='BYTE_IDENTICAL_FROZEN_REFERENCE_REPLAY'
    assert a['real_physical_source_authenticated'] is False


def test_refuse_frozen_protocol_overwrite():
    from scripts.e7_s8_f_frozen_reference import run
    with pytest.raises(RuntimeError,match='NO_OVERWRITE'):run('create')


def test_impossible_all_reported_zero_reporting_refused():
    s=scenario('NARROW')
    for k in PARAM_KEYS:
        if k=='rho':s['parameter_box'][k]=['0','1']
        else:s['parameter_box'][k]=['0','0']
    with pytest.raises(Refusal,match='impossible observation'):
        emit_report(s)
