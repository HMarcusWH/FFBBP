"""Phase14 source-conditional octant math and fail-closed tests."""
from pathlib import Path
from fractions import Fraction as Q
from itertools import product
import copy,json,hashlib,pytest
from ffbbp.d24bt_phase14_octant import (
    octant_codes,octant_box,octant_birth_mass,outer_quarter,
    frozen,PHASE13_CERT_SHA,PHASE1_CERT_SHA,Refusal,
)
from ffbbp.d24bt_shared_parameter_vertex import vertex_exact
from ffbbp.d24bg_joint_child_simplex import I,SC,p0_ranges
from ffbbp.d24av_survivor_parent_quarter import parent_joint_birth_mass

ROOT=Path(__file__).resolve().parents[1]
P14=ROOT/'evidence/d24bt_phase14'
CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')

def cpath(case):return P14/f'{case}.D24BT_PHASE14_CERT.json'

def test_octant_partition_is_exhaustive_and_unique():
    x=list(octant_codes())
    assert len(x)==len(set(x))==256
    assert len({outer_quarter(x) for x in x})==64
    assert all(len(octant_box(a))==2 for a in x)
    assert all(0 < octant_birth_mass(a)[0] <= octant_birth_mass(a)[1] for a in x)
    lo=sum((octant_birth_mass(x)[0] for x in x),Q())
    hi=sum((octant_birth_mass(x)[1] for x in x),Q())
    assert 0<lo<=1<=hi

def test_partition_new_rational_octants_nest_64_old_quarters():
    for quarter in product(product(range(4),range(2)),repeat=2):
        a=parent_joint_birth_mass(quarter)
        sub=[octant_birth_mass(((quarter[0][0]*2+i,quarter[0][1]),
                                (quarter[1][0]*2+j,quarter[1][1])))
             for i,j in product((0,1), repeat=2)]
        lo=sum((x[0] for x in sub),Q());hi=sum((x[1] for x in sub),Q())
        assert a[0]<=lo<=hi<=a[1]

def test_old_quarter_child_probability_boxes_shared_and_valid():
    for i,j in product(range(4),range(2)):
        v=p0_ranges(((i,j),(i,j)))
        assert len(v)==4 and all(0<=l<=u<=SC for l,u in v)
        # Same initial quarter must imply identical conditional child probability boxes.
        assert v[:2]==v[2:]

def test_synthetic_shared_axis_vertex_extrema_independent_exact():
    v=tuple(I.enc(Q(i+1,29)) for i in range(16))
    r=((SC//8,SC//2),(SC//3,2*SC//3),(0,SC//4),(SC//2,SC))
    ans=vertex_exact(v,r)
    lows=[]
    for ps in product(*[(a,b) for a,b in r]):
        acc=Q(0)
        for bits,t in zip(product((0,1),repeat=4),v):
            w=Q(1)
            for k,b in enumerate(bits):w*=Q(ps[k] if b==0 else SC-ps[k],SC)
            acc+=w*Q(t.l,SC)
        lows.append(acc)
    assert Q(ans.l,SC)<=min(lows)<=max(lows)<=Q(ans.h,SC)

def test_real_cases_source_identity_and_claim_ceiling():
    for case in CASES:
        _,_,_,_,prior,original=frozen(ROOT,case)
        assert prior['native_full_history_numeric_gate']=='NUMERIC_INCONCLUSIVE'
        assert original['exact_real_factor_envelopes_inherited_not_reproved'] is True
        assert all(len(row)==2 for row in prior['ten_history_mass_intervals_exact'])
        assert hashlib.sha256((ROOT/'evidence/d24bt_phase13'/f'{case}.D24BT_PHASE13_CERT.json').read_bytes()).hexdigest()==PHASE13_CERT_SHA[case]

def test_delivered_certificates_scoped_nested_and_improved():
    for case in CASES:
        cert=json.loads(cpath(case).read_text())
        old=tuple(map(Q,cert['old_history_interval_exact']))
        new=tuple(map(Q,cert['new_history_interval_exact']))
        assert 0<old[0]<new[0]<new[1]<old[1]
        assert cert['active_count']==2 and cert['active_endpoint']=='UPPER'
        assert Q(cert['new_count_TV_upper_exact'])<Q(cert['prior_count_TV_upper_exact'])
        assert cert['improved_count_TV_strict'] is True
        assert cert['native_numeric_status']=='NUMERIC_INCONCLUSIVE'
        assert cert['real_world_identification_causal_or_operational_status']=='NOT_QUALIFIED'
        assert cert['full_native_fsum_lgamma_exp_log1p_gaussian_betaincinv_certificate'] is False
        assert cert['original_physical_joint_correlation_of_box_extrema_proved'] is False

def test_independent_review_certificates_present_and_scoped():
    for case in CASES:
        p=P14/f'{case}.D24BT_PHASE14_INDEPENDENT_REVIEW.json'
        obj=json.loads(p.read_text())
        assert obj['status']=='PASS_SCOPED_ONLY'
        assert obj['exact_box_vertices_checked']==1024
        assert obj['analytic_count_ratio_six_endpoints_checked']==6
        assert obj['source_parent_history_integrand_256_cells_independently_recomputed'] is False
        assert obj['native_IEEE_libm_SciPy_certification'] is False

def test_frozen_original_protocol_mutation_is_refused(tmp_path):
    # Does not change the original source tree; the first identity guard must reject.
    bad=tmp_path/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    bad.parent.mkdir(parents=True)
    bad.write_bytes((ROOT/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json').read_bytes()+b' ')
    with pytest.raises(Refusal,match='protocol hash'):frozen(tmp_path,CASES[0])

def test_wrong_case_refused():
    with pytest.raises(Refusal):frozen(ROOT,'C05_B1_scheduled_missing')

def test_invalid_parent_octant_refused():
    from ffbbp.d24bt_phase14_octant import octant_box
    with pytest.raises(Refusal):octant_box(((8,0),(0,0)))
    with pytest.raises(Refusal):octant_box(((0,0),))
