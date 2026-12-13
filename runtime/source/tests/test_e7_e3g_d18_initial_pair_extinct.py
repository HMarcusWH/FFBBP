"""D18 complete initial-pair-both-extinct certified mathematical history tests."""
from pathlib import Path
from fractions import Fraction as Q
from itertools import product
import json,copy,shutil
import pytest
from ffbbp.common import Refusal
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile,selected_epoch_likelihood
from ffbbp.continuous_influence import _base_stub
from ffbbp.e7_e3g_d17_complete_late_pair import _spatial_both
from ffbbp.e7_e3g_d14_adaptive_stratum import _w_response
from ffbbp.e7_e3g_d18_initial_pair_extinct import (
  _p_zero_given_pair,_t0_pair_selected_likelihood,certify_initial_pair_extinct,SCHEMA)
from scripts.e7_e3g_d16_freeze import load
from scripts.e7_e3g_d18_freeze import merge
from scripts.e7_e3g_d18_independent_fraction import check as fractions
from scripts.e7_e3g_d18_independent_numeric import compute
from scripts.e7_e3g_d18_independent_witnesses import check as witnesses
ROOT=Path(__file__).resolve().parents[1]
FOLDER=ROOT/'evidence/e7_e3g_d18_research'
def item(name):return json.loads((FOLDER/name).read_text())

@pytest.mark.parametrize('grid',(1,2))
def test_rational_initial_beta_masses_and_legal_history(grid):
 m,p,e=load(ROOT);r=certify_initial_pair_extinct(m,p,e,grid=grid)
 assert r['schema']==SCHEMA and r['grid']==grid and r['beta_cell_count']==grid**4
 assert Q(r['exact_initial_Beta_mass_total'])==1
 assert 0<Q(r['continuous_density_lower_exact'])<Q(r['continuous_density_upper_exact'])
 assert r['all_two_first_birth_field_group_site_extent_configs_certified_for_extinction']
 assert r['two_survivors_or_mixed_survivor_newborn_histories_certified'] is False
 assert r['mandatory_abstention'] is True

@pytest.mark.parametrize('grid',(1,2,3))
def test_frozen_grid_comparison_and_q2_bounds(grid):
 row=item(f'D18_INITIAL_PAIR_EXTINCT_GRID_{grid}.json')
 src=item('D18_SOURCE_Q2_DIAGNOSTIC.json')
 assert row['schema']==SCHEMA and row['grid']==grid
 assert row['model_sha256']==src['model_sha256'] and row['exact_initial_Beta_mass_total']=='1'
 assert Q(row['continuous_density_lower_exact'])<Q.from_float(src['two_epoch_initial_two_both_extinct_source_q2_numeric'])<Q(row['continuous_density_upper_exact'])
 assert row['complete_continuous_W_q2_bias_or_posterior_certified'] is False

def test_ideal_q2_enclosure_contains_unchanged_source():
 row=item('D18_INITIAL_PAIR_EXTINCT_GRID_1.json')
 v=Q.from_float(item('D18_SOURCE_Q2_DIAGNOSTIC.json')['two_epoch_initial_two_both_extinct_source_q2_numeric'])
 assert Q(row['ideal_q2_lower_exact'])<=v<=Q(row['ideal_q2_upper_exact'])
 assert item('D18_SOURCE_Q2_DIAGNOSTIC.json')['first_pair_grid_worlds']==1024

def test_initial_pair_extinction_normalizer_source_parity_all_sites_and_partitions():
 m,p,epochs=load(ROOT);b=m.group.base
 ws=tuple((q,float(q)) for q in (Q(1,3),Q(1,2)))
 for together,sites in product((False,True),product((0,1),repeat=2)):
  part=((0,1),) if together else ((0,),(1,))
  oldcore=(0,2,((0,sites[0],(0.3,0.5)),(1,sites[1],(0.6,0.4))),part)
  row=b.population_kernel(_base_stub(m.group,oldcore))
  source=next(prob for survivors,k,prob in row if survivors==() and k==0)
  lower,upper=_p_zero_given_pair(sites[0],sites[1],together,
       Q.from_float(b.survival_by_site[sites[0]]),Q.from_float(b.survival_by_site[sites[1]]),Q.from_float(b.population_coupling))
  assert lower-Q(1,10**12)<=Q.from_float(source)<=upper+Q(1,10**12)

@pytest.mark.parametrize('field,sites,extents,W',[
 (0,(0,0),(0,0),(Q(1,4),Q(1,2),Q(1,2),Q(1,4))),
 (1,(0,1),(1,0),(Q(1,2),Q(1,4),Q(1,4),Q(3,4))),
 (0,(1,1),(0,1),(Q(3,4),Q(3,4),Q(1,4),Q(1,2))),
])
def test_t0_two_target_selected_likelihood_source_parity(field,sites,extents,W):
 m,p,ep=load(ROOT)
 r0=_w_response(m,field,W[0],W[0],W[1],W[1]);r1=_w_response(m,field,W[2],W[2],W[3],W[3])
 il,iu=_t0_pair_selected_likelihood(m,p,r0,r1,sites,extents)
 pair=((0,sites[0],tuple(float(q) for q in W[:2])),(1,sites[1],tuple(float(q) for q in W[2:])))
 core=(field,2,pair,((0,1),))
 value=selected_epoch_likelihood(m,(core,((0,extents[0]),(1,extents[1]))),ep[0],p,'A')
 assert il-Q(1,10**12)<=Q.from_float(value)<=iu+Q(1,10**12)

def test_source_free_fraction_merge_and_scientific_lock():
 m=merge(ROOT);ind=fractions(ROOT)
 assert m==item('D18_FINAL_MATHEMATICAL_CERTIFICATE.json')
 assert ind==item('D18_INDEPENDENT_FRACTION.json')
 assert Q(m['new_full_observation_evidence_lower_exact'])==Q(ind['new_floor_exact'])
 assert 0.0007728<m['new_full_observation_evidence_lower_display']<0.0007730
 assert m['two_initial_birth_survivor_histories_certified'] is False
 assert m['full_continuous_W_posterior_or_global_q2_bias_certified'] is False
 assert m['strict_N_first_epoch_disjointness_no_double_counting']

def test_independent_gauss_jacobi_inside_rational_enclosure():
 numeric=compute(ROOT)
 assert numeric==item('D18_INDEPENDENT_GAUSS_JACOBI.json')
 cert=item('D18_FINAL_MATHEMATICAL_CERTIFICATE.json')
 lo=Q(cert['complete_initial_pair_then_extinct_density_lower_exact']);hi=Q(cert['complete_initial_pair_then_extinct_density_upper_exact'])
 assert all(lo<Q.from_float(v)<hi for v in numeric['quadrature_order_results'].values())
 assert numeric['not_a_continuous_W_error_certificate']

def test_independent_105digit_source_free_witnesses():
 assert witnesses(ROOT)==item('D18_INDEPENDENT_105DIGIT_WITNESSES.json')

@pytest.mark.parametrize('budget,flag',[(0,False),(4,False),(True,False),(2,None),(2,1)])
def test_reject_unsupported_budget_and_inference_switches(budget,flag):
 with pytest.raises(Refusal):certify_initial_pair_extinct(*load(ROOT),grid=budget,include_ideal_q2=flag)

def test_reject_source_observation_mutation():
 m,p,e=load(ROOT)
 md=copy.deepcopy(m.to_dict());md['field_return_gain']+=0.001
 with pytest.raises(Refusal):certify_initial_pair_extinct(GaussianGroupBridgeModel.from_dict(md),p,e)
 pd=copy.deepcopy(p.to_dict());pd['shared_state_probability']+=0.001
 with pytest.raises(Refusal):certify_initial_pair_extinct(m,SelectedGaussianProfile.from_dict(pd),e)

def fixture(tmp_path):
 folder=tmp_path/'evidence/e7_e3g_d18_research';folder.mkdir(parents=True)
 for p in FOLDER.glob('*.json'):shutil.copy2(p,folder/p.name)
 old=tmp_path/'evidence/e7_e3g_d17_research';old.mkdir(parents=True)
 source=ROOT/'evidence/e7_e3g_d17_research'
 for name in ('D17_FINAL_MATHEMATICAL_CERTIFICATE.json','D17_FROZEN_CONTENT_HASHES.json'):
  shutil.copy2(source/name,old/name)
 return folder,old

def test_reject_forged_global_posterior_promotion(tmp_path):
 folder,old=fixture(tmp_path)
 path=folder/'D18_INITIAL_PAIR_EXTINCT_GRID_3.json'
 r=item(path.name);r['complete_continuous_W_q2_bias_or_posterior_certified']=True
 path.write_text(json.dumps(r))
 with pytest.raises(Refusal):merge(tmp_path)

def test_reject_changed_parent_and_missing_stage(tmp_path):
 folder,old=fixture(tmp_path)
 path=old/'D17_FINAL_MATHEMATICAL_CERTIFICATE.json';v=json.loads(path.read_text());v['mandatory_abstention']=False
 path.write_text(json.dumps(v))
 with pytest.raises(Refusal):merge(tmp_path)
 shutil.copy2(ROOT/'evidence/e7_e3g_d17_research/D17_FINAL_MATHEMATICAL_CERTIFICATE.json',path)
 (folder/'D18_INITIAL_PAIR_EXTINCT_GRID_2.json').unlink()
 with pytest.raises(FileNotFoundError):merge(tmp_path)

def test_reject_forged_source_diagnostic(tmp_path):
 folder,old=fixture(tmp_path)
 path=folder/'D18_SOURCE_Q2_DIAGNOSTIC.json';v=json.loads(path.read_text())
 v['no_source_program_or_quadrature_error_certification']=False
 path.write_text(json.dumps(v))
 with pytest.raises(Refusal):merge(tmp_path)
