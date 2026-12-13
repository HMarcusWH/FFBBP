"""Build3C C06/C08 finite-q2 exact-real factor-stability tests (PRIVATE)."""
from __future__ import annotations

import hashlib,json,shutil,subprocess,sys
from fractions import Fraction as Q
from functools import lru_cache
from pathlib import Path

import pytest

from ffbbp.b017_build3c_factor_stability import (
    certified_factor_stability, SCHEMA, PARENT_CERT_SHAS)
from ffbbp.common import Refusal

ROOT=Path(__file__).resolve().parents[1]
PROTO=ROOT/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
EVIDENCE=ROOT/'evidence/b017_build3c_stage'
CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
REVIEW=ROOT/'scripts/review_b017_build3c_factor_stability.py'

@lru_cache(maxsize=2)
def get(case):return certified_factor_stability(PROTO,case,replay_beta=False)

@pytest.mark.parametrize('case',CASES)
def test_direct_case_evidence_matches_source(case):
    result=get(case)
    original=json.loads((EVIDENCE/(case+'_build3c_quantile_to_factor_stability.json')).read_bytes())
    assert result==original
    assert result['schema']==SCHEMA
    assert result['classification']=='PRIVATE' and result['claim']=='SOFT_ONLY'
    assert Q(result['full_indexed_path_log_mass_ratio_abs_bound_exact'])>0
    assert Q(result['indexed_finite_q2_posterior_TV_quantile_only_upper_exact'])<Q(1,10**12)
    assert result['original_source_binary64_exp_softmax_gaussian_poisson_error_bounded'] is False
    assert result['continuous_beta_quadrature_error_certified'] is False
    assert result['global_joint_accuracy_established'] is False


def test_exact_source_bound_values_and_case_gap():
    c06=get(CASES[0]);c08=get(CASES[1])
    assert Q(c06['full_indexed_path_log_mass_ratio_abs_bound_exact'])>Q(14,10**14)
    assert Q(c06['full_indexed_path_log_mass_ratio_abs_bound_exact'])<Q(141,10**15)
    assert Q(c08['full_indexed_path_log_mass_ratio_abs_bound_exact'])>Q(16,10**14)
    assert Q(c08['full_indexed_path_log_mass_ratio_abs_bound_exact'])<Q(162,10**15)
    # C08 has one extra B marked term instead of C06's unavailable sensor.
    b08=next(x for x in c08['epoch_factor_budgets'][1]['sensors'] if x['sensor_id']=='B')
    b06=next(x for x in c06['epoch_factor_budgets'][1]['sensors'] if x['sensor_id']=='B')
    assert b06['status']=='UNAVAILABLE' and Q(b06['conditional_log_emission_error_bound'])==0
    assert b08['status']=='ACTIVE' and b08['observed_marks']==1
    assert Q(c08['full_indexed_path_log_mass_ratio_abs_bound_exact'])-Q(c06['full_indexed_path_log_mass_ratio_abs_bound_exact'])==Q(b08['conditional_log_emission_error_bound'])

@pytest.mark.parametrize('case',CASES)
def test_recompute_normalized_error_with_exact_fractions(case):
    c=get(case);E=Q(c['full_indexed_path_log_mass_ratio_abs_bound_exact'])
    assert 0<2*E<1
    assert Q(c['indexed_finite_q2_evidence_relative_error_quantile_only_upper_exact'])==E/(1-E)
    assert Q(c['indexed_finite_q2_posterior_TV_quantile_only_upper_exact'])==E/(1-2*E)
    assert Q(c['full_indexed_path_bounded_metric_W1_quantile_only_upper_exact'])==Q(1,10**14)+E/(1-2*E)


def test_scheduled_missing_lipschitz_not_confused_with_zero_return():
    for case in CASES:
        obj=get(case)
        a0=next(x for x in obj['epoch_factor_budgets'][0]['sensors'] if x['sensor_id']=='A')
        assert a0['status']=='SCHEDULED_MISSING'
        # r_nonempty=.48, r_empty=.88, hence multiplier=.4/.12=10/3.
        assert Q(a0['missing_or_active_log_multiplier'])==Q.from_float(.88).__sub__(Q.from_float(.48))/min(1-Q.from_float(.88),1-Q.from_float(.48))
        assert Q(a0['missing_or_active_log_multiplier'])>Q(3)


def test_spatial_normalizer_bound_covers_both_physical_epochs():
    for case in CASES:
        obj=get(case)
        assert len(obj['epoch_factor_budgets'])==2
        for epoch in obj['epoch_factor_budgets']:
            assert Q(epoch['spatial_log_row_error_bound'])==2*2*Q.from_float(.2)*Q(3,2)*Q(1,10**14)
            assert sum((Q(v['conditional_log_emission_error_bound']) for v in epoch['sensors']),Q(epoch['spatial_log_row_error_bound'])) == Q(epoch['combined_epoch_log_error_bound'])

@pytest.mark.parametrize('case',CASES)
def test_dev42_parent_certificate_source_digest_pinned(case):
    p=ROOT/'evidence/b017_build3b_stage'/(case+'_build3b_survivor_beta_certificate.json')
    assert hashlib.sha256(p.read_bytes()).hexdigest()==PARENT_CERT_SHAS[case]
    assert get(case)['parent_source_quantile_certificate_sha256']==PARENT_CERT_SHAS[case]


def test_replay_beta_cdf_parent_proof_in_original_mode():
    # Recheck the parent-propagated CDF inequalities, not merely hashes.
    obj=certified_factor_stability(PROTO,CASES[0],replay_beta=True)
    assert obj==get(CASES[0])


def test_independent_stdlib_only_reviewer_accepts_both_cases():
    p=subprocess.run([sys.executable,str(REVIEW),str(ROOT)],capture_output=True,text=True,check=True)
    o=json.loads(p.stdout)
    assert o['result']=='PASS' and {x['case_id'] for x in o['cases']}==set(CASES)


def _mini_root(tmp_path):
    root=tmp_path/'source'
    for case in CASES:
        rel=f'evidence/b017_build3b_stage/{case}_build3b_survivor_beta_certificate.json'
        out=root/rel;out.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/rel,out)
        rel=f'evidence/b017_build3c_stage/{case}_build3c_quantile_to_factor_stability.json'
        out=root/rel;out.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/rel,out)
    for rel in ('evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json',
                'evidence/b017_build3c_stage/BUILD3C_EVIDENCE_INDEX.json'):
        out=root/rel;out.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/rel,out)
    return root


def _review_refuses(root):
    p=subprocess.run([sys.executable,str(REVIEW),str(root)],capture_output=True,text=True)
    assert p.returncode!=0 and 'BUILD3C_INDEPENDENT_REFUSAL:' in p.stderr

@pytest.mark.parametrize('mutation',[
    'forged_index_tv','forged_component','forged_math_claim','forged_global_claim',
    'forged_binary64_claim','forged_case','changed_sensor_mask','changed_parent_cert',
    'rehashed_index','malformed_duplicate_key'])
def test_independent_reviewer_refuses_rehashed_hostile_evidence(tmp_path,mutation):
    root=_mini_root(tmp_path)
    case=CASES[0]
    name=f'{case}_build3c_quantile_to_factor_stability.json'
    casepath=root/'evidence/b017_build3c_stage'/name
    obj=json.loads(casepath.read_bytes())
    proto=root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    if mutation=='forged_index_tv':obj['indexed_finite_q2_posterior_TV_quantile_only_upper_exact']='0'
    elif mutation=='forged_component':obj['epoch_factor_budgets'][0]['sensors'][0]['conditional_log_emission_error_bound']='0'
    elif mutation=='forged_math_claim':obj['complete_original_real_source_integrands_certified']=True
    elif mutation=='forged_global_claim':obj['global_joint_accuracy_established']=True
    elif mutation=='forged_binary64_claim':obj['original_source_binary64_exp_softmax_gaussian_poisson_error_bounded']=True
    elif mutation=='forged_case':obj['case_id']='C05_B1_scheduled_missing'
    elif mutation=='changed_sensor_mask':
        p=json.loads(proto.read_bytes())
        for entry in p['cases']:
            if entry['id']==case:entry['epochs'][1]['scheduled_missing_sensors']=['B']
        proto.write_text(json.dumps(p,sort_keys=True))
    elif mutation=='changed_parent_cert':
        path=root/f'evidence/b017_build3b_stage/{case}_build3b_survivor_beta_certificate.json'
        p=json.loads(path.read_bytes());p['minimum_strict_rational_margin']='-1';path.write_text(json.dumps(p))
    elif mutation=='rehashed_index':
        obj['indexed_finite_q2_evidence_relative_error_quantile_only_upper_exact']='0'
    elif mutation=='malformed_duplicate_key':
        casepath.write_text('{"case_id":"X","case_id":"Y"}')
    if mutation not in ('changed_sensor_mask','changed_parent_cert','malformed_duplicate_key'):
        casepath.write_text(json.dumps(obj,sort_keys=True,separators=(',',':'))+'\n')
        # Forge SHA as well to ensure reviewer checks real mathematical relations.
        idx=root/'evidence/b017_build3c_stage/BUILD3C_EVIDENCE_INDEX.json'
        i=json.loads(idx.read_bytes())
        i['cases'][0]['sha256']=hashlib.sha256(casepath.read_bytes()).hexdigest()
        idx.write_text(json.dumps(i))
    _review_refuses(root)


def test_review_refuses_missing_source(tmp_path):
    root=_mini_root(tmp_path)
    (root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json').write_text('{}')
    _review_refuses(root)


def test_build3c_output_reproduces_bytes(tmp_path):
    from scripts.generate_b017_build3c_factor_stability import run
    out=tmp_path/'evidence';run(ROOT,out)
    for f in EVIDENCE.glob('*.json'):
        assert (out/f.name).read_bytes()==f.read_bytes()


def test_refuse_unsupported_case_and_altered_source(tmp_path):
    with pytest.raises(Refusal):certified_factor_stability(PROTO,'C05_B1_scheduled_missing',replay_beta=False)
    z=tmp_path/'proto.json';z.write_bytes(PROTO.read_bytes()+b'\n')
    with pytest.raises(Refusal):certified_factor_stability(z,CASES[0],replay_beta=False)


def test_numeric_diagnostic_softmax_and_mixture_continuity():
    """Independent floating illustration only; not a source operation proof."""
    from math import exp, log, fsum
    from random import Random
    rng=Random(43)
    c=Q(3,2);h=Q.from_float(.2);delta=Q(1,10**14)
    b=2*2*h*c*delta
    for _ in range(100):
        old=[rng.uniform(-3,3) for _ in range(4)]
        new=[z+rng.uniform(-1,1)*float(2*h*c*delta) for z in old]
        def probs(v):
            terms=[exp(x-max(v)) for x in v]
            return [x/fsum(terms) for x in terms]
        p=probs(old);q=probs(new)
        assert all(abs(log(x/y))<=float(b)*1.01+1e-14 for x,y in zip(p,q))
