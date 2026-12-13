"""PRIVATE SOFT_ONLY Build3G-2 tests; source observations are frozen synthetic."""
from pathlib import Path
from fractions import Fraction as Q
from hashlib import sha256
import copy, json, subprocess, sys
import pytest

from ffbbp.b017_build3g2_spatial_emission import (
    run,generate,exp,iv,expe,sqrt,pi,reference_emission,reference_spatial,
    outward_error,SCHEMA,CASES,PARENT_DEV47_SHA,S,
)
from ffbbp.b017_build3d_binary64_witness import exp_interval as old_exp,pi_interval as old_pi,source_real_emission,spatial_real_row
from ffbbp.b017_build3_source_bounds import admitted_case
from ffbbp.e7_e3g_d11_mark_catalog import recursive_tuple
from ffbbp.e7_e3g_selected_gaussian import selected_epoch_likelihood
from ffbbp.e7_e3g_population_quadrature import transition_row
from ffbbp.common import Refusal

ROOT=Path(__file__).resolve().parents[1]
EV=ROOT/'evidence/b017_build3g2_stage'
DATA=json.loads((EV/'BUILD3G2_SOURCE_SIGNATURE_BOUNDS.json').read_bytes())
PROTOCOL=ROOT/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
REVIEW=ROOT/'scripts/review_b017_build3g2_spatial_emission.py'

@pytest.mark.parametrize('x',[Q(0),Q(1,20),Q(-1,3),Q(1,2),Q(-3),Q(13,4),Q(-11,2),Q(24)])
def test_fast_certified_exponential_overlaps_independent_rational_exp(x):
    lo,hi=exp(x);o0,o1=old_exp(x)
    assert lo>0 and lo<=hi
    assert Q(lo,S)<=o1 and Q(hi,S)>=o0


def test_fast_certified_pi_and_integer_sqrt_bounds():
    lo,hi=pi();oldlo,oldhi=old_pi()
    assert Q(lo,S)<=oldhi and Q(hi,S)>=oldlo
    for x in (Q(0),Q(2),Q(7,9),Q(19,8)):
        a,b=sqrt(iv(x))
        assert Q(a,S)**2<=x<=Q(b,S)**2


def test_frozen_source_lineage_and_no_science_promotion():
    assert DATA['schema']==SCHEMA
    assert DATA['parent_dev47_archive_sha256']==PARENT_DEV47_SHA
    assert DATA['complete_emission_signature_support_checked'] is True
    assert DATA['all_spatial_source_rows_certified_by_this_build'] is False
    assert DATA['source_transition_assembly_completely_certified'] is False
    assert DATA['complete_global_posterior_accuracy_established'] is False
    assert DATA['continuous_beta_quadrature_accuracy_established'] is False
    assert DATA['github_or_lean_used'] is False
    assert [(x['case_id'],x['epoch'],x['issued_source_signatures']) for x in DATA['emission_rows']]==[
        (CASES[0],0,546),(CASES[0],1,10914),(CASES[1],1,10914)]
    assert DATA['spatial_probe']['spatial_source_components_checked']==26

@pytest.mark.parametrize('ci,ep,ri',[
    (0,0,0),(0,0,100),(0,1,0),(0,1,4000),(1,1,1),(1,1,3300),(1,1,6600)
])
def test_independent_old_source_interval_on_frozen_signatures(ci,ep,ri):
    case=CASES[ci];_,m,p,epochs=admitted_case(PROTOCOL,case)
    idx=json.loads((ROOT/'evidence/e7_e3g_d11_research/D11_ALL_EMISSIONS_INDEX.json').read_bytes())
    w=recursive_tuple(idx['entries'][ep][ri]['source_order_representative_worlds'][0])
    actual=selected_epoch_likelihood(m,w,epochs[ep],p)
    v=reference_emission(m,p,epochs[ep],w)
    older=source_real_emission(m,p,epochs[ep],w)
    # Two very different directed interval constructions must enclose a common value.
    assert Q(v[0],S)<=older[1] and Q(v[1],S)>=older[0]
    claim=next(x for x in DATA['emission_rows'] if x['case_id']==case and x['epoch']==ep)
    assert outward_error(actual,v)<=Q(claim['max_issued_vs_ideal_real_abs_error_exact'])


def test_full_source_emission_error_transport_is_positive_and_case_distinct():
    a,b=DATA['emission_only_indexed_posterior_transport']
    assert [x['case_id'] for x in (a,b)]==list(CASES)
    assert 0<Q(a['path_unnormalized_L1_emission_error_exact'])<Q(a['source_issued_factor_evidence_exact'])
    assert 0<Q(b['path_unnormalized_L1_emission_error_exact'])<Q(b['source_issued_factor_evidence_exact'])
    assert '0.000000000000001044492250'==a['emission_only_indexed_source_vs_exact_real_posterior_TV_upper_24dp']
    assert '0.000000000000002531478327'==b['emission_only_indexed_source_vs_exact_real_posterior_TV_upper_24dp']


def test_independent_review_of_every_source_float_signature():
    r=subprocess.run([sys.executable,str(REVIEW),str(ROOT)],capture_output=True,text=True,timeout=120)
    assert r.returncode==0,r.stderr
    data=json.loads(r.stdout)
    assert data['result']=='PASS'
    assert data['source_order_emissions_replayed']==22374
    assert data['independent_exact_real_emission_witnesses']>=30
    assert data['independent_spatial_witnesses']==26
    assert data['full_independent_exact_real_emission_replay'] is False


def test_truncated_audit_is_not_promoted_to_global_case():
    sampled=run(ROOT,limit_per_epoch=7)
    assert sampled['complete_emission_signature_support_checked'] is False
    assert sampled['emission_only_indexed_posterior_transport']==[]
    assert [x['issued_source_signatures'] for x in sampled['emission_rows']]==[7,7,7]


def test_manifest_bytes_match_contents_and_no_relabel(tmp_path):
    index=json.loads((EV/'BUILD3G2_EVIDENCE_INDEX.json').read_bytes())
    payload=(EV/'BUILD3G2_SOURCE_SIGNATURE_BOUNDS.json').read_bytes()
    assert sha256(payload).hexdigest()==index['source_cert_sha256']
    assert index['continuous_beta_quadrature_accuracy_established'] is False
    assert index['complete_global_posterior_accuracy_established'] is False

@pytest.mark.parametrize('mutation',[ 'claimed_continuous','forged_case_digest','forged_global','wrong_spatial','wrong_counts','zero_error','forged_transport','duplicate_key'])
def test_rehashed_evidence_forgery_refused(tmp_path,mutation):
    original=(EV/'BUILD3G2_SOURCE_SIGNATURE_BOUNDS.json').read_bytes()
    d=copy.deepcopy(DATA)
    if mutation=='claimed_continuous':d['continuous_beta_quadrature_accuracy_established']=True
    elif mutation=='forged_case_digest':d['case_observations_sha256'][CASES[0]]='0'*64
    elif mutation=='forged_global':d['complete_global_posterior_accuracy_established']=True
    elif mutation=='wrong_spatial':d['spatial_probe']['all_spatial_source_rows_covered']=True
    elif mutation=='wrong_counts':d['emission_rows'][1]['issued_source_signatures']=10913
    elif mutation=='zero_error':d['emission_rows'][0]['max_issued_vs_ideal_real_abs_error_exact']='0'
    elif mutation=='forged_transport':d['emission_only_indexed_posterior_transport'][0]['emission_only_indexed_source_vs_exact_real_posterior_TV_upper_24dp']='0.000000000000000000000001'
    if mutation=='duplicate_key':
        payload=original.rstrip().removesuffix(b'}')+b',"schema":"duplicate"}\n'
    else:
        payload=(json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=True)+'\n').encode()
    target=tmp_path/'rehashed_certificate.json';target.write_bytes(payload)
    p=subprocess.run([sys.executable,str(REVIEW),str(ROOT),str(target)],capture_output=True,text=True,timeout=120)
    assert p.returncode!=0 and 'BUILD3G2_INDEPENDENT_REFUSAL' in p.stderr,(mutation,p.stdout,p.stderr)


def test_exact_full_evidence_regeneration_byte_parity(tmp_path):
    generate(ROOT,tmp_path)
    for name in ('BUILD3G2_EVIDENCE_INDEX.json','BUILD3G2_SOURCE_SIGNATURE_BOUNDS.json'):
        assert (tmp_path/name).read_bytes()==(EV/name).read_bytes()
