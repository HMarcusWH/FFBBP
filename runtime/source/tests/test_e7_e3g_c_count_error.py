"""Bounded Phase C mathematical transport and one-epoch interacting q>1 tests.
NO scientific sensor qualification is implied by the regression count.
"""
from __future__ import annotations
import copy,json,math,subprocess,sys
from fractions import Fraction
from pathlib import Path
import pytest
from ffbbp.common import Refusal
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile
from ffbbp.e7_e3g_c_count_error import from_scenario,ideal_one_epoch_tv_upper,_Q_WEIGHTS
ROOT=Path(__file__).resolve().parents[1]
P=ROOT/'evidence/e7_e3g_c_count_bounds'
sys.path.insert(0,str(ROOT/'scripts'))
from verify_e7_e3g_c_independent import verify

def load(n):return json.loads((P/n).read_text())
def scenario(n):return load('SCENARIO_'+n+'.json')

@pytest.mark.parametrize('n,q,states',[("TWO_Q1",1,74),("TWO_Q2",2,1058),("TWO_Q3",3,5258),("ONE_Q3",3,74),("TWO_Q2_UNSCHEDULED",2,1058)])
def test_model_outputs_positive_normalized_numerical(n,q,states):
    s=scenario(n);r=from_scenario(s)
    assert r['quadrature_order']==q and r['G_worlds']==states
    assert r['epochs']==1 and r['decision'].startswith('ABSTAIN_')
    assert r['claim']=='SOFT_ONLY' and not r['continuous_Gaussian_marks_or_Janossy_density_bound']
    assert not r['multi_epoch_G_continuous_W_posterior_bound']
    assert not r['numeric_source_report_has_certified_IEEE754_or_betaincinv_error']
    assert math.isclose(r['source_category_probability_sum_numeric'],1,abs_tol=4e-12)
    assert math.isclose(sum(r['G_initial_population_count_pmf_numeric']),1,abs_tol=4e-12)
    assert all(0<=x<=1 for x in r['source_joint_count_category_pmf_NUMERIC_NOT_CERTIFIED'].values())

@pytest.mark.parametrize('n',["TWO_Q1","TWO_Q2","TWO_Q3","ONE_Q3","TWO_Q2_UNSCHEDULED"])
def test_byte_identical_frozen_math(n):
    assert from_scenario(scenario(n))==load('REPORT_'+n+'.json')

@pytest.mark.parametrize('n',["TWO_Q1","TWO_Q2","TWO_Q3","ONE_Q3","TWO_Q2_UNSCHEDULED"])
def test_separate_parent_row_independent_category_reference(n):
    r=verify(scenario(n),load('REPORT_'+n+'.json'))
    assert r['independent_source_row_count_category_max_abs_error']<2e-12
    assert math.isclose(r['category_normalization'],1,abs_tol=4e-12)
    assert r['rigorous_ideal_count_and_discreteG_T1_TV_upper']==load('REPORT_'+n+'.json')['ideal_quantile_quadrature_TV_upper_fraction']


def test_ideal_model_exact_transport_weights_and_monotonicity():
    assert _Q_WEIGHTS[1]==(Fraction(1),)
    assert _Q_WEIGHTS[2]==(Fraction(1,2),Fraction(1,2))
    assert _Q_WEIGHTS[3]==(Fraction(5,18),Fraction(4,9),Fraction(5,18))
    assert all(sum(row)==1 and all(w>0 for w in row) for row in _Q_WEIGHTS.values())
    assert max(_Q_WEIGHTS[1])>max(_Q_WEIGHTS[2])>max(_Q_WEIGHTS[3])
    assert Fraction(3,5)>Fraction(16,81) # third-order first Gauss node <5/18


def test_exact_rational_source_bound_for_interacting_pair():
    s=scenario('TWO_Q2');m=GaussianGroupBridgeModel.from_dict(s['model'])
    a=ideal_one_epoch_tv_upper(m,1,2)
    b=ideal_one_epoch_tv_upper(m,2,2)
    c=ideal_one_epoch_tv_upper(m,3,2)
    assert a==1 and b<c+Fraction(1,10) and c<b
    assert abs(float(b)-.675)<1e-15 and abs(float(c)-.6)<1e-15
    assert all(0<=x<=1 for x in (a,b,c))
    assert abs(float(ideal_one_epoch_tv_upper(m,2,1))-.4875)<1e-15
    assert abs(float(ideal_one_epoch_tv_upper(m,2,0))-.3)<1e-15


def test_one_entity_bound_is_smaller():
    m=GaussianGroupBridgeModel.from_dict(scenario('ONE_Q3')['model'])
    x=ideal_one_epoch_tv_upper(m,3,2)
    assert abs(float(x)-.3)<1e-15
    assert x<ideal_one_epoch_tv_upper(GaussianGroupBridgeModel.from_dict(scenario('TWO_Q3')['model']),3,2)


def test_q2_and_q3_differences_are_noncertifying_diagnostics():
    a=load('REPORT_TWO_Q2.json');b=load('REPORT_TWO_Q3.json')
    x=a['source_joint_count_category_pmf_NUMERIC_NOT_CERTIFIED']['A:E|B:E']
    y=b['source_joint_count_category_pmf_NUMERIC_NOT_CERTIFIED']['A:E|B:E']
    assert 0<abs(x-y)<1e-3
    assert a['continuous_Gaussian_marks_or_Janossy_density_bound'] is False
    assert a['multi_epoch_G_continuous_W_posterior_bound'] is False


def test_unavailable_both_is_one_event_not_scheduled_missing():
    p=load('REPORT_TWO_Q2_UNSCHEDULED.json')
    assert set(p['source_joint_count_category_pmf_NUMERIC_NOT_CERTIFIED'])=={'A:U|B:U'}
    assert math.isclose(p['source_joint_count_category_pmf_NUMERIC_NOT_CERTIFIED']['A:U|B:U'],1.,abs_tol=1e-13)
    assert p['ideal_quantile_quadrature_TV_upper_float_DISPLAY_ONLY']>0. # G site distribution still W dependent

@pytest.mark.parametrize('bad',[0,4,True,2.5,'2',None,-1])
def test_invalid_orders_fail_closed(bad):
    x=scenario('TWO_Q2');x['quadrature_order']=bad
    with pytest.raises(Refusal):from_scenario(x)

@pytest.mark.parametrize('name',["world_paths","oracle","true_world","hidden_state","observed_marks","epochs","mechanism_label"])
def test_hidden_or_unsupported_extra_fields_fail_closed(name):
    x=scenario('TWO_Q2');x[name]=[]
    with pytest.raises(Refusal):from_scenario(x)

@pytest.mark.parametrize('schedule',[{}, {'A':'SCHEDULED'}, {'A':'SCHEDULED','B':'MISSING'},
    {'A':'SCHEDULED','B':'ACTIVE'},{'A':'SCHEDULED','B':'SCHEDULED','C':'UNAVAILABLE'},
    {'A':True,'B':'SCHEDULED'}])
def test_inconsistent_schedule_fail_closed(schedule):
    x=scenario('TWO_Q2');x['sensor_schedule']=schedule
    with pytest.raises(Refusal):from_scenario(x)


def test_original_two_epoch_interacting_high_order_refusal_retained():
    from ffbbp.e7_e3g_population_quadrature import from_scenario as b
    s=json.loads((ROOT/'evidence/e7_e3g_b_population/SCENARIO_INTERACTING_T2.json').read_text())
    s['quadrature_order']=2
    with pytest.raises(Refusal):b(s)


def test_original_B017_and_E3G_source_still_not_overwritten():
    assert (ROOT/'ffbbp/e7_e3g_population_quadrature.py').is_file()
    r=from_scenario(scenario('TWO_Q2'))
    assert r['higher_order_T2_interacting_population_supported'] is False
    assert not r['physically_calibrated_source_or_reporting_profile']
    assert not r['prior_E7_sensitivity_or_risk_transfer']


def test_cli_reports_unqualified_without_oracle(tmp_path):
    out=tmp_path/'summary.json'
    cp=subprocess.run([sys.executable,'-m','ffbbp','e7-e3g-count-quantization-bound',
       '--scenario-json',str(P/'SCENARIO_TWO_Q2.json'),'--out',str(out)],capture_output=True,text=True,check=True)
    assert 'ABSTAIN' in cp.stdout and 'ONE_EPOCH' in cp.stdout
    assert json.loads(out.read_text())==load('REPORT_TWO_Q2.json')


def test_source_hash_locked_reference_replay():
    from e7_e3g_c_reference import replay
    replay()

@pytest.mark.parametrize('q',[1,2,3])
def test_interacting_gaussian_mark_absolute_error_theorem(q):
    from ffbbp.e7_e3g_c_count_error import from_janossy_scenario
    s=scenario('JANOSSY_TWO_Q'+str(q))
    r=from_janossy_scenario(s)
    assert r==load('REPORT_JANOSSY_TWO_Q'+str(q)+'.json')
    assert r['G_worlds']=={1:74,2:1058,3:5258}[q]
    assert r['source_janossy_evidence_density_NUMERIC_NO_ROUNDOFF_CERTIFICATE']>0
    assert r['absolute_error_upper_ideal_real_float_DISPLAY_ONLY']>0
    assert r['continuous_point_configuration_density_ideal_quadrature_error_theorem']
    assert not r['source_float_gaussian_beta_inverse_error_certified']
    assert not r['continuous_W_or_T2_posterior_integral_error_certified']
    assert r['decision'].startswith('ABSTAIN')

@pytest.mark.parametrize('q',[1,2,3])
def test_janossy_separate_origin_enclosure_check(q):
    from verify_e7_e3g_c_janossy import verify as verify_j
    n='JANOSSY_TWO_Q'+str(q)
    d=verify_j(scenario(n),load('REPORT_'+n+'.json'))
    assert d['alternate_origin_max_abs_difference']<=2e-12
    assert d['ideal_real_one_epoch_absolute_error_upper']==load('REPORT_'+n+'.json')['absolute_error_upper_ideal_real_exact_fraction']
    assert not d['multi_epoch_exact_integral_or_realworld_mechanism_qualified']


def test_janossy_bound_tightens_numerically_with_order():
    bounds=[Fraction(load('REPORT_JANOSSY_TWO_Q'+str(q)+'.json')['absolute_error_upper_ideal_real_exact_fraction']) for q in (1,2,3)]
    assert bounds[2]<bounds[1]<bounds[0]
    assert abs(float(bounds[1])-.5447517378679687)<1e-14
    assert abs(float(bounds[2])-.48422376699375)<1e-14
    actual=[load('REPORT_JANOSSY_TWO_Q'+str(q)+'.json')['source_janossy_evidence_density_NUMERIC_NO_ROUNDOFF_CERTIFICATE'] for q in (1,2,3)]
    assert max(actual)-min(actual)<1e-3 # only diagnostic, NOT numerical error proof

@pytest.mark.parametrize('name',["world_paths","oracle","true_world","observations","hidden_G_paths"])
def test_janossy_extra_truth_inputs_rejected(name):
    from ffbbp.e7_e3g_c_count_error import from_janossy_scenario
    s=scenario('JANOSSY_TWO_Q2');s[name]=[]
    with pytest.raises(Refusal):from_janossy_scenario(s)


def test_janossy_original_one_epoch_refusal_of_second_epoch():
    from ffbbp.e7_e3g_c_count_error import from_janossy_scenario
    s=scenario('JANOSSY_TWO_Q2');s['epoch']['epoch']['epoch']=1
    with pytest.raises(Refusal):from_janossy_scenario(s)


def test_janossy_cli_and_source_identical(tmp_path):
    n='JANOSSY_TWO_Q2';out=tmp_path/'out.json'
    cp=subprocess.run([sys.executable,'-m','ffbbp','e7-e3g-janossy-quantization-bound',
        '--scenario-json',str(P/('SCENARIO_'+n+'.json')),'--out',str(out)],
        capture_output=True,text=True,check=True)
    assert 'SOFT_ONLY' in cp.stdout and 'ABSTAIN' in cp.stdout
    assert json.loads(out.read_text())==load('REPORT_'+n+'.json')
