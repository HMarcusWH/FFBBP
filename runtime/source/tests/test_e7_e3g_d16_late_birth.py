"""D16 source-bound tests: exact-rational enclosures, frozen identities, refusals."""
import copy,json,shutil
from pathlib import Path
from fractions import Fraction as Q
from itertools import product
import pytest
from ffbbp.common import Refusal
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile,SelectedGaussianEpoch,selected_epoch_likelihood
from ffbbp.e7_e3g_d16_late_birth import (_pre,_two_birth_spatial_00,_two_newborn_marked_likelihood,
 _w_response,certify_late_birth_histories,SCHEMA)
from scripts.e7_e3g_d16_freeze import merge
from scripts.e7_e3g_d16_independent_fraction import audit

ROOT=Path(__file__).resolve().parents[1]
EVID=ROOT/'evidence/e7_e3g_d16_research'

def scenario():
 s=json.loads((ROOT/'evidence/e7_e3g_d7_research/D7_SCENARIO_T2_SECOND_MARK.json').read_text())
 return (GaussianGroupBridgeModel.from_dict(s['model']),
  SelectedGaussianProfile.from_dict(s['profile']),
  tuple(SelectedGaussianEpoch.from_dict(x) for x in s['epochs']))

def item(name):return json.loads((EVID/name).read_text())

@pytest.mark.parametrize('single,two',[(1,1),(2,1)])
def test_exact_source_ideal_cell_mass(single,two):
 m,p,e=scenario();r=certify_late_birth_histories(m,p,e,single_grid=single,two_grid=two)
 assert r['schema']==SCHEMA and r['mandatory_abstention']
 assert Q(r['single_initial_Beta_product_mass_exact'])==1
 assert Q(r['two_initial_Beta_product_mass_exact'])==1
 assert Q(r['single_continuous_W_density_lower_exact'])>0
 assert Q(r['two_restricted_continuous_W_density_lower_exact'])>0
 assert r['all_remaining_histories_or_full_bias_certified'] is False
 assert r['surviving_pair_or_all_two_newborn_states_certified'] is False

@pytest.mark.parametrize('file', ['D16_LATE_1_1.json','D16_LATE_2_1.json','D16_LATE_4_2.json','D16_LATE_8_3.json'])
def test_frozen_stage_q2_bracket(file):
 row=item(file);ref=item('D16_UNMODIFIED_SOURCE_Q2.json')
 for tag,src in [('single','single_newborn_q2_numeric'),('two_restricted','restricted_two_newborn_q2_numeric')]:
  a,b=(Q(row[f'ideal_q2_{tag}_{z}_exact']) for z in ('lower','upper'))
  x=Q.from_float(ref[src])
  assert a-Q(1,10**14)<=x<=b+Q(1,10**14)
  assert Q(row[f'{tag}_continuous_W_density_lower_exact'])<=Q(row[f'{tag}_continuous_W_density_upper_exact'])


def test_strongest_frozen_disjoint_history_floor():
 r=merge(ROOT);s=item('D16_FINAL_MATHEMATICAL_CERTIFICATE.json')
 assert r==s
 assert 0.00070<float(Q(s['new_full_observation_evidence_lower_FIVE_disjoint_classes_exact']))<0.00072
 assert 1.9<s['increase_factor_vs_D15_display']<2.01
 assert s['full_continuous_W_evidence_error_or_posterior_certified'] is False
 assert s['both_survivors_full_group_population_histories_certified'] is False


def test_independent_fraction_exact_recompute():
 assert audit(ROOT)==item('D16_INDEPENDENT_FRACTION.json')


def test_source_path_subset_counts():
 s=item('D16_UNMODIFIED_SOURCE_Q2.json')
 assert s['empty_first_epoch_worlds']==2
 assert s['single_eligible_paths']==64
 assert s['two_restricted_eligible_paths']==16
 assert s['no_quadrature_error_or_floating_point_certification']


def test_source_free_numerical_inside_proof_enclosure():
 f=item('D16_FINAL_MATHEMATICAL_CERTIFICATE.json')
 num=item('D16_INDEPENDENT_GAUSS_JACOBI.json')
 lo=Q(f['complete_zero_then_one_birth_stratum_density_lower_exact'])
 hi=Q(f['complete_zero_then_one_birth_stratum_density_upper_exact'])
 l2=Q(f['restricted_zero_then_two_birth_branch_density_lower_exact'])
 h2=Q(f['restricted_zero_then_two_birth_branch_density_upper_exact'])
 for values in num['orders'].values():
  assert lo<Q.from_float(values['single'])<hi
  assert l2<Q.from_float(values['restricted_two'])<h2


def test_four_source_free_marked_and_spatial_witnesses():
 v=item('D16_INDEPENDENT_95DIGIT_WITNESSES.json')
 assert v['all_four_marked_and_spatial_witnesses_contained'] is True
 assert len(v['cases'])==4
 assert all(r['enclosed_spatial'] and r['enclosed_marked_likelihood'] for r in v['cases'])

@pytest.mark.parametrize('ws',[(Q(1,4),Q(1,2),Q(3,4),Q(1,4)),(Q(1,2),Q(1,2),Q(1,2),Q(1,2))])
def test_selected_two_target_source_parity_without_promotion(ws):
 m,p,ep=scenario()
 r0=_w_response(m,0,ws[0],ws[0],ws[1],ws[1])
 r1=_w_response(m,0,ws[2],ws[2],ws[3],ws[3])
 lo,hi=_two_birth_spatial_00(m,r0,r1)
 group=((0,),(1,))
 state=((0,2,((0,0,tuple(map(float,ws[:2]))),(1,0,tuple(map(float,ws[2:])))),group),((0,0),(1,0)))
 src=dict(m.group.spatial_kernel(None,(0,1),group,0,(tuple(map(float,ws[:2])),tuple(map(float,ws[2:])))))
 assert lo-Q(1,10**13)<=Q.from_float(src[(0,0)])<=hi+Q(1,10**13)
 a,b=_two_newborn_marked_likelihood(m,p,r0,r1)
 num=selected_epoch_likelihood(m,state,ep[1],p,'A')
 assert a-Q(1,10**13)<=Q.from_float(num)<=b+Q(1,10**13)

@pytest.mark.parametrize('bad_one,bad_two', [(True,1),(0,1),(17,1),(1,True),(1,0),(1,5)])
def test_reject_unsupported_budgets(bad_one,bad_two):
 m,p,e=scenario()
 with pytest.raises(Refusal):certify_late_birth_histories(m,p,e,single_grid=bad_one,two_grid=bad_two)


def test_reject_altered_source_model_and_mark():
 m,p,e=scenario()
 changed=copy.deepcopy(m.to_dict());changed['field_return_gain']+=.01
 with pytest.raises(Refusal):certify_late_birth_histories(GaussianGroupBridgeModel.from_dict(changed),p,e,single_grid=1,two_grid=1)
 alt=copy.deepcopy(p.to_dict());alt['shared_state_probability']+=.01
 with pytest.raises(Refusal):certify_late_birth_histories(m,SelectedGaussianProfile.from_dict(alt),e,single_grid=1,two_grid=1)


def stage_fixture(tmp_path):
 # Parent prior/hash and all D16 stages copied, so deliberate mutation cannot
 # affect actual frozen evidence tree.
 p=tmp_path/'evidence/e7_e3g_d16_research';p.mkdir(parents=True)
 for x in EVID.glob('*.json'):shutil.copy2(x,p/x.name)
 d=tmp_path/'evidence/e7_e3g_d15_research';d.mkdir(parents=True)
 root=ROOT/'evidence/e7_e3g_d15_research'
 for x in ('D15_FINAL_MATHEMATICAL_CERTIFICATE.json','D15_FROZEN_CONTENT_HASHES.json'):
  shutil.copy2(root/x,d/x)
 return p,d


def test_reject_missing_stage_and_forged_claim(tmp_path):
 folder,_=stage_fixture(tmp_path)
 (folder/'D16_LATE_8_3.json').unlink()
 with pytest.raises((FileNotFoundError,Refusal)):merge(tmp_path)
 shutil.copy2(EVID/'D16_LATE_8_3.json',folder/'D16_LATE_8_3.json')
 path=folder/'D16_LATE_8_3.json';row=json.loads(path.read_text());row['full_source_posterior_certified']=True
 path.write_text(json.dumps(row))
 with pytest.raises(Refusal):merge(tmp_path)


def test_reject_parent_or_independent_diagnostic_tamper(tmp_path):
 folder,parent=stage_fixture(tmp_path)
 path=parent/'D15_FINAL_MATHEMATICAL_CERTIFICATE.json';row=json.loads(path.read_text());row['claim']='PRODUCTION';path.write_text(json.dumps(row))
 with pytest.raises(Refusal):merge(tmp_path)
 shutil.copy2(ROOT/'evidence/e7_e3g_d15_research/D15_FINAL_MATHEMATICAL_CERTIFICATE.json',path)
 path=folder/'D16_UNMODIFIED_SOURCE_Q2.json';row=json.loads(path.read_text());row['model_sha256']='0'*64;path.write_text(json.dumps(row))
 with pytest.raises(Refusal):merge(tmp_path)
