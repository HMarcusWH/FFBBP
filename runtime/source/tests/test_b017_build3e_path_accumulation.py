"""Scoped Build3E arithmetic, provenance and nonpromotion tests."""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
import json
import math
import pytest

from ffbbp.b017_build3e_path_accumulation import (
    CASES, BITS, strict_factor, exact_product_integer, exact_float_integer,
    rounded_up_decimal, SCHEMA, PARENTS, ARCS)
from ffbbp.b017_build3_source_bounds import admitted_case
from ffbbp.common import Refusal
from review_build3e_full import integer_binary64, dyadic_int, verify_structural, verify

ROOT=Path(__file__).resolve().parents[1]
PROTOCOL=ROOT/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
EVIDENCE=ROOT/'evidence/b017_build3e_stage/BUILD3E_ALL_ARCS_DYADIC_PATH.json'
INDEX=ROOT/'evidence/b017_build3e_stage/BUILD3E_EVIDENCE_INDEX.json'


def read():return json.loads(EVIDENCE.read_bytes()),json.loads(INDEX.read_bytes())

@pytest.mark.parametrize('values',[(0.1,0.2,0.3,0.4),(0.5,0.25,0.125,0.5),(1.0,1.0,1.0,1.0),
                                   (0.001,0.003,0.07,0.12),(1.2,0.4,0.3,0.025)])
def test_exact_scaled_inputs_independent_binary_decode(values):
    exact=math.prod(Fraction.from_float(x) for x in values)
    obtained=exact_product_integer(values)
    assert exact==Fraction(obtained,1<<BITS)
    assert dyadic_int(values)==obtained
    float_obs=values[0]*values[1]*values[2]*values[3]
    assert Fraction.from_float(float_obs)==Fraction(exact_float_integer(float_obs),1<<BITS)
    assert dyadic_int((float_obs,))==exact_float_integer(float_obs)

@pytest.mark.parametrize('bad',[0.0,-0.5,math.nan,math.inf,-math.inf,1,True,'0.1'])
def test_forbidden_factors(bad):
    with pytest.raises(Refusal): strict_factor(bad)

@pytest.mark.parametrize('case',CASES)
def test_frozen_case_identity(case):
    _,m,p,e=admitted_case(PROTOCOL,case)
    assert m.model_digest=='cdc86bdf9b1bf449050088790c6f054f8a7be5d5113a3a8049f6eaf3952bddb6'
    assert len(e)==2 and e[0].status('A')=='SCHEDULED_MISSING'
    if case.startswith('C06'):assert e[1].status('B')=='UNAVAILABLE' and not e[1].epoch.opportunities[1].marks
    else:assert e[1].status('B')=='ACTIVE' and e[1].epoch.opportunities[1].marks==((-0.25,),)


def test_evidence_index_and_source_bindings():
    data,ix=read()
    verify_structural(data,ix)
    assert verify(PROTOCOL,EVIDENCE,INDEX,replay_all=False)['status']=='PASS_STRUCTURE_ONLY'
    assert data['schema']==SCHEMA and data['path_count']==ARCS
    for c in data['cases']:
        assert c['initial_worlds']==PARENTS and c['indexed_path_arcs']==ARCS
        assert c['dyadic_integer_scale_bits']==BITS
        assert c['unique_emission_signatures_epoch0']==546
        assert c['unique_emission_signatures_epoch1']==10914
        assert Fraction(c['all_indexed_paths_TV_upper_exact'])<Fraction(1,10**14)
        assert c['floating_source_factor_generation_error_certified'] is False
        assert c['continuous_beta_quadrature_error_certified'] is False
        assert sum((Fraction(t['reference_exact_dyadic_factor_posterior']) for t in c['terminal_count']),Fraction(0))==1
        assert sum((Fraction(t['renormalized_source_category_probability_exact']) for t in c['terminal_count']),Fraction(0))==1


def test_numerical_upper_outward():
    assert rounded_up_decimal(1,10**19)=='0.000000000000000001'
    assert rounded_up_decimal(2,10**18)=='0.000000000000000002'
    assert rounded_up_decimal(12,10)=='1.200000000000000000'
    with pytest.raises(Refusal):rounded_up_decimal(-1,10)
    with pytest.raises(Refusal):rounded_up_decimal(1,0)


@pytest.mark.parametrize('field',[
    'continuous_beta_accuracy_established',
    'uniform_libm_error_established',
    'complete_source_binary64_accuracy_established',
    'general_joint_accuracy_established',
    'github_or_lean_used'])
def test_rehashed_global_science_promotion_refused(field):
    data,ix=read(); data[field]=True
    ix['sha256']=sha256((json.dumps(data,sort_keys=True,separators=(',',':'),ensure_ascii=False)+'\n').encode()).hexdigest()
    with pytest.raises(Refusal):verify_structural(data,ix)


@pytest.mark.parametrize('field',[
    'floating_source_factor_generation_error_certified',
    'original_source_libm_primitive_error_globally_certified',
    'continuous_beta_quadrature_error_certified',
    'complete_source_binary64_posterior_error_certified',
    'operational_claim_authorized'])
def test_rehashed_case_science_promotion_refused(field):
    data,ix=read();data['cases'][0][field]=True
    ix['sha256']=sha256((json.dumps(data,sort_keys=True,separators=(',',':'),ensure_ascii=False)+'\n').encode()).hexdigest()
    with pytest.raises(Refusal):verify_structural(data,ix)


def test_rehashed_path_count_refused():
    data,ix=read();data['path_count']-=1
    ix['sha256']=sha256((json.dumps(data,sort_keys=True,separators=(',',':'),ensure_ascii=False)+'\n').encode()).hexdigest()
    with pytest.raises(Refusal):verify_structural(data,ix)


def test_tampered_protocol_refused(tmp_path):
    r=PROTOCOL.read_bytes().replace(b'"C06_B1_unavailable_unscheduled"',b'"C06_B1_unavailable_unscheduled_"')
    path=tmp_path/'tampered.json';path.write_bytes(r)
    with pytest.raises(Refusal):admitted_case(path,CASES[0])
