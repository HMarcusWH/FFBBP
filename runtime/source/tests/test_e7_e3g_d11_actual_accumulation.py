"""D11 dyadic source arithmetic and strict bounded claim discipline."""
import json,copy
from fractions import Fraction as F
from pathlib import Path
import pytest
from ffbbp.common import Refusal
from ffbbp.e7_e3g_d11_actual_accumulation import _dyad,K
from ffbbp.e7_e3g_d11_reported_coordinate_certificate import certify_reported_coordinates

E=Path(__file__).resolve().parents[1]/'evidence/e7_e3g_d11_research'

def read(name):return json.loads((E/name).read_text())


def inputs():
 return (read('D11_COMPOSED_MARK_AND_TRANSITION_ONLY_RATIO.json'),
         read('D11_ACTUAL_BINARY64_FSUM_DYADIC_REPORT.json'),
         read('D11_UNMODIFIED_SOURCE_D4_SECOND_MARK.json'))


def test_exact_dyadic_integer_translation():
 for x in (0.0,0.25,0.1,0.7,1e-20):
  a,e=_dyad(x)
  assert F(a,2**e)==F.from_float(x)


def test_certified_source_reproduced():
 m,a,s=inputs();z=certify_reported_coordinates(m,a,s)
 assert z['original_pristine_D4_reported_outputs_verified_equal'] is True
 assert z['total_T2_q2_arcs']==1153156
 assert len(z['categorical_posterior_coordinates_verified'])==4
 assert 0<F(z['maximum_certified_source_to_ideal_fixed_W_categorical_posterior_abs_error_upper_exact'])<F(1,10**8)
 assert z['certificate_is_over_entire_terminal_event_posterior'] is False


def test_refuses_source_mismatch():
 m,a,s=inputs();x=dict(s);x['posterior_grouped_binary64']+=1e-5
 with pytest.raises(Refusal):certify_reported_coordinates(m,a,x)


def test_refuses_partial_epoch_paths():
 m,a,s=inputs();x=dict(s);x['full_transition_arcs']-=1
 with pytest.raises(Refusal):certify_reported_coordinates(m,a,x)


def test_refuses_wrong_source_status():
 m,a,s=inputs();x=dict(s);x['decision']='COLLAPSE_ALLOWED'
 with pytest.raises(Refusal):certify_reported_coordinates(m,a,x)


def test_source_evidence_rounding_is_small():
 _,a,_=inputs()
 assert 0<=F(a['source_binary64_nested_fsum_evidence_absolute_error_upper_exact'])<F(1,10**15)
 assert a['second_epoch_arcs']==1153156
 assert a['all_ordered_emission_signature_cache_lengths']==[546,10914]


def test_refuses_false_scientific_promotion():
 m,a,s=inputs();x=dict(m);x['full_source_numeric_posterior_certified']=True
 with pytest.raises(Refusal):certify_reported_coordinates(x,a,s)
