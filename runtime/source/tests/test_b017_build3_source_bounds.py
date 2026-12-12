"""Source-pinned exact-rational Build3 certificate tests and hostile admissions."""
from pathlib import Path
from fractions import Fraction as Q
import hashlib
import json
import pytest
from ffbbp.common import Refusal
from ffbbp.b017_build3_source_bounds import (
    PROTOCOL_SHA,CASE_SHAS,certificate,admitted_case,initial_quantile_certificates,
    sqrt_interval,exact_uniform_u_bounds,beta_cdf_interval,NODE_RADIUS,
    no_birth_evidence_floor)

ROOT=Path(__file__).resolve().parents[1]
PROTO=ROOT/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
SOURCE=ROOT/'evidence/b017_build_stage'

@pytest.mark.parametrize('cid',tuple(CASE_SHAS))
def test_scope_and_floor(cid):
    saved=json.loads((SOURCE/(cid+'_independent_full_q2.json')).read_text())
    out=certificate(PROTO,cid,saved['source_model_evidence'])
    assert out['observation_sha256']==CASE_SHAS[cid]
    assert out['joint_continuous_to_q2_error_certified'] is False
    assert Q(out['no_birth_evidence_submeasure']['positive_evidence_lower_exact'])>0
    assert saved['source_model_evidence']>out['no_birth_evidence_submeasure']['positive_evidence_lower_decimal']
    assert len(out['initial_beta_quantile_nodes'])==4
    assert all(Q(x['proved_abs_error_upper'])==NODE_RADIUS for x in out['initial_beta_quantile_nodes'])

@pytest.mark.parametrize('cid',tuple(CASE_SHAS))
def test_no_birth_source_law_parent_consistency(cid):
    from ffbbp.b017_independent_conditional_reference import reconstructed_row, independent_epoch_likelihood
    c,m,p,epochs=admitted_case(PROTO,cid)
    first=reconstructed_row(m)
    n0=sum(prob for world,prob in first.items() if not world[0][2])
    bound=Q(no_birth_evidence_floor(cid,c,m,p)['population_no_birth_one_epoch_lower_exact'])
    assert n0>float(bound)
    assert abs(sum(first.values())-1)<1e-10
    # The witness has a legal empty world, and its observed emissions are positive.
    empty=next(world for world in first if not world[0][2])
    assert independent_epoch_likelihood(m,p,epochs[0],empty)>0
    assert independent_epoch_likelihood(m,p,epochs[1],empty)>0

@pytest.mark.parametrize('shape',[(Q(2),Q(2)),(Q(5,2),Q(2))])
@pytest.mark.parametrize('x',[Q(1,100),Q(1,4),Q(1,2),Q(7,8)])
def test_cdf_contains_numeric_reference(shape,x):
    from scipy.special import betainc
    lo,hi=beta_cdf_interval(shape,x)
    target=Q.from_float(float(betainc(float(shape[0]),float(shape[1]),float(x))))
    assert float(lo)-1e-14<=float(target)<=float(hi)+1e-14
    assert lo<=hi

def test_sqrt_exact_brackets():
    for z in [Q(0),Q(1,100),Q(3),Q(7,13),Q(999,1000)]:
        lo,hi=sqrt_interval(z)
        assert lo*lo<=z<hi*hi

def test_analytic_root_brackets():
    a,b=exact_uniform_u_bounds()
    assert 0<a[0]<a[1]<Q(1,2)<b[0]<b[1]<1

def test_refuse_changed_protocol_bytes(tmp_path):
    x=PROTO.read_bytes().replace(b'C06_B1_unavailable_unscheduled',b'C06_B1_unavailable_unschedulED')
    assert hashlib.sha256(x).hexdigest()!=PROTOCOL_SHA
    q=tmp_path/'fake.json';q.write_bytes(x)
    with pytest.raises(Refusal):certificate(q,'C06_B1_unavailable_unscheduled')

def test_refuse_invented_case():
    with pytest.raises(Refusal):certificate(PROTO,'C05_B1_scheduled_missing')

def test_refuse_spurious_evidence_promotion():
    with pytest.raises(Refusal):certificate(PROTO,'C08_B1_shift_minus025',1e-12)

def test_refuse_beta_shape_promotion():
    with pytest.raises(Refusal):beta_cdf_interval((Q(3),Q(7)),Q(1,3))

@pytest.mark.parametrize('cid',tuple(CASE_SHAS))
def test_all_exact_bounded_nodes(cid):
    _,model,_,_=admitted_case(PROTO,cid)
    rows=initial_quantile_certificates(model)
    assert {(x['coordinate'],x['node_index']) for x in rows}=={(0,0),(0,1),(1,0),(1,1)}


def test_common_measure_transport_not_inferred_from_source_only():
    from ffbbp.b017_build3_source_bounds import conditional_common_measure_tv_upper as tv
    assert tv(Q(1,1000),Q(1,10))==Q(1,100)
    assert tv(Q(1,2),Q(1,10))==1
    with pytest.raises(Refusal): tv(Q(-1),Q(1,2))
    with pytest.raises(Refusal): tv(Q(1,10),Q(0))
    with pytest.raises(Refusal): tv(0.1,Q(1,2))

def test_common_measure_transport_exact_small_laws():
    from ffbbp.b017_build3_source_bounds import conditional_common_measure_tv_upper as tv
    for a in [(Q(3,4),Q(1,4)),(Q(2,5),Q(1,5))]:
        for b in [(Q(1,2),Q(1,2)),(Q(1,3),Q(1,6)),(Q(4,5),Q(1,5))]:
            za=sum(a);zb=sum(b)
            raw=sum(abs(x-y) for x,y in zip(a,b))
            actual=sum(abs(x/za-y/zb) for x,y in zip(a,b))/2
            assert actual<=tv(raw,za)
