"""D17 complete, NOT restricted, late two-newborn mathematical certificate tests."""
import copy,json,shutil
from pathlib import Path
from fractions import Fraction as Q
from itertools import product
import pytest
from ffbbp.common import Refusal
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile,selected_epoch_likelihood
from ffbbp.e7_e3g_d17_complete_late_pair import (_spatial_both,_group_mass,
 _mark_constants,_double_mark,_exp_certified,certify_complete_late_pair,SCHEMA)
from ffbbp.e7_e3g_d16_late_birth import _pre
from ffbbp.e7_e3g_d14_adaptive_stratum import _w_response
from scripts.e7_e3g_d16_freeze import load
from scripts.e7_e3g_d17_freeze import merge
from scripts.e7_e3g_d17_independent_fraction import independent
from scripts.e7_e3g_d17_independent_numeric import compute
from scripts.e7_e3g_d17_independent_witnesses import check
ROOT=Path(__file__).resolve().parents[1]
FOLDER=ROOT/'evidence/e7_e3g_d17_research'

def item(name):return json.loads((FOLDER/name).read_text())

@pytest.mark.parametrize('grid',(1,2))
def test_exact_Beta_mass_and_nonzero_late_pair(grid):
 m,p,e=load(ROOT)
 r=certify_complete_late_pair(m,p,e,grid=grid)
 assert r['schema']==SCHEMA and r['grid']==grid and r['beta_cell_count']==grid**4
 assert Q(r['full_beta_mass_exact'])==1
 assert Q(r['continuous_density_lower_exact'])>0
 assert Q(r['continuous_density_lower_exact'])<Q(r['continuous_density_upper_exact'])
 assert r['all_two_late_newborn_field_group_site_extent_configs_certified'] is True
 assert r['complete_continuous_W_posterior_certified'] is False
 assert r['mandatory_abstention']

@pytest.mark.parametrize('grid',(1,2,3))
def test_frozen_stage_source_identity_and_q2_comparison(grid):
 s=item(f'D17_FULL_TWO_NEWBORNS_GRID_{grid}.json')
 q2=item('D17_UNMODIFIED_SOURCE_Q2.json')
 assert s['model_sha256']==q2['model_sha256']
 assert s['full_beta_mass_exact']=='1'
 assert Q(s['continuous_density_lower_exact'])<Q.from_float(q2['total_two_newborn_source_q2'])<Q(s['continuous_density_upper_exact'])
 assert s['decision']=='ABSTAIN_INCOMPLETE_HISTORY_BUDGET'
 assert s['two_survivors_or_mixed_survivor_newborn_histories_certified'] is False

def test_exact_ideal_q2_interval_contains_source_result():
 x=item('D17_FULL_TWO_NEWBORNS_GRID_1.json')
 q=item('D17_UNMODIFIED_SOURCE_Q2.json')
 l=Q(x['ideal_q2_density_lower_exact']);h=Q(x['ideal_q2_density_upper_exact'])
 assert l<=Q.from_float(q['total_two_newborn_source_q2'])<=h
 assert q['number_finite_grid_contributing_paths']==2048
 assert q['not_a_quadrature_error_certificate']

def test_exact_fraction_merge_with_replaced_not_duplicated_restricted_branch():
 merged=merge(ROOT)
 assert merged==item('D17_FINAL_MATHEMATICAL_CERTIFICATE.json')
 audited=independent(ROOT)
 assert audited==item('D17_INDEPENDENT_FRACTION.json')
 assert merged['inherited_restricted_two_newborn_history_replaced_not_double_counted']
 assert Q(merged['new_full_observation_evidence_lower_exact'])==Q(audited['new_floor_exact'])
 assert 0.00077 < merged['new_full_observation_evidence_lower_display']<0.00078
 assert 1.08<merged['improvement_factor_display']<1.10
 assert merged['all_two_survivor_or_mixed_birth_and_survival_histories_certified'] is False
 assert merged['complete_continuous_W_model_posterior_or_q2_bias_certified'] is False

def test_independent_gauss_jacobi_orders_inside_bounds():
 a=item('D17_FINAL_MATHEMATICAL_CERTIFICATE.json')
 numbers=item('D17_INDEPENDENT_GAUSS_JACOBI.json')
 lo=Q(a['full_two_late_newborn_density_lower_exact'])
 hi=Q(a['full_two_late_newborn_density_upper_exact'])
 assert set(numbers['quadrature_order_results'])=={'2','3','4'}
 for estimate in numbers['quadrature_order_results'].values():
  assert lo<Q.from_float(estimate)<hi
 assert numbers['not_a_proof_or_source_calibration']

def test_independent_95digit_marked_witnesses():
 assert check(ROOT)==item('D17_INDEPENDENT_95DIGIT_WITNESSES.json')

def test_group_spatial_legal_support_and_probabilities():
 m,p,e=load(ROOT)
 pre=_pre(m,p,e)
 separate,merged=_group_mass(m,pre)
 assert separate+merged==1 and 0<merged<1
 w=(Q(1,4),Q(1,2),Q(3,4),Q(1,4))
 r0=_w_response(m,0,w[0],w[0],w[1],w[1]);r1=_w_response(m,0,w[2],w[2],w[3],w[3])
 for grouped in (False,True):
  row=_spatial_both(m,r0,r1,grouped)
  assert len(row)==4 and sum((z[0] for z in row),Q(0))<=1<=sum((z[1] for z in row),Q(0))
  part=((0,1),) if grouped else ((0,),(1,))
  psrc=dict(m.group.spatial_kernel(None,(0,1),part,0,(tuple(map(float,w[:2])),tuple(map(float,w[2:])))))
  for sites,interval in zip(product((0,1),repeat=2),row):
   actual=Q.from_float(psrc[sites]);tol=Q(1,10**12)
   assert interval[0]-tol<=actual<=interval[1]+tol

def test_complete_site_extent_likelihood_matches_unchanged_source():
 m,p,ep=load(ROOT)
 c=_mark_constants(m,p)
 w=(Q(1,4),Q(1,2),Q(3,4),Q(1,4))
 f=1;r0=_w_response(m,f,w[0],w[0],w[1],w[1]);r1=_w_response(m,f,w[2],w[2],w[3],w[3])
 gain=Q.from_float(m.field_return_gain)
 exps=(_exp_certified(gain*r0[0],gain*r0[1]),_exp_certified(gain*r1[0],gain*r1[1]))
 for sites,exts in (((0,0),(0,1)),((0,1),(1,0)),((1,1),(1,1))):
  l,h=_double_mark(m,p,(r0,r1),sites,exts,exps,c)
  core=(f,2,((0,sites[0],tuple(map(float,w[:2]))),(1,sites[1],tuple(map(float,w[2:])))),((0,1),))
  new=(core,((0,exts[0]),(1,exts[1])))
  source=Q.from_float(selected_epoch_likelihood(m,new,ep[1],p,'A'))
  assert l-Q(1,10**12)<=source<=h+Q(1,10**12)

@pytest.mark.parametrize('grid,flag',[(0,False),(5,False),(True,False),(2,None),(2,1)])
def test_reject_bad_budget(grid,flag):
 with pytest.raises(Refusal):certify_complete_late_pair(*load(ROOT),grid=grid,include_ideal_q2=flag)

def test_reject_model_profile_observation_drift():
 m,p,es=load(ROOT)
 wrong=copy.deepcopy(m.to_dict());wrong['field_return_gain']+=.01
 with pytest.raises(Refusal):certify_complete_late_pair(GaussianGroupBridgeModel.from_dict(wrong),p,es)
 changed=copy.deepcopy(p.to_dict());changed['shared_state_probability']+=.01
 with pytest.raises(Refusal):certify_complete_late_pair(m,SelectedGaussianProfile.from_dict(changed),es)

def fixtures(tmp_path):
 p=tmp_path/'evidence/e7_e3g_d17_research';p.mkdir(parents=True)
 for source in FOLDER.glob('*.json'):shutil.copy2(source,p/source.name)
 old=tmp_path/'evidence/e7_e3g_d16_research';old.mkdir(parents=True)
 origin=ROOT/'evidence/e7_e3g_d16_research'
 for x in ('D16_FINAL_MATHEMATICAL_CERTIFICATE.json','D16_FROZEN_CONTENT_HASHES.json'):
  shutil.copy2(origin/x,old/x)
 return p,old

def test_reject_forged_posterior_promotion_and_missing_stage(tmp_path):
 p,old=fixtures(tmp_path)
 file=p/'D17_FULL_TWO_NEWBORNS_GRID_3.json'
 row=json.loads(file.read_text());row['complete_continuous_W_posterior_certified']=True
 file.write_text(json.dumps(row))
 with pytest.raises(Refusal):merge(tmp_path)
 shutil.copy2(FOLDER/file.name,file);file.unlink()
 with pytest.raises(FileNotFoundError):merge(tmp_path)

def test_reject_parent_mutation_and_missing_numeric_witness(tmp_path):
 p,old=fixtures(tmp_path)
 f=old/'D16_FINAL_MATHEMATICAL_CERTIFICATE.json';row=json.loads(f.read_text());row['mandatory_abstention']=False
 f.write_text(json.dumps(row))
 with pytest.raises(Refusal):merge(tmp_path)
 shutil.copy2(ROOT/'evidence/e7_e3g_d16_research/D16_FINAL_MATHEMATICAL_CERTIFICATE.json',f)
 f=p/'D17_INDEPENDENT_95DIGIT_WITNESSES.json';r=json.loads(f.read_text());r['all_witnesses_contained']=False
 f.write_text(json.dumps(r))
 with pytest.raises(Refusal):merge(tmp_path)
