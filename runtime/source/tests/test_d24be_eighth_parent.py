"""Scoped tests for D24BE conditional-Beta endpoint refinement."""
from pathlib import Path
from fractions import Fraction as Q
import copy, hashlib, json
import pytest
from ffbbp import d24be_eighth_parent as m
from tools.verify_d24be_independent import verify,nth_root_floor,beta_cdf_4096

ROOT=Path(__file__).resolve().parents[1]
C06='C06_B1_unavailable_unscheduled'
C08='C08_B1_shift_minus025'

@pytest.fixture(scope='module')
def certificates():
    return {name:m.new_certificate(ROOT,name) for name in (C06,C08)}

@pytest.mark.parametrize('denom',[1,2,4,8])
@pytest.mark.parametrize('number',[0,1,2,3,31,255,1025])
def test_exact_integer_root(number,denom):
    k=nth_root_floor(number,denom)
    assert k**denom<=number<(k+1)**denom

@pytest.mark.parametrize('i',[1,2,3,4,5,6,7])
def test_fixed_power_contains_independent_rational_interval(i):
    exponent=Q(i,8)
    x=Q(3,7)
    # Check correctness via rational exponent exact integer inequalities.
    lo,hi=m.power_fixed(x,exponent)
    a=exponent.numerator;b=exponent.denominator
    number=x.numerator**a*m.FIX_SCALE**b
    denominator=x.denominator**a
    assert lo**b*denominator<=number<=hi**b*denominator
    assert hi-lo<=1

@pytest.mark.parametrize('cell',[0,1,2,3,4,5,6,7])
def test_initial_beta2_2_eighth_cells(cell):
    a,b=m.birth_eighth_mass(cell)
    assert a==b>0
    x=Q(cell,8);y=Q(cell+1,8)
    assert a==3*(y*y-x*x)-2*(y*y*y-x*x*x)

@pytest.mark.parametrize('i',[0,1,2,3,4])
def test_eighth_birth_mass_adds_to_old_quarters(i):
    if i==4:
        assert sum(m.birth_eighth_mass(j)[0] for j in range(8))==1
    else:
        assert m.birth_eighth_mass(2*i)[0]+m.birth_eighth_mass(2*i+1)[0]==(
            3*Q(i+1,4)**2-2*Q(i+1,4)**3 - (3*Q(i,4)**2-2*Q(i,4)**3))

@pytest.mark.parametrize('i',[0,1,2,3,4,5,6,7,8])
def test_beta_cdf_parent_eighth_valid_and_independently_nested(i):
    a,b=m.child_cdf_eighth_endpoint(i)
    assert 0<a<=b<1
    if i in (0,4,8):
        assert (a,b)==m.survivor_axis0_half_cdf_at_parent_quarter(i//2)
    else:
        l,u=beta_cdf_4096(Q(i,8))
        assert a<=l<=u<=b

@pytest.mark.parametrize('cell',[0,1,2,3,4,5,6,7])
def test_survivor_child_half_mass_is_complete_bounded_partition(cell):
    l,u=m.conditional_axis0_eighth(cell,0)
    a,b=m.conditional_axis0_eighth(cell,1)
    assert 0<l<=u<1 and 0<a<=b<1
    assert l+a<=1<=u+b

@pytest.mark.parametrize('case',[C06,C08])
def test_original_source_certificate_immutability(case):
    p=ROOT/'evidence/d24ax_two_survivor_tensor'/f'{case}.D24AX_CERT.json'
    assert hashlib.sha256(p.read_bytes()).hexdigest()==m.PARENT_SHA[case]

@pytest.mark.parametrize('case',[C06,C08])
def test_independent_4096_reconstruction_and_full_vertices(certificates,case):
    r=verify(ROOT,certificates[case]);assert r['verified']
    assert r['all_1024_vertices_enumerated']
    assert r['field_pairs_independently_reassembled']==4

@pytest.mark.parametrize('case',[C06,C08])
def test_only_one_history_refined(certificates,case):
    now=certificates[case]['history_intervals']
    old=m.load_parent(ROOT,case)['history_intervals']
    assert len(now)==len(old)==10
    assert [h for h in now if h['history']!=m.TARGET]==[
        h for h in old if h['history']!=m.TARGET]

@pytest.mark.parametrize('case',[C06,C08])
def test_positive_evidence_floor(certificates,case):
    doc=certificates[case]
    assert 0<Q(doc['evidence_lower_exact'])<=Q(doc['evidence_upper_exact'])
    assert sum(Q(h['lower_exact']) for h in doc['history_intervals'])==Q(doc['evidence_lower_exact'])


def test_c08_strict_tightening_and_new_count_ceiling(certificates):
    c=certificates[C08]
    assert c['count_TV_improved'] and c['source_history_intersection']['lower_strictly_improved']
    assert c['source_history_intersection']['upper_strictly_improved']
    assert Q(c['new_TV_upper_exact'])<Q(c['parent_D24AX_TV_upper_exact'])
    assert abs(float(Q(c['new_TV_upper_exact']))-0.4521186181754708)<1e-15


def test_c06_nonimprovement_is_preserved(certificates):
    c=certificates[C06]
    assert not c['count_TV_improved']
    assert c['new_TV_upper_exact']==c['parent_D24AX_TV_upper_exact']
    assert not c['source_history_intersection']['lower_strictly_improved']
    assert not c['source_history_intersection']['upper_strictly_improved']

@pytest.mark.parametrize('key,forgery',[
    ('claim','COLLAPSE_ALLOWED'),
    ('source_instruction_DAG_fully_proved',True),
    ('continuous_vs_q2_count_TV_one_percent_certified',True),
    ('continuous_atomic_full_W_TV_small',True),
    ('full_B001_B068_new_acceptances',1),
    ('operational_actor_or_causal_claim_allowed',True),
    ('github_or_lean_used',True),
    ('beta_grid',16),
    ('root_precision_bits',53),
])
def test_claim_and_method_forgery_refused(certificates,key,forgery):
    altered=copy.deepcopy(certificates[C08]);altered[key]=forgery
    with pytest.raises(ValueError):verify(ROOT,altered)

@pytest.mark.parametrize('field,forgery',[
    ('new_TV_upper_exact','0'),
    ('evidence_lower_exact','0'),
    ('count_TV_improved',False),
])
def test_numerical_certificate_forgery_refused(certificates,field,forgery):
    altered=copy.deepcopy(certificates[C08]);altered[field]=forgery
    with pytest.raises(ValueError):verify(ROOT,altered)


def test_non_target_history_edit_refused(certificates):
    altered=copy.deepcopy(certificates[C08]);altered['history_intervals'][0]['lower_exact']='0'
    with pytest.raises(ValueError):verify(ROOT,altered)


def test_source_factor_lower_forgery_refused(certificates):
    altered=copy.deepcopy(certificates[C08]); altered['source_history_raw']['field_pair_terms']['0,0']['lower_exact']='1'
    with pytest.raises(ValueError):verify(ROOT,altered)


def test_q2_baseline_replacement_refused(certificates):
    altered=copy.deepcopy(certificates[C08]);altered['finite_q2_count_posterior_exact']=['0','0','1']
    with pytest.raises(ValueError):verify(ROOT,altered)


def test_unsupported_cases_refused():
    with pytest.raises(m.Refusal):m.new_certificate(ROOT,'C07_active_empty')


def test_protocol_content_change_refused(tmp_path):
    p=ROOT/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    fake=tmp_path/'protocol.json';fake.write_bytes(p.read_bytes()+b' ')
    with pytest.raises(m.Refusal):m.source_history_eighth(fake,C08)


def test_rigorous_beta_grid_guard():
    with pytest.raises(m.Refusal):m.cdf_half_rigorous(Q(17,4),Q(35,4),123)


def test_scope_flags_stay_private(certificates):
    for v in certificates.values():
        assert v['claim']=='SOFT_ONLY' and v['classification']=='PRIVATE'
        assert v['source_instruction_DAG_fully_proved'] is False
        assert v['no_genuine_source_or_clock_calibration'] is True
