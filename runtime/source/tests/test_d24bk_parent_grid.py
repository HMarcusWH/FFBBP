"""D24BK source-locked finite parent-grid evidence/refusal tests."""
from fractions import Fraction as Q
from pathlib import Path
from itertools import product
from hashlib import sha256
import json,math,copy
import pytest
from ffbbp import d24bk_parent_grid as p
from tools.verify_d24bk_independent import verify,Reject,cell as ref_cell,beta_half_anchor
from ffbbp.d24au_survivor_beta_cells import survivor_beta_half_cdf

ROOT=Path(__file__).resolve().parents[1]
DIR=ROOT/'evidence/d24bk_grid'

@pytest.mark.parametrize('case',p.CASES)
def test_frozen_source_admission(case):
    assert p.validate_source(ROOT,case)

@pytest.mark.parametrize('axis', [0,1])
@pytest.mark.parametrize('n', [4,8,16])
@pytest.mark.parametrize('child', [0,1])
def test_axis_integral_is_normalized_enclosure(axis,n,child):
    mass=sum((Q(p.axis_cell(axis,n,i,child)['integrated_joint'][0]) for i in range(n)),Q(0))
    upper=sum((Q(p.axis_cell(axis,n,i,child)['integrated_joint'][1]) for i in range(n)),Q(0))
    assert 0<mass<=upper<1

@pytest.mark.parametrize('axis', [0,1])
@pytest.mark.parametrize('n', [4,8,16])
def test_axis_parent_cdf_monotonic(axis,n):
    bounds=[p.child_cdf_bracket(axis,Q(i,n)) for i in range(n+1)]
    for lo,hi in bounds:assert 0<lo<=hi<1
    assert all(bounds[i][1]>=bounds[i+1][0] for i in range(n))
    for i in range(n):
        mass=[p.axis_cell(axis,n,i,ch) for ch in (0,1)]
        assert mass[0]['parent']==mass[1]['parent']
        assert Q(mass[0]['conditional'][0])+Q(mass[1]['conditional'][1])==1
        assert Q(mass[0]['conditional'][1])+Q(mass[1]['conditional'][0])==1

@pytest.mark.parametrize('axis,parent',list(product((0,1),(Q(0),Q(1,2),Q(1)))))
def test_exact_half_anchor_compatible_with_older_source(axis,parent):
    a,b=p.anchor_cdf(axis,parent)
    c,d=survivor_beta_half_cdf(axis,parent)
    assert a<=d and c<=b

@pytest.mark.parametrize('axis', [0,1])
@pytest.mark.parametrize('n', [4,8,16])
def test_birth_cell_mass_conserves_probability(axis,n):
    rows=[p.axis_cell(axis,n,i,c) for i in range(n) for c in (0,1)]
    lower=sum((Q(r['integrated_joint'][0]) for r in rows),Q(0))
    upper=sum((Q(r['integrated_joint'][1]) for r in rows),Q(0))
    assert 0<lower<=1<=upper
    assert upper-lower<Q(1) # Bounded, if not tight

@pytest.mark.parametrize('case',p.CASES)
def test_independent_complete_grid_review(case):
    out=verify(ROOT,DIR/(case+'.D24BK_CERT.json'),case)
    assert out['single_axis_intervals_checked']==112
    assert out['joint_two_axis_events_checked']==1344
    assert out['normalized_Beta_kernel_proved_under_original_source_law'] is True
    assert out['full_observed_history_mass_certified'] is False

@pytest.mark.parametrize('case',p.CASES)
def test_cold_witness_regeneration(case):
    original=json.loads((DIR/(case+'.D24BK_CERT.json')).read_text())
    assert p.produce(ROOT,case)==original
    review=json.loads((DIR/(case+'.INDEPENDENT_REVIEW.json')).read_text())
    assert verify(ROOT,DIR/(case+'.D24BK_CERT.json'),case)==review

@pytest.mark.parametrize('axis', [0,1])
@pytest.mark.parametrize('n', [4,8,16])
def test_whole_parent_grid_independent_aggregate(axis,n):
    for i in range(n):
        for child in (0,1):
            c=p.axis_cell(axis,n,i,child)
            _,cond,interval=ref_cell(axis,n,i,child)
            a,b=map(Q,c['integrated_joint'])
            assert a<=interval[0]<=interval[1]<=b
            assert Q(c['conditional'][0])<=cond[0]<=cond[1]<=Q(c['conditional'][1])

@pytest.mark.parametrize('case',p.CASES)
@pytest.mark.parametrize('key,val',[
 ('integrated_complete_original_history_with_Janossy',True),
 ('count_TV_bound_improved',True),
 ('one_percent_accuracy_proved',True),
 ('inherited_source_exact_real_float_instruction_DAG_proved',True),
 ('real_external_source_rights_or_actor_authority',True),
 ('original_B001_B068_new_full_acceptances',1),
 ('C08_Wfree_count_TV_upper','0.01'),
 ('source_protocol_case_sha256','0'*64),
])
def test_forbid_claim_promotion(tmp_path,case,key,val):
    original=json.loads((DIR/(case+'.D24BK_CERT.json')).read_text())
    original[key]=val
    f=tmp_path/'forge.json';f.write_text(json.dumps(original))
    with pytest.raises(Reject):verify(ROOT,f,case)

@pytest.mark.parametrize('case',p.CASES)
def test_reject_tampered_interval(tmp_path,case):
    data=json.loads((DIR/(case+'.D24BK_CERT.json')).read_text())
    data['integrated_Beta_axis_tables']['axis1_parent_16'][3]['integrated_joint'][1]='0'
    target=tmp_path/'forged.json';target.write_text(json.dumps(data))
    with pytest.raises(Reject):verify(ROOT,target,case)

@pytest.mark.parametrize('axis,grid,index,child',[(0,3,0,0),(2,16,0,0),(0,4,5,0),(0,4,0,2)])
def test_refuse_out_of_scope_grid(axis,grid,index,child):
    with pytest.raises(p.Refusal):p.axis_cell(axis,grid,index,child)

@pytest.mark.parametrize('case',p.CASES)
def test_reject_modified_source_digest(monkeypatch,case):
    from ffbbp import d24bj_survivor_origin_audit as ancestor
    with monkeypatch.context() as m:
        m.setitem(ancestor.SOURCE_HASHES,'ffbbp/continuous_influence.py','f'*64)
        with pytest.raises(p.Refusal):p.validate_source(ROOT,case)

def test_inherited_history_bound_must_not_change():
    for case in p.CASES:
        o=p.produce(ROOT,case)
        assert o['count_TV_bound_improved'] is False
        assert o['C06_Wfree_count_TV_upper']=='0.1502614491538477'
        assert o['C08_Wfree_count_TV_upper']=='0.3297337790271541'
        assert not o['integrated_complete_original_history_with_Janossy']
