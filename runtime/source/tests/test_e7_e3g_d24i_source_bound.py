"""D24I add-only source-bound continuous-Beta stage and composition tests."""
from pathlib import Path
import copy,hashlib,json,pytest
from fractions import Fraction as F
from ffbbp.common import Refusal
from ffbbp.e7_e3g_d24i_pair_grid_refinement import certify_pair_refined_grid
from ffbbp.e7_e3g_d24i_mixed_births import certify_mixed_births
from scripts.e7_e3g_d24i_compose import compose
from scripts.e7_e3g_d24i_independent import inspect

ROOT=Path(__file__).resolve().parents[1]
P=ROOT/'evidence/e7_e3g_d24i_research'
OLD=ROOT/'evidence/e7_e3g_d23_research/D23_REFINED_CARDINALITY_Q2_CERTIFICATE.json'
D22=ROOT/'evidence/e7_e3g_d22_research/D22_GLOBAL_CARDINALITY_Q2_CERTIFICATE.json'
def get(n):return json.loads((P/n).read_text())
def inputs():return (json.loads(OLD.read_text()),get('PAIR_G4_R2_5.json'),get('MIXED_P5_N5_R2_5.json'),json.loads(D22.read_text()))

def test_frozen_source_modules_unchanged():
 a={'e7_e3g_d23_pair_grid_refinement.py':'fdbf1c626de093e8d42b74d39acfc91ad42fdd573dcd4bc4d54b7db86b661cac','e7_e3g_d21_mixed_births.py':'a292332e4ceec12616bb20d45648bc3bb6d0c87069217421641019b01c85e8a4'}
 for f,h in a.items():assert hashlib.sha256((ROOT/'ffbbp'/f).read_bytes()).hexdigest()==h

def test_enclosure_math_and_ten_history_recomposition():
 c=compose(*inputs());f=get('D24I_SOURCE_BOUND_CERTIFICATE.json')
 assert c==f and c['certified_strict_improvement']
 assert F(c['D24I_tv_upper_exact'])<F(c['parent_D23_tv_upper_exact'])
 assert c['claim']=='SOFT_ONLY' and c['mandatory_abstention'] is True
 assert len(c['all_histories'])==10
 assert sum(F(v['q2_exact']) for v in c['terminal_probabilities'].values())==1

def test_independent_1024_corners():
 r=inspect(P/'D24I_SOURCE_BOUND_CERTIFICATE.json',OLD)
 assert r==get('D24I_INDEPENDENT_RECOMPOSITION.json')
 assert r['history_corners_tested']==1024 and r['joint_with_D12_numeric_vertices_tested']==4096

def test_factor_lock_and_observation():
 a=get('D24I_SOURCE_FACTOR_AUDIT.json');p=get('D24I_PARENT_LOCK.json')
 assert a['identity']['model']=='cdc86bdf9b1bf449050088790c6f054f8a7be5d5113a3a8049f6eaf3952bddb6'
 assert a['opportunity_mask_exact'][0][0]['status']=='SCHEDULED_MISSING'
 assert a['opportunity_mask_exact'][0][1]['status']=='ACTIVE'
 assert a['opportunity_mask_exact'][1][1]['marks']==[[0.25]]
 assert p['D9_historical_archive_bytes_verified'] is False
 assert a['mandatory_ABSTAIN'] is True

def test_invalid_high_pair_grid_refuses():
 with pytest.raises(Refusal):certify_pair_refined_grid(None,None,None,grid=5)

def test_invalid_high_parent_grid_refuses():
 with pytest.raises(Refusal):certify_mixed_births(None,None,None,parent_grid=6)

def test_invalid_high_newborn_grid_refuses():
 with pytest.raises(Refusal):certify_mixed_births(None,None,None,newborn_grid=6)

def test_source_identity_tamper_refuses():
 a,b,c,d=inputs();b=copy.deepcopy(b);b['model_sha256']='BAD'
 with pytest.raises(ValueError,match='identity'):compose(a,b,c,d)

def test_stage_grid_tamper_refuses():
 a,b,c,d=inputs();b=copy.deepcopy(b);b['grid']=3
 with pytest.raises(ValueError,match='pair'):compose(a,b,c,d)

def test_population_gibbs_tamper_refuses():
 a,b,c,d=inputs();c=copy.deepcopy(c);c['correct_gibbs_normalized_joint_population']=False
 with pytest.raises(ValueError,match='mixed'):compose(a,b,c,d)

def test_source_stage_insufficient_overlap_refuses():
 a,b,c,d=inputs();b=copy.deepcopy(b);b['continuous_density_lower_exact']='1/100';b['continuous_density_upper_exact']='1/50'
 with pytest.raises(ValueError,match='incompatible'):compose(a,b,c,d)

def test_history_omission_refuses():
 a,b,c,d=inputs();a=copy.deepcopy(a);a['refined_strata'].pop('0_births_0_late')
 with pytest.raises(ValueError,match='baseline'):compose(a,b,c,d)

def test_q2_non_normalized_refuses():
 a,b,c,d=inputs();d=copy.deepcopy(d);d['three_terminal_cardinality_events']['N2_live_2']['source_q2_exact']='1/2'
 with pytest.raises(ValueError,match='q2'):compose(a,b,c,d)

def test_abstention_tamper_refuses():
 a,b,c,d=inputs();c=copy.deepcopy(c);c['mandatory_abstention']=False
 with pytest.raises(ValueError,match='claim boundary'):compose(a,b,c,d)
