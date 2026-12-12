"""D19 frozen two-initial-birth, exactly one-survivor exact-Beta proof tests."""
from __future__ import annotations
from pathlib import Path
from fractions import Fraction as Q
from itertools import product
import json,copy,shutil
import pytest
from ffbbp.common import Refusal
from ffbbp.continuous_influence import _base_stub
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile
from ffbbp.e7_e3g_d19_initial_pair_single_survivor import (
  SCHEMA,_one_survivor_probability,certify_initial_pair_one_survivor,
  _survivor_child_expectation)
from ffbbp.e7_e3g_d15_survivor_bernstein import _conditional_moment_box
from ffbbp.e7_e3g_d18_initial_pair_extinct import _p_zero_given_pair
from scripts.e7_e3g_d16_freeze import load
from scripts.e7_e3g_d19_freeze import merge
from scripts.e7_e3g_d19_independent_fraction import check as independent_fraction
from scripts.e7_e3g_d19_independent_witnesses import check as independent_witnesses
from scripts.e7_e3g_d19_independent_qmc import compute as independent_sobol
ROOT=Path(__file__).resolve().parents[1]
EVIDENCE=ROOT/'evidence/e7_e3g_d19_research'
def get(name):return json.loads((EVIDENCE/name).read_text())

@pytest.mark.parametrize('grid,radius',[(1,None),(2,None),(2,Q(2,5))])
def test_bounded_grid_replay(grid,radius):
 m,p,e=load(ROOT);r=certify_initial_pair_one_survivor(m,p,e,grid=grid,moment_radius=radius)
 assert r['schema']==SCHEMA and r['claim']=='SOFT_ONLY'
 assert r['grid']==grid and r['cell_count']==grid**4
 assert r['path_contribution_terms']==grid**4*256
 assert r['exact_birth_Beta_partition_mass']=='1'
 assert 0<Q(r['continuous_density_lower_exact'])<Q(r['continuous_density_upper_exact'])
 assert r['mandatory_abstention'] is True
 assert not r['full_continuous_W_posterior_or_q2_bias_certified']

@pytest.mark.parametrize('grid,radius,name',[
 (1,None,'D19_INITIAL_PAIR_SINGLETON_G1.json'),
 (2,None,'D19_INITIAL_PAIR_SINGLETON_G2.json'),
 (2,Q(2,5),'D19_INITIAL_PAIR_SINGLETON_G2_MOMENTS.json')])
def test_stage_exact_equality(grid,radius,name):
 result=certify_initial_pair_one_survivor(*load(ROOT),grid=grid,moment_radius=radius)
 assert result==get(name)

def test_survivor_joint_population_exact_source_all_site_group_masks():
 m,p,e=load(ROOT);b=m.group.base
 for together,sites,survivor in product((False,True),product((0,1),repeat=2),(0,1)):
  w=((0,sites[0],(0.3,0.5)),(1,sites[1],(0.6,0.4)))
  world=(0,2,w,((0,1),) if together else ((0,),(1,)))
  row=b.population_kernel(_base_stub(m.group,world))
  actual=next(p for ids,k,p in row if ids==(survivor,) and k==0)
  theory=_one_survivor_probability(Q.from_float(b.survival_by_site[sites[0]]),
    Q.from_float(b.survival_by_site[sites[1]]),together,Q.from_float(b.population_coupling),survivor)
  assert theory[0]-Q(1,10**12)<=Q.from_float(actual)<=theory[1]+Q(1,10**12)

def test_all_zero_one_two_survivor_masks_partition_one_joint_normalizer():
 m,p,e=load(ROOT);b=m.group.base
 for together,sites in product((False,True),product((0,1),repeat=2)):
  s0=Q.from_float(b.survival_by_site[sites[0]]);s1=Q.from_float(b.survival_by_site[sites[1]])
  eta=Q.from_float(b.population_coupling)
  z=_p_zero_given_pair(sites[0],sites[1],together,s0,s1,eta)
  a=_one_survivor_probability(s0,s1,together,eta,0)
  c=_one_survivor_probability(s0,s1,together,eta,1)
  assert 0<z[0]+a[0]+c[0]<1
  assert z[1]+a[1]+c[1]<1

def test_conditional_beta_mean_variance_and_probability_lower():
 m,p,e=load(ROOT)
 for j in (0,1):
  box,tail,var=_conditional_moment_box(m,j,Q(1,4),Q(3,4),Q(2,5))
  assert 0<=box[0]<box[1]<=1 and Q(0)<=tail<1
  assert var>=0 and tail<=var/Q(2,5)**2

def test_conditional_moment_refinement_valid_intersection():
 crude=get('D19_INITIAL_PAIR_SINGLETON_G2.json')
 improved=get('D19_INITIAL_PAIR_SINGLETON_G2_MOMENTS.json')
 assert Q(improved['continuous_density_lower_exact'])>=Q(crude['continuous_density_lower_exact'])
 assert Q(improved['continuous_density_upper_exact'])<=Q(crude['continuous_density_upper_exact'])
 assert Q(improved['conditional_child_mass_lower_exact'])>0

def test_frozen_source_numeric_inside_every_rational_stage():
 src=get('D19_UNMODIFIED_SOURCE_Q2.json');value=Q.from_float(src['numeric_q2_stratum_contribution'])
 assert src['second_epoch_complete_singleton_paths']==65536
 for row in ('D19_INITIAL_PAIR_SINGLETON_G1.json','D19_INITIAL_PAIR_SINGLETON_G2.json','D19_INITIAL_PAIR_SINGLETON_G2_MOMENTS.json'):
  x=get(row)
  assert Q(x['continuous_density_lower_exact'])<value<Q(x['continuous_density_upper_exact'])

def test_independent_105digit_singleton_witnesses():
 assert independent_witnesses(ROOT)==get('D19_INDEPENDENT_105DIGIT_WITNESSES.json')

def test_source_free_scrambled_sobol_numerical_diagnostic():
 assert independent_sobol(ROOT)==get('D19_INDEPENDENT_SOBOL_DIAGNOSTIC.json')

def test_exact_fraction_independent_disjoint_merge():
 assert independent_fraction(ROOT)==get('D19_INDEPENDENT_FRACTION.json')
 assert merge(ROOT)==get('D19_FINAL_MATHEMATICAL_CERTIFICATE.json')
 d=merge(ROOT)
 assert d['disjoint_N0_two_N1_singleton_vs_D18_N1_zero_proved']
 assert Q(d['new_full_observation_evidence_lower_exact'])>Q(d['inherited_D18_full_observation_evidence_lower_exact'])
 assert d['all_two_initial_birth_two_survivor_histories_certified'] is False
 assert d['global_evidence_q2_error_or_continuous_W_posterior_certified'] is False

@pytest.mark.parametrize('grid,radius',[(0,None),(4,None),(True,None),(2,Q(1,2)),(2,True),(2,1)])
def test_reject_unsupported_grid_or_child_tail_bounds(grid,radius):
 with pytest.raises(Refusal):certify_initial_pair_one_survivor(*load(ROOT),grid=grid,moment_radius=radius)

def test_source_and_nuisance_observation_mutations_refused():
 m,p,e=load(ROOT)
 data=copy.deepcopy(m.to_dict());data['field_return_gain']+=0.001
 with pytest.raises(Refusal):certify_initial_pair_one_survivor(GaussianGroupBridgeModel.from_dict(data),p,e)
 pd=copy.deepcopy(p.to_dict());pd['shared_state_probability']+=0.001
 with pytest.raises(Refusal):certify_initial_pair_one_survivor(m,SelectedGaussianProfile.from_dict(pd),e)

def _fixture(tmp_path):
 folder=tmp_path/'evidence/e7_e3g_d19_research';folder.mkdir(parents=True)
 for source in EVIDENCE.glob('*.json'):shutil.copy2(source,folder/source.name)
 previous=tmp_path/'evidence/e7_e3g_d18_research';previous.mkdir(parents=True)
 for name in ('D18_FINAL_MATHEMATICAL_CERTIFICATE.json','D18_FROZEN_CONTENT_HASHES.json'):
  shutil.copy2(ROOT/'evidence/e7_e3g_d18_research'/name,previous/name)
 return folder,previous

def test_forged_full_posterior_claim_refused(tmp_path):
 folder,parent=_fixture(tmp_path);file=folder/'D19_INITIAL_PAIR_SINGLETON_G2_MOMENTS.json'
 row=json.loads(file.read_text());row['full_continuous_W_posterior_or_q2_bias_certified']=True
 file.write_text(json.dumps(row))
 with pytest.raises(Refusal):merge(tmp_path)

def test_changed_parent_proof_refused(tmp_path):
 folder,parent=_fixture(tmp_path);file=parent/'D18_FINAL_MATHEMATICAL_CERTIFICATE.json'
 row=json.loads(file.read_text());row['mandatory_abstention']=False
 file.write_text(json.dumps(row))
 with pytest.raises(Refusal):merge(tmp_path)

def test_missing_proof_stage_or_forged_source_numeric_refused(tmp_path):
 folder,parent=_fixture(tmp_path);file=folder/'D19_UNMODIFIED_SOURCE_Q2.json'
 row=json.loads(file.read_text());row['no_floating_point_or_continuous_W_quadrature_certification']=False
 file.write_text(json.dumps(row))
 with pytest.raises(Refusal):merge(tmp_path)
 shutil.copy2(EVIDENCE/file.name,file)
 (folder/'D19_INITIAL_PAIR_SINGLETON_G2.json').unlink()
 with pytest.raises(FileNotFoundError):merge(tmp_path)
