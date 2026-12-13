"""D23 exact-continuous-Beta tightened terminal-count bias: scoped tests only."""
from __future__ import annotations
import json
from pathlib import Path
from fractions import Fraction as F
import copy
import pytest
from ffbbp.common import Refusal
import ffbbp.e7_e3g_d23_refined_cardinality as d23
from scripts.e7_e3g_d23_independent_fraction import check
from scripts.e7_e3g_d23_freeze import status,STAGES

ROOT=Path(__file__).resolve().parents[1]
EV=ROOT/'evidence/e7_e3g_d23_research'

def read(p):return json.loads(Path(p).read_text())

@pytest.fixture(scope='module')
def out():return d23.certify(ROOT)

def test_required_complete_history_classes_preserved(out):
 assert len(out['refined_strata'])==10
 assert {v['live'] for v in out['refined_strata'].values()}=={0,1,2}
 assert out['original_D21_ten_disjoint_histories_preserved'] is True

def test_exact_q2_cardinality_tv_strict_improvement(out):
 assert F(0)<F(out['D23_refined_three_category_TV_upper_exact'])<F(out['D22_original_three_category_TV_upper_exact'])
 assert F(out['D23_refined_three_category_TV_upper_exact'])<F(1,3)

def test_alive_difference_bounded(out):
 assert 0<F(out['D23_at_least_one_alive_error_upper_exact'])<F(out['D22_at_least_one_alive_error_upper_exact'])
 assert F(out['D23_at_least_one_alive_error_upper_exact'])<F(53,1000)

def test_mixed_history_strict_interval_improvements(out):
 for name in ('1_births_extinct_1_late','1_births_survive_1_late'):
  d=out['refined_strata'][name]
  assert F(d['lower_exact'])>F(d['original_lower_exact'])
  assert F(d['upper_exact'])<F(d['original_upper_exact'])

def test_two_survivor_partition_improves_both_bounds(out):
 d=out['refined_strata']['2_births_two_survive_no_late']
 assert F(d['lower_exact'])>F(d['original_lower_exact'])
 assert F(d['upper_exact'])<F(d['original_upper_exact'])

def test_unmodified_strata_remain_exact(out):
 for name,d in out['refined_strata'].items():
  if name not in ('1_births_extinct_1_late','1_births_survive_1_late','2_births_two_survive_no_late'):
   assert d['lower_exact']==d['original_lower_exact']
   assert d['upper_exact']==d['original_upper_exact']

def test_posterior_intervals_positive_and_admissible(out):
 for d in out['refined_cardinality'].values():
  a,b=F(d['continuous_posterior_lower_exact']),F(d['continuous_posterior_upper_exact'])
  assert F(0)<a<b<F(1)

def test_refined_evidence_interval_nested(out):
 old=read(ROOT/'evidence/e7_e3g_d21_research/D21_COMPLETE_PARTITION.json')
 assert F(out['refined_full_evidence_density_lower_exact'])>F(old['full_evidence_density_lower_exact'])
 assert F(out['refined_full_evidence_density_upper_exact'])<F(old['full_evidence_density_upper_exact'])

def test_independent_fraction_vertex_audit(out):
 proof=check(ROOT,EV/'D23_REFINED_CARDINALITY_Q2_CERTIFICATE.json')
 assert proof['32_exact_joint_mass_q2_numeric_vertices_checked']==32
 assert proof['all_mathematical_compositions_match'] is True
 assert proof==read(EV/'D23_INDEPENDENT_FRACTION_32_VERTICES.json')

def test_frozen_certificate_exact_replay(out):
 assert out==read(EV/'D23_REFINED_CARDINALITY_Q2_CERTIFICATE.json')

def test_frozen_stage_support_and_grid():
 assert STAGES['MIXED_P4_N4_R2_5.json']==('mixed',4,4)
 for name,(typ,p,n) in STAGES.items():
  d=read(EV/name)
  if typ=='mixed':
   assert d['initial_parent_Beta_cells']==p**2
   assert d['initial_newborn_Beta_cells']==n**2
  else:assert d['evaluated_first_discrete_field_group_site_extent_next_field_terms']==p**4*128
  assert d['mandatory_abstention'] is True

def test_q2_is_only_crosscheck(out):
 assert out['source_q2_diagnostics_were_not_used_to_shrink_math_interval'] is True
 assert out['refined_evidence_absolute_error_upper_display']>0

def test_no_full_posterior_promoted(out):
 assert out['full_joint_field_group_trajectory_posterior_certified'] is False
 assert out['external_sensor_calibration_actor_attribution_or_deployment_qualified'] is False
 assert out['mandatory_abstention'] is True
 assert status()['dev40_promoted'] is False

def test_negative_radius_experiment_recorded_not_used(out):
 n=read(EV/'D23_NEGATIVE_CANDIDATE_PAIR_RADIUS_1_2.json')
 assert n['candidate_tightens_both_bounds'] is False
 assert n['decision']=='REJECT_CANDIDATE_DO_NOT_USE_IN_PROOF'
 assert 'PAIR_G2_R1_2.json' not in out['new_stages_required']

def test_refuse_mixed_stage_model_identity_tamper(monkeypatch):
 original=d23._read
 def forged(path):
  r=original(path)
  if Path(path).name=='MIXED_P3_N3_R2_5.json':
   r['model_sha256']='0'*64
  return r
 monkeypatch.setattr(d23,'_read',forged)
 with pytest.raises(Refusal):d23.certify(ROOT)

def test_refuse_unauthorized_q2_numeric_promotion(monkeypatch):
 original=d23._read
 def forged(path):
  r=original(path)
  if Path(path).name=='MIXED_P2_N3_R2_5.json':
   r['global_continuous_W_vs_finite_q2_error_certified']=True
  return r
 monkeypatch.setattr(d23,'_read',forged)
 with pytest.raises(Refusal):d23.certify(ROOT)

def test_refuse_missing_pair_history_proof(monkeypatch):
 original=d23._read
 def forged(path):
  r=original(path)
  if Path(path).name=='PAIR_G3_R2_5.json':
   r['second_group_site_extent_exact_mixture_enclosed']=False
  return r
 monkeypatch.setattr(d23,'_read',forged)
 with pytest.raises(Refusal):d23.certify(ROOT)

def test_refuse_inconsistent_mixed_interval(monkeypatch):
 original=d23._read
 def forged(path):
  r=original(path)
  if Path(path).name=='MIXED_P4_N4_R2_5.json':
   r['survive_plus_newborn_density_lower_exact']='1'
  return r
 monkeypatch.setattr(d23,'_read',forged)
 with pytest.raises(Refusal):d23.certify(ROOT)
