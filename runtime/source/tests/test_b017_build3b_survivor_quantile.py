"""Build3B source-pinned exact rational survivor inverse-Beta proof gates."""
from __future__ import annotations
from fractions import Fraction as F
from pathlib import Path
import json
import pytest

from ffbbp.b017_build3b_survivor_quantile import (
    SCHEMA, PARENT_RADIUS, CHILD_RADIUS, _power_bounds, _integral_bounds,
    beta_cdf_bounds_rational, certify_survivors, outward_decimal)
from ffbbp.common import Refusal

ROOT=Path(__file__).resolve().parents[1]
PROTO=ROOT/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
EVIDENCE=ROOT/'evidence/b017_build3b_stage'

@pytest.mark.parametrize('cid',['C06_B1_unavailable_unscheduled','C08_B1_shift_minus025'])
def test_survivor_all_scoped_nodes_recomputed(cid):
    obj=certify_survivors(PROTO,cid)
    saved=json.loads((EVIDENCE/(cid+'_build3b_survivor_beta_certificate.json')).read_bytes())
    assert obj==saved
    assert obj['schema']==SCHEMA
    assert len(obj['survivor_node_certificates'])==16
    assert len(obj['initial_node_certificates'])==4
    assert F(obj['minimum_strict_rational_margin'])>0
    assert F(obj['parent_propagated_survivor_beta_abs_error_upper'])==CHILD_RADIUS
    assert F(obj['initial_beta_node_abs_error_upper'])==PARENT_RADIUS
    assert obj['complete_C06_C08_source_integrands_certified'] is False
    assert obj['continuous_beta_quadrature_error_certified'] is False
    assert obj['operational_claim_authorized'] is False

@pytest.mark.parametrize('a,b,x',[(F(2),F(2),F(1,2)),(F(5,2),F(2),F(1,4)),
    (F(14,3),F(25,3),F(1,4)),(F(54,10),F(71,10),F(6,10)),(F(11,2),F(7,2),F(3,4)),
    (F(17,2),F(81,20),F(9,10))])
def test_beta_cdf_has_independent_mpmath_diagnostic(a,b,x):
    from mpmath import mp
    lo,hi=beta_cdf_bounds_rational(a,b,x)
    with mp.workdps(85):
        def mpq(t):return mp.mpf(t.numerator)/mp.mpf(t.denominator)
        number=mp.betainc(mpq(a),mpq(b),0,mpq(x),regularized=True)
        # independent high-precision software diagnostic, NOT mathematically rigorous
        # (rigor comes from the all-rational bounds, not this comparison).
        assert mpq(lo)-mp.mpf('1e-75') <= number <= mpq(hi)+mp.mpf('1e-75')
    assert 0<lo<=hi<1

@pytest.mark.parametrize('x,e',[(F(1,4),F(2)),(F(1,2),F(5,2)),(F(7,8),F(4,3)),(F(1,3),F(11,6))])
def test_fixed_power_bracket(x,e):
    lo,hi=_power_bounds(x,e)
    assert 0<lo<=hi<1
    if e.denominator==1:
        assert lo<=x**e.numerator<=hi

@pytest.mark.parametrize('x',[F(1,1000),F(1,4),F(1,2)])
def test_pos_beta_integral_bounds(x):
    l,h=_integral_bounds(F(5,2),F(2),x)
    # Beta(5/2,2): J(x)=(2/5)x^(5/2)-(2/7)x^(7/2)
    from mpmath import mp
    with mp.workdps(90):
        xx=mp.mpf(x.numerator)/mp.mpf(x.denominator)
        exact=mp.mpf(2)/5*xx**(mp.mpf(5)/2)-mp.mpf(2)/7*xx**(mp.mpf(7)/2)
        to_mp=lambda q:mp.mpf(q.numerator)/mp.mpf(q.denominator)
        assert to_mp(l)-mp.mpf("1e-80") <= exact <= to_mp(h)+mp.mpf("1e-80")

@pytest.mark.parametrize('scale',[10,10**8,10**25])
def test_outward_endpoints(scale):
    a=F(31,37);b=F(29,31)
    lo,hi=outward_decimal(a,b,scale)
    assert lo<=a<b<=hi
    assert (a-lo)<=F(1,scale) and hi-b<=F(1,scale)

def test_refuse_bad_domain():
    with pytest.raises(Refusal):beta_cdf_bounds_rational(F(1),F(3),F(1,2))
    with pytest.raises(Refusal):beta_cdf_bounds_rational(F(3),F(3),F(0))
    with pytest.raises(Refusal):beta_cdf_bounds_rational(F(3),F(3),F(1))
    with pytest.raises(Refusal):_power_bounds(F(-1,3),F(4,3))
    with pytest.raises(Refusal):_power_bounds(F(1,3),F(25))

def test_frozen_refuses_changed_byte_source(tmp_path):
    p=tmp_path/'altered.json'
    p.write_bytes(PROTO.read_bytes()+b'\n')
    with pytest.raises(Refusal):certify_survivors(p,'C06_B1_unavailable_unscheduled')

def test_invented_case_is_not_admitted():
    with pytest.raises(Refusal):certify_survivors(PROTO,'C05_B1_scheduled_missing')

def test_parent_product_exhaustive_and_positive_weight():
    o=certify_survivors(PROTO,'C08_B1_shift_minus025')
    assert {(r['parent_index'],r['axis'],r['child_node']) for r in o['survivor_node_certificates']} == {
        (p,a,c) for p in range(4) for a in range(2) for c in range(2)}
    for r in o['survivor_node_certificates']:
        assert F(r['CDF_at_lower_upper_outward']) < F(r['uniform_node_lower'])
        assert F(r['uniform_node_upper']) < F(r['CDF_at_upper_lower_outward'])
        assert F(r['minimum_strict_rational_margin'])>0
