"""Phase12 C06/C08: original k2/s1, shared survivor Beta probabilities, source-only."""
from __future__ import annotations
import copy,json
from pathlib import Path
from itertools import product
from functools import lru_cache
from fractions import Fraction as F
from hashlib import sha256
import pytest
from ffbbp import d24bt_phase12_k2_one_survivor as p
from ffbbp.d24bt_phase9_history_normalizer import count_mass,tight_box_tv,original
from ffbbp.d24bg_joint_child_simplex import I,SC
from tools.verify_d24bt_phase12_independent import verify,Reject,all_corners,direct_probability_range
from scripts.run_d24bt_phase12 import canonical
ROOT=Path(__file__).resolve().parent.parent
CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
@lru_cache(2)
def cert(c):return json.loads((ROOT/'evidence/d24bt_phase12'/f'{c}.D24BT_PHASE12_CERT.json').read_bytes())
@lru_cache(2)
def independent(c):return verify(ROOT,c,cert(c))

@pytest.mark.parametrize('c',CASES)
def test_source_compatible_positive_strict_improvement(c):
 x=cert(c); a,b=map(F,x['inherited_history_interval_exact']);l,u=map(F,x['intersected_history_interval_exact'])
 assert 0<a<l<u<b and x['strict_lower_history_improvement'] and x['strict_upper_history_improvement']
 assert F(x['new_source_conditional_count_TV_upper_exact'])<F(x['prior_phase11_count_TV_upper_exact'])
 assert x['active_count']==2 and x['active_endpoint']=='UPPER'

@pytest.mark.parametrize('c',CASES)
def test_corrected_outward_17_decimals(c):
 x=cert(c);tv=F(x['new_source_conditional_count_TV_upper_exact']);label=F(x['corrected_outward_17dp_TV_upper'])
 assert 0<=label-tv<F(1,10**17)

@pytest.mark.parametrize('c',CASES)
def test_raw_parent_group_and_histories(c):
 x=cert(c);y=x['source_conditional_calculation']
 assert y['history']=='2_births_one_survive_no_late' and y['parent_joint_cells']==64
 assert y['old_parent_identity_masks']==2 and y['shared_child_vertices']==4
 assert F(y['raw_group_sum_exact'])==1+F(1,2**54)
 assert len(x['ten_history_mass_intervals_exact'])==10 and set(y['field_pairs'])=={'0,0','0,1','1,0','1,1'}
 assert F(x['common_evidence_lower_exact'])>0

@pytest.mark.parametrize('c',CASES)
def test_exact_ten_history_source_recomposition(c):
 x=cert(c);z=[tuple(map(F,q)) for q in x['ten_history_mass_intervals_exact']]
 _,older,q=original(ROOT,c)
 assert z[8]!=older[8] and z[9]==older[9]
 assert tight_box_tv(count_mass(z),q)[0]==F(x['new_source_conditional_count_TV_upper_exact'])

@pytest.mark.parametrize('c',CASES)
def test_independent_144bit_enclosure_and_1024_vertices(c):
 x=independent(c)
 assert x['review_status']=='PASS_SCOPED_ONLY' and x['producer_history_and_field_pairs_enclose_independent']
 assert x['all_1024_ten_history_box_corners_recomputed']==1024
 assert x['original_native_SciPy_libm_error_proved'] is False

@pytest.mark.parametrize('c',CASES)
def test_certificate_is_exact_generated_file(c):
 x=cert(c);p0=ROOT/'evidence/d24bt_phase12'/f'{c}.D24BT_PHASE12_CERT.json'
 assert p0.read_bytes()==canonical(x)

@pytest.mark.parametrize('c',CASES)
def test_independent_review_is_exact_file(c):
 x=independent(c);p0=ROOT/'evidence/d24bt_phase12'/f'{c}.D24BT_PHASE12_INDEPENDENT_REVIEW.json'
 assert p0.read_bytes()==canonical(x)

@pytest.mark.parametrize('c',CASES)
def test_claim_guard_survives(c):
 x=cert(c)
 assert x['claim']=='SOFT_ONLY' and x['classification']=='PRIVATE'
 assert x['native_full_history_numeric_gate']=='NUMERIC_INCONCLUSIVE'
 assert not x['native_SciPy_fsum_libm_rounding_proved']
 assert not x['real_world_causal_actor_or_operational_authority']
 assert x['original_B001_B068_new_full_acceptances']==0

@pytest.mark.parametrize('code',[(0,0),(0,1),(1,0),(2,1),(3,0),(3,1)])
def test_normalized_child_probabilities(code):
 a=p._prob_range(code);c=direct_probability_range(code)
 assert len(a)==len(c)==2 and all(0<=u<=v<=SC for u,v in a)
 assert all(0<=u<=v<=1<<144 for u,v in c)
 assert all(F(x[0],SC)<=F(y[0],1<<144)<=F(y[1],1<<144)<=F(x[1],SC) for x,y in zip(a,c))

@pytest.mark.parametrize('seed',[2,4,8,16])
def test_normalized_shared_child_vertex_direct_rational(seed):
 table=tuple(I.enc(F(i+seed+1,70),F(i+seed+2,70)) for i in range(4))
 r=((SC//6,SC//2),(SC//5,SC*3//4))
 ans=p.child_shared_vertex2(table,r)
 values=[]
 for px,py in product(r[0],r[1]):
  w=(px*py,px*(SC-py),(SC-px)*py,(SC-px)*(SC-py))
  values.append((sum(F(z.l,SC)*F(v,SC**2) for z,v in zip(table,w)),
                 sum(F(z.h,SC)*F(v,SC**2) for z,v in zip(table,w))))
 assert F(ans.l,SC)<=min(v[0] for v in values)
 assert F(ans.h,SC)>=max(v[1] for v in values)

@pytest.mark.parametrize('what,value',[('claim','NATIVE_PROVED'),('native_full_history_numeric_gate','NUMERIC_CERTIFIED'),('native_SciPy_fsum_libm_rounding_proved',True),('original_B001_B068_new_full_acceptances',1)])
def test_reviewer_rejects_promoted_claim(what,value):
 x=copy.deepcopy(cert(CASES[0]));x[what]=value
 with pytest.raises(Reject):verify(ROOT,CASES[0],x)

def test_cross_case_refusal():
 with pytest.raises(Exception):p.run(ROOT,'C05_B1_scheduled_missing')

def test_frozen_prerequisite_identity_and_unaltered_prior():
 for c in CASES:
  path=ROOT/'evidence/d24bt_phase11'/f'{c}.D24BT_PHASE11_CERT.json'
  assert sha256(path.read_bytes()).hexdigest()==p.PRIOR_CERT_SHA[c]
  assert p._source_guard(ROOT,c)==path

def test_reviewer_fails_for_invalid_parent_source():
 with pytest.raises((Reject,FileNotFoundError)):verify(Path('/tmp/nonexistent-source-FFBBP'),CASES[0],cert(CASES[0]))

def test_summary_blocks_native_claim():
 d=json.loads((ROOT/'evidence/d24bt_phase12/D24BT_PHASE12_SCOPED_SUMMARY.json').read_text())
 assert d['original_native_history_numeric_gate']=='NUMERIC_INCONCLUSIVE'
 assert d['original_native_SciPy_libm_fsum_betaincinv_rounding_proved'] is False
 assert d['independent_cases_reviewed']==2
