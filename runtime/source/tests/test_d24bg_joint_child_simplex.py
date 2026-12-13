"""D24BG normalized child-coordinate interval properties (no scientific promotion)."""
from __future__ import annotations
from itertools import product
from fractions import Fraction as Q
import json,hashlib
from pathlib import Path
import pytest
from ffbbp.d24bg_joint_child_simplex import (
    I,SC,Refusal,p0_ranges,bellman_extrema,HISTORY,PARENT_CERTS,
)
from ffbbp.d24av_survivor_parent_quarter import quarter_parent_cells

ROOT=Path(__file__).resolve().parents[1]

@pytest.mark.parametrize('value', [Q(0),Q(1),Q(1,3),Q(3,7),Q(999999,1000000),Q(17,4)])
def test_dyadic_source_floor_ceil_encloses(value):
    e=I.enc(value)
    assert Q(e.l,SC)<=value<=Q(e.h,SC)

@pytest.mark.parametrize('a,b', [(Q(1,3),Q(3,7)),(Q(0),Q(1,11)),(Q(5,2),Q(2,7)),(Q(2,3),Q(7,3))])
def test_dyadic_positive_multiplication_encloses_true(a,b):
    c=I.enc(a)*I.enc(b)
    assert Q(c.l,SC)<=a*b<=Q(c.h,SC)

@pytest.mark.parametrize('bad',[-1,Q(-1,100),Q(2),None])
def test_refuses_invalid_negative_or_wrong_interval(bad):
    if bad is None:
        with pytest.raises(Exception):I.enc(bad)
    elif bad==2:
        with pytest.raises(Refusal):I.enc(Q(3),Q(2))
    else:
        with pytest.raises(Refusal):I.enc(bad)

def test_zero_and_exact_one_weights():
    assert I.enc(0)==I(0,0)
    assert I.enc(1)==I(SC,SC)
    assert I.enc(1)*I.enc(1)==I(SC,SC)


def test_all_64_parent_codes_have_legal_four_normalized_child_axes():
    old=tuple(quarter_parent_cells(2))
    assert len(old)==64
    for codes in old:
        p=p0_ranges(codes)
        assert len(p)==4
        assert all(0<=lo<=hi<=SC for lo,hi in p)
        for lo,hi in p:
            assert SC-hi<=SC-lo

@pytest.mark.parametrize('n',range(16))
def test_bellman_contains_exhaustive_shared_corner_product_extrema(n):
    # Deliberately nonmonotone child values reveal mistakes in conditional normalization.
    leaves=tuple(I.enc(Q((i*13+n*7)%41+1,71),Q((i*13+n*7)%41+5,71)) for i in range(16))
    intervals=tuple(((n+j)%5*SC//19, ((n+j)%5+8)*SC//19) for j in range(4))
    # Upper is <SC for these bounded examples, otherwise reject invalid fixtures.
    intervals=tuple((lo,min(hi,SC)) for lo,hi in intervals)
    lower,upper=bellman_extrema(leaves,intervals).rational()
    scores_low=[];scores_high=[]
    for verts in product((0,1),repeat=4):
        probs=[Q(intervals[j][verts[j]],SC) for j in range(4)]
        low=high=Q(0)
        for bits,v in zip(product((0,1),repeat=4),leaves):
            prob=Q(1)
            for j,bit in enumerate(bits):prob*=probs[j] if bit==0 else (1-probs[j])
            low+=prob*Q(v.l,SC);high+=prob*Q(v.h,SC)
        scores_low.append(low);scores_high.append(high)
    assert lower<=min(scores_low)<=max(scores_high)<=upper

@pytest.mark.parametrize('case',tuple(PARENT_CERTS))
def test_frozen_source_parent_and_certificate_scope(case):
    p=ROOT/'evidence/d24bf_count2_sixteenth'/(case+'.D24BF_CERT.json')
    assert hashlib.sha256(p.read_bytes()).hexdigest()==PARENT_CERTS[case]
    result=json.loads((ROOT/'evidence/d24bg_joint_child_simplex'/(case+'.D24BG_CERT.json')).read_text())
    assert (result['claim'],result['classification'])==('SOFT_ONLY','PRIVATE')
    assert result['parent_D24BF_cert_sha256']==PARENT_CERTS[case]
    assert result['new_source_history']['source_second_contexts']==64
    assert result['new_source_history']['parent_cells']==64
    assert result['new_source_history']['normalized_conditional_child_axes']==4
    assert result['count_TV_strictly_improved'] is True
    for tag in ('full_source_exact_real_instruction_DAG_proved',
                'independently_qualified_continuous_Beta_accuracy',
                'one_percent_or_high_fidelity_accuracy_proved',
                'real_world_identity_causality_or_operational_actions_allowed'):
        assert result[tag] is False
    original=json.loads(p.read_bytes())
    assert result['finite_q2_count_posterior_exact']==original['finite_q2_count_posterior_exact']
    changed=[r for r in result['history_intervals'] if r['history']==HISTORY]
    assert len(changed)==1 and changed[0]['terminal_count']==2
    assert sum(r['history']==HISTORY for r in original['history_intervals'])==1
    assert all(a['lower_exact']==b['lower_exact'] and a['upper_exact']==b['upper_exact']
        for a,b in zip(result['history_intervals'],original['history_intervals']) if a['history']!=HISTORY)

@pytest.mark.parametrize('case',tuple(PARENT_CERTS))
def test_independent_review_contains_producer_and_1024_vertices(case):
    path=ROOT/'evidence/d24bg_joint_child_simplex'/(case+'.INDEPENDENT_REVIEW.json')
    review=json.loads(path.read_bytes())
    cert=json.loads((ROOT/'evidence/d24bg_joint_child_simplex'/(case+'.D24BG_CERT.json')).read_bytes())
    assert review['producer_encloses_direct_vertex_review'] is True
    assert review['exact_count_box_review']['vertices']==1024
    assert review['exact_count_box_review']['TV_upper_exact']==cert['count_TV_new_upper_exact']
    assert review['external_source_factor_instruction_DAG_audit_passed'] is False

@pytest.mark.parametrize('bad',[((),()),((0,1),),((0,1),(0,1),(0,1))])
def test_bad_child_code_arity_refused(bad):
    with pytest.raises(Refusal):p0_ranges(bad)


def test_bad_child_tensor_arity_refused():
    with pytest.raises(Refusal):bellman_extrema((I.enc(1),)*15,((0,SC),)*4)


def test_bad_child_probability_domain_refused():
    with pytest.raises(Refusal):bellman_extrema((I.enc(1),)*16,((SC+1,SC+2),)*4)
