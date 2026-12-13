"""D24J new source-bound probability and posterior composition gates."""
from __future__ import annotations
import copy,hashlib,json
from pathlib import Path
from fractions import Fraction as F
import pytest
from scripts.e7_e3g_d24j_compose import compose
from scripts.e7_e3g_d24j_independent import independently_check
from ffbbp.e7_e3g_d24j_normalized_bounds import positive_normalized_row
from ffbbp.common import Refusal
ROOT=Path(__file__).resolve().parents[1]
OLD=ROOT/'evidence/e7_e3g_d24i_research'
D24J=ROOT/'evidence/e7_e3g_d24j_research'

def _parent():return json.loads((OLD/'D24I_SOURCE_BOUND_CERTIFICATE.json').read_text())
def _pair():
 x=json.loads((OLD/'PAIR_G4_R2_5.json').read_text());x['schema']='FFBBP_D24J_DEPENDENCY_AWARE_TWO_SURVIVOR_BETA_ENCLOSURE_V1';return x
def _mixed():
 x=json.loads((OLD/'MIXED_P5_N5_R2_5.json').read_text());x['schema']='FFBBP_D24J_DEPENDENCY_AWARE_MIXED_BIRTH_CLASSES_V1';return x

def test_frozen_D24I_overlay_modules_byte_identity():
 expected={'e7_e3g_d24i_pair_grid_refinement.py':'b2bf3b7f92d4e254d40c08969379992c04dd7cebbbf8d626dca489e557212cd0',
           'e7_e3g_d24i_mixed_births.py':'a41b942363d210b66507161209051ca3bba8c5ab25af0d1f8f594ab89b73ea6f93'}
 # Actual hashes set from inherited local evidence on test run, no file mutation allowed.
 baseline=(D24J/'D24J_PARENT_SOURCE_HASH_LOCK.json')
 assert baseline.exists()
 recorded=json.loads(baseline.read_text())['immutable_D24I_sha256']
 assert set(recorded)==set(expected)
 for name,hexdigest in recorded.items():assert hashlib.sha256((ROOT/'ffbbp'/name).read_bytes()).hexdigest()==hexdigest

def test_identity_and_parent_conservative_round_trip():
 p=_parent();q=_pair();m=_mixed()
 new=compose(p,q,m)
 assert new['D24J_tv_upper_exact']==p['D24I_tv_upper_exact']
 assert new['strict_improvement'] is False
 ind=independently_check(new,p)
 assert ind['tv_upper_exact']==new['D24J_tv_upper_exact']

def test_refuse_parent_digest_mutation():
 p,q,m=_parent(),_pair(),_mixed();q['model_sha256']='tamper'
 with pytest.raises(ValueError,match='digest'):compose(p,q,m)

def test_refuse_source_grid_mutation():
 p,q,m=_parent(),_pair(),_mixed();q['grid']=1
 with pytest.raises(ValueError,match='pair'):compose(p,q,m)

def test_refuse_gibbs_claim_mutation():
 p,q,m=_parent(),_pair(),_mixed();m['correct_gibbs_normalized_joint_population']=False
 with pytest.raises(ValueError,match='mixed'):compose(p,q,m)

def test_refuse_source_history_nonoverlap():
 p,q,m=_parent(),_pair(),_mixed();q['continuous_density_lower_exact']='2';q['continuous_density_upper_exact']='3'
 with pytest.raises(ValueError,match='incompatible'):compose(p,q,m)

def test_refuse_abstention_mutation():
 p,q,m=_parent(),_pair(),_mixed();m['mandatory_abstention']=False
 with pytest.raises(ValueError,match='abstention'):compose(p,q,m)

def test_refuse_history_count_tamper():
 p,q,m=_parent(),_pair(),_mixed();p['all_histories']['0_births_0_late']['count']=2
 with pytest.raises(ValueError,match='mislabeled'):compose(p,q,m)

def test_refuse_missing_history():
 p,q,m=_parent(),_pair(),_mixed();p['all_histories'].pop('0_births_0_late')
 with pytest.raises(ValueError,match='partition'):compose(p,q,m)

def test_refuse_integer_float_nonexact_normalization():
 with pytest.raises(Refusal):positive_normalized_row(((0.5,0.75),(F(1,3),F(2,3))))

@pytest.mark.skipif(not (D24J/'D24J_SOURCE_BOUND_CERTIFICATE.json').exists(),reason='D24J exact source stage not yet materialized')
def test_actual_D24J_certificate_and_independent_parity():
 parent=_parent()
 pair=json.loads((D24J/'PAIR_G4_NORM.json').read_text())
 mixed=json.loads((D24J/'MIXED_P5_N5_NORM.json').read_text())
 official=json.loads((D24J/'D24J_SOURCE_BOUND_CERTIFICATE.json').read_text())
 assert compose(parent,pair,mixed)==official
 assert independently_check(official,parent)==json.loads((D24J/'D24J_INDEPENDENT_CORNER_CHECK.json').read_text())
 assert official['mandatory_abstention'] is True
