"""Build 3F exact-dyadic source-row/mixture and hostile-claim checks."""
from __future__ import annotations
from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path
from copy import deepcopy
import json
import math
import pytest

from ffbbp.b017_build3_source_bounds import admitted_case
from ffbbp.b017_build3e_path_accumulation import strict_factor
from ffbbp.b017_build3f_row_mixture import (
    _row_sum, _source_sign_mixture, record_case, canonical,
    CASES, SCHEMA, PROTOCOL_SHA, DEV45_SHA, SOURCE3E_SHA,
)
from ffbbp.e7_e3g_population_quadrature import transition_row
from ffbbp.e7_e3g_selected_gaussian import selected_epoch_likelihood
from ffbbp.common import Refusal
from review_build3f_full import float_rational, row_mass, fresh_mixture, _enforce, verify, fail

ROOT=Path(__file__).resolve().parents[1]
PROTOCOL=ROOT/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
FOLDER=ROOT/'evidence/b017_build3f_stage'

def read():
    return (json.loads((FOLDER/'BUILD3F_ALL_ROWS_NUISANCE_MIXTURE.json').read_bytes()),
            json.loads((FOLDER/'BUILD3F_EVIDENCE_INDEX.json').read_bytes()))

def signed(data):
    ix=read()[1]
    ix['sha256']=sha256(canonical(data)).hexdigest()
    return ix


def test_parent_and_proof_scope():
    data,index=read()
    assert data['schema']==SCHEMA and data['immutable_parent_dev45_sha256']==DEV45_SHA
    assert data['source_dev45_full_path_certificate_sha256']==SOURCE3E_SHA
    assert data['protocol_sha256']==PROTOCOL_SHA and data['indexed_path_arcs']==1153156
    assert data['conditional_transition_rows']==1058
    assert _enforce(data,index)['status']=='PASS_STRUCTURE_ONLY'
    assert verify(PROTOCOL,FOLDER/'BUILD3F_ALL_ROWS_NUISANCE_MIXTURE.json',FOLDER/'BUILD3F_EVIDENCE_INDEX.json')['status']=='PASS_STRUCTURE_ONLY'
    assert all(x['distinct_epoch0_emission_signatures']==546 and x['distinct_epoch1_emission_signatures']==10914 for x in data['cases'])
    assert all(Q(x['composed_path_multiplication_and_row_mixture_TV_upper_exact']) < Q(1,10**12) for x in data['cases'])


@pytest.mark.parametrize('case',CASES)
def test_selected_source_emission_parity(case):
    _,model,prof,ep=admitted_case(PROTOCOL,case)
    assert (ep[1].status('B')=='UNAVAILABLE')==case.startswith('C06')
    worlds=transition_row(model,None,2)
    for world,_ in (worlds[0],worlds[13],worlds[343],worlds[999]):
        val,rational=_source_sign_mixture(model,prof,ep[0],world)
        from_reviewer=fresh_mixture(model,prof,ep[0],world)
        assert rational/Q.from_float(val)==from_reviewer
        assert selected_epoch_likelihood(model,world,ep[0],prof,'A')==val
    old=worlds[30][0]
    children=transition_row(model,old,2)
    for child,_ in (children[0],children[17],children[333],children[-1]):
        val,rat=_source_sign_mixture(model,prof,ep[1],child)
        assert rat/Q.from_float(val)==fresh_mixture(model,prof,ep[1],child)
        assert selected_epoch_likelihood(model,child,ep[1],prof,'A')==val


@pytest.mark.parametrize('x',[2**-1022,0.125,0.35,0.65,-0.25,-0.0,4.0,2**150])
def test_independent_ieee_dyadic_decoder(x):
    assert float_rational(float(x))==Q.from_float(float(x))


def test_source_row_sum_fraction_decoder():
    _,m,p,ep=admitted_case(PROTOCOL,CASES[0])
    row=transition_row(m,None,2)
    assert _row_sum(row)==row_mass(row)
    assert abs(_row_sum(row)-1)<Q(1,10**12)
    for world,w in row[:3]:
        t=transition_row(m,world,2)
        assert _row_sum(t)==row_mass(t)


@pytest.mark.parametrize('xs',[[(Q(3,5),Q(2,5)),(Q(1,10),Q(9,10))],[(Q(1,100),Q(99,100)),(Q(1,10000),Q(9999,10000))]])
def test_total_variation_reweighting_proof_finite(xs):
    # Exact finite measure check of the theorem TV(a/Z, ar/S) <= max|r-1|.
    from itertools import product
    for ratios in product(*xs):
        weights=(Q(1,4),Q(1,10))
        z=sum(weights);q=tuple(a*r for a,r in zip(weights,ratios));v=sum(q)
        tv=sum((abs(a/z-b/v) for a,b in zip(weights,q)),Q(0))/2
        d=max(abs(r-1) for r in ratios)
        assert tv<=d


@pytest.mark.parametrize('field',(
    'per_sensor_poisson_gaussian_and_target_rate_internal_arithmetic_certified',
    'population_group_spatial_internal_softmax_libm_error_certified',
    'quantile_error_combined_with_this_numeric_bound',
    'complete_source_binary64_error_certified',
    'continuous_beta_quadrature_error_certified',
    'operational_or_person_identification_authorized',
    'github_or_lean_used',
))
def test_rehashed_global_claim_promotion_refused(field):
    data,_=read();data[field]=True
    with pytest.raises(Refusal):_enforce(data,signed(data))


@pytest.mark.parametrize('field',(
    'upstream_internal_spatial_population_gaussian_poisson_libm_error_certified',
    'beta_inverse_and_continuous_quadrature_error_certified',
    'real_world_field_identification_authorized',
))
def test_rehashed_case_claim_promotion_refused(field):
    data,_=read();data['cases'][0][field]=True
    with pytest.raises(Refusal):_enforce(data,signed(data))


def test_rehashed_numeric_forgery_refused():
    data,_=read();data['cases'][0]['composed_path_multiplication_and_row_mixture_TV_upper_18dp']='0.000000000000000000'
    with pytest.raises(Refusal):_enforce(data,signed(data))


def test_rehashed_wrong_parent_refused():
    data,_=read();data['immutable_parent_dev45_sha256']='0'*64
    with pytest.raises(Refusal):_enforce(data,signed(data))


def test_rehashed_missing_case_refused():
    data,_=read();data['cases'].pop()
    with pytest.raises(Refusal):_enforce(data,signed(data))


def test_wrong_source_protocol_refused(tmp_path):
    mutated=PROTOCOL.read_bytes().replace(b'"C06_B1_unavailable_unscheduled"',b'"C06_B1_unavailable_unscheduled_"')
    tampered=tmp_path/'bad_protocol.json';tampered.write_bytes(mutated)
    with pytest.raises(Refusal):verify(tampered,FOLDER/'BUILD3F_ALL_ROWS_NUISANCE_MIXTURE.json',FOLDER/'BUILD3F_EVIDENCE_INDEX.json')


def test_duplicate_index_key_refused(tmp_path):
    data_path=FOLDER/'BUILD3F_ALL_ROWS_NUISANCE_MIXTURE.json'
    index=(FOLDER/'BUILD3F_EVIDENCE_INDEX.json').read_text()
    forged=tmp_path/'index.json'
    forged.write_text(index[:-2]+',"sha256":"fake"}\n')
    with pytest.raises(Refusal):verify(PROTOCOL,data_path,forged)


def test_invalid_rows_refused():
    with pytest.raises(Refusal):_row_sum([(None,0.0)])
    with pytest.raises(Refusal):row_mass([(None,0.0)])
    with pytest.raises(Refusal):_row_sum([])
    with pytest.raises(Refusal):record_case(CASES[0],Q(0),Q(1),Q(1),(1,Q(1),Q(1)),(1,Q(1),Q(1)),Q(1,10**16))


def test_absence_of_global_claim_in_json():
    data,index=read()
    assert all(data[k] is False for k in ('complete_source_binary64_error_certified','continuous_beta_quadrature_error_certified','quantile_error_combined_with_this_numeric_bound'))
    assert all(index[k] is False for k in ('complete_source_binary64_error_certified','continuous_beta_quadrature_error_certified','github_or_lean_used'))
