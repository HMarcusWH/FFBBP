"""D4 research boundary tests. Historic Phase B remains unchanged."""
import copy,json,hashlib,math
from pathlib import Path
from fractions import Fraction as F
import pytest
from ffbbp.common import Refusal,BudgetExceeded
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import (
 SelectedGaussianEpoch, SelectedGaussianProfile, selected_epoch_likelihood)
from ffbbp.e7_e3g_population_quadrature import transition_row,filter_population
from ffbbp.e7_e3g_d_gaussian_interval import fixed_world_selected_janossy_interval
from ffbbp.e7_e3g_d4_two_epoch_reference import (
 from_scenario,stream_joint_T2,exact_real_evidence_density_floor,
 fixed_world_any_epoch_binary64_subcertificate)

ROOT=Path(__file__).resolve().parents[1]
SCEN=json.loads((ROOT/'evidence/e7_e3g_b_population/SCENARIO_INTERACTING_T2.json').read_text())
def parts(s=SCEN):
 return (GaussianGroupBridgeModel.from_dict(s['model']),
         tuple(SelectedGaussianEpoch.from_dict(e) for e in s['epochs']),
         SelectedGaussianProfile.from_dict(s['profile']))

def one_mark():
 s=copy.deepcopy(SCEN)
 op=s['epochs'][0]['epoch']['opportunities'][1]
 op['marks']=[[0.25]]
 op['calibration_id']='D4-local-synthetic-not-authenticated'
 op['raw_origin_sha256']=hashlib.sha256(b'D4:synthetic:source-B:t0:one_mark:0.25').hexdigest()
 op['source_sha256']=hashlib.sha256(b'D4:synthetic:source-B:t0:one_mark:source').hexdigest()
 return s


def test_q1_legacy_reference_consistency():
 m,e,p=parts()
 fresh=stream_joint_T2(m,e,p,1)
 original=filter_population(m,e,p,1)
 assert fresh['first_world_count']==74
 assert fresh['full_transition_arcs']==6052
 assert abs(fresh['joint_T2_event_density_binary64']-original['evidence_density'])<2e-15
 assert abs(fresh['posterior_grouped_binary64']-original['epoch_summaries'][-1]['posterior_grouped_pair'])<2e-14
 assert abs(fresh['posterior_two_binary64']-original['epoch_summaries'][-1]['posterior_two_entities'])<2e-14
 assert not fresh['source_float_error_enclosure']
 assert fresh['decision'].startswith('ABSTAIN')


def test_preflight_world_budget_q2_refuses_not_truncates():
 s=copy.deepcopy(SCEN);s['quadrature_order']=2
 with pytest.raises(BudgetExceeded,match='world cap'):
  from_scenario(s,max_first_worlds=100)


def test_arc_budget_q2_refuses_not_partial():
 s=copy.deepcopy(SCEN);s['quadrature_order']=2
 with pytest.raises(BudgetExceeded,match='arc cap'):
  from_scenario(s,max_total_arcs=500)


@pytest.mark.parametrize('bad',[0,-1,'2',2.5,True])
def test_q_research_scope(bad):
 m,e,p=parts()
 with pytest.raises(Refusal):stream_joint_T2(m,e,p,bad)


def test_oracle_field_refused():
 s=copy.deepcopy(SCEN);s['oracle_hidden_path']=[0]
 with pytest.raises(Refusal):from_scenario(s)


def test_event_density_global_floor_is_exact_positive_but_tiny():
 m,e,p=parts()
 r=exact_real_evidence_density_floor(m,e,p)
 assert F(r['lower_exact'])>0
 assert r['strict_positive'] and not r['provides_full_conditional_posterior_error']
 assert r['source_factors'][0]['status']=='SCHEDULED_MISSING'
 assert len(r['source_factors'])==4
 # Qualitative check only: this lower is *not* a floating error bound.
 assert r['lower_display']<.00001


def test_marked_density_floor_positive_using_declared_clutter():
 m,e,p=parts(one_mark())
 r=exact_real_evidence_density_floor(m,e,p)
 assert F(r['lower_exact'])>0
 assert r['source_factors'][1]['mark_count']==1
 assert 'clutter-only' in r['source_factors'][1]['reason']
 assert r['includes_binary64_source_path_likelihood_error']==False


def test_zero_reporting_refuses_positive_event_floor():
 s=copy.deepcopy(SCEN)
 s['profile']['sensors']['B']['report_empty']=0.
 m,e,p=parts(s)
 with pytest.raises(Refusal,match='strict positive'):
  exact_real_evidence_density_floor(m,e,p)


def test_source_fixed_gaussian_epoch0_backward_compatible():
 m,e,p=parts()
 w=transition_row(m,None,1)[3][0]
 d4=fixed_world_any_epoch_binary64_subcertificate(m,e[0],p,w)
 d1=fixed_world_selected_janossy_interval(m,p,e[0],w)
 assert d4['epoch']==0 and d4['source_absolute_error_upper_display']>0
 assert d4['source_binary64_float']==d1['source_janossy_binary64_float']
 assert abs(F(d4['source_absolute_error_upper_exact'])-F(d1['source_absolute_error_upper_exact']))<F(1,10**40)


def test_fixed_world_second_epoch_numeric_subcertificate():
 m,e,p=parts(one_mark())
 w=transition_row(m,None,2)[-1][0]
 d4=fixed_world_any_epoch_binary64_subcertificate(m,e[1],p,w)
 assert d4['epoch']==1 and d4['source_absolute_error_upper_display']>0
 assert F(d4['true_fixed_binary_W_density_lower_exact'])>0
 assert not d4['population_site_and_Beta_transition_error_included']
 assert not d4['integrated_posterior_certified']


def test_nonempty_gaussian_clutter_target_origin_parity():
 m,e,p=parts(one_mark())
 w=transition_row(m,None,2)[-1][0]
 a=selected_epoch_likelihood(m,w,e[0],p,'A')
 b=selected_epoch_likelihood(m,w,e[0],p,'B')
 assert a>0 and abs(a-b)<2e-15


def test_no_data_row_normalization_q2():
 m,e,p=parts()
 first=transition_row(m,None,2)
 for i in [0,1,2,27,1057]:
  row=transition_row(m,first[i][0],2)
  assert abs(math.fsum(v for w,v in row)-1)<1e-12


def test_original_phase_b_q2_refusal_remains():
 m,e,p=parts()
 with pytest.raises(Refusal,match='two-entity'):
  filter_population(m,e,p,2)


def test_q3_explicit_budget_refusal_not_mathematical_invalidity():
 m,e,p=parts()
 with pytest.raises(BudgetExceeded,match='q3 exceeds'):
  stream_joint_T2(m,e,p,3)


def test_source_exact_population_empty_history_witness_stronger():
 from ffbbp.e7_e3g_d4_two_epoch_reference import empty_population_path_evidence_floor
 m,e,p=parts()
 w=empty_population_path_evidence_floor(m,e,p)
 u=exact_real_evidence_density_floor(m,e,p)
 assert F(w['joint_evidence_density_lower_exact'])>F(u['lower_exact'])>0
 assert F(w['initial_no_birth_probability_lower_exact'])>0
 assert F(w['next_no_birth_probability_given_empty_lower_exact'])>0
 assert not w['source_float_population_and_transition_error_certified']


def test_marked_empty_path_witness_positive_not_a_posterior():
 from ffbbp.e7_e3g_d4_two_epoch_reference import empty_population_path_evidence_floor
 m,e,p=parts(one_mark())
 w=empty_population_path_evidence_floor(m,e,p)
 assert F(w['joint_evidence_density_lower_exact'])>F(1,100000)
 assert w['posterior_numerator_or_full_ratio_certified']==False


def test_witness_source_report_synthetic_closures():
 folder=ROOT/'evidence/e7_e3g_d4_research'
 f=json.loads((folder/'TWO_EPOCH_RATIONAL_DENOMINATOR_FLOORS.json').read_text())
 assert f['claim']=='SOFT_ONLY' and not f['certifies_posterior_numerator_or_conditional_ratio']
 for label in ('ORIGINAL_ZERO_RETURN','ONE_GAUSSIAN_MARK'):
  row=f['records'][label]
  assert F(row['stronger_lower_exact'])>0
  assert row['observed_numeric_q2_evidence_not_certified']>float(F(row['stronger_lower_exact']))


def test_marked_full_q2_frozen_result_scoped_not_posterior_certified():
 f=json.loads((ROOT/'evidence/e7_e3g_d4_research/SOURCE_T2_Q2_MARKED.json').read_text())
 assert f['decision']=='ABSTAIN'
 r=f['numeric_T2']
 assert r['q']==2 and r['full_transition_arcs']==1153156
 assert r['posterior_grouped_binary64']>0
 assert not r['source_float_error_enclosure']


def test_full_q2_zero_return_frozen_result_preserves_scientific_ceiling():
 f=json.loads((ROOT/'evidence/e7_e3g_d4_research/SOURCE_T2_Q2.json').read_text())
 assert f['decision']=='ABSTAIN'
 r=f['numeric_T2']
 assert r['first_world_count']==1058 and r['full_transition_arcs']==1153156
 assert abs(r['joint_T2_event_density_binary64']-0.02298571196915894)<1e-14
 assert not r['continuous_W_quadrature_error_conditional_posterior']


def test_zero_gaussian_marks_all_unscheduled_uniform_denominator_one():
 s=copy.deepcopy(SCEN)
 for ep in s['epochs']:
  ep['scheduled_missing_sensors']=[]
  for op in ep['epoch']['opportunities']:
   op['status']='UNAVAILABLE';op['marks']=[]
 m,e,p=parts(s)
 r=exact_real_evidence_density_floor(m,e,p)
 assert F(r['lower_exact'])==1


def test_source_report_replay_comparison_rejects_numeric_mutation():
 import sys
 sys.path.insert(0,str(ROOT/'scripts'))
 from e7_e3g_d4_compare_replay import compare
 x=json.loads((ROOT/'evidence/e7_e3g_d4_research/SOURCE_T2_Q2.json').read_text())
 y=copy.deepcopy(x)
 y['research_runtime_seconds']+=99
 assert compare(x,y)
 y['numeric_T2']['posterior_grouped_binary64']+=1e-4
 with pytest.raises(ValueError,match='mismatch'):compare(x,y)


def test_source_report_replay_comparison_single_historical_schema_alias():
 import sys
 sys.path.insert(0,str(ROOT/'scripts'))
 from e7_e3g_d4_compare_replay import compare
 x=json.loads((ROOT/'evidence/e7_e3g_d4_research/SOURCE_T2_Q2.json').read_text())
 y=copy.deepcopy(x)
 y['numeric_T2']['schema']='FFBBP_E7_E3G_D4_TWO_EPOCH_STREAMED_Q1_Q2_RESEARCH_V1'
 assert compare(x,y)
 y['model_data_access_mutation']='BAD'
 with pytest.raises(ValueError,match='mismatch'):compare(x,y)
