"""Build3D frozen C06/C08 source-level LOCAL floating-point witnesses."""
import hashlib, json, subprocess, sys, shutil
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path
from zipfile import ZipFile
import pytest

from ffbbp.b017_build3d_binary64_witness import (
    CASES, SCHEMA, exp_interval, sqrt_interval, pi_interval,
    gaussian_interval, produce, generate, PARENT_SHA)
from ffbbp.common import Refusal

ROOT=Path(__file__).resolve().parents[1]
PROTOCOL=ROOT/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
EV=ROOT/'evidence/b017_build3d_stage'
REVIEW=ROOT/'scripts/review_b017_build3d_binary64_witness.py'

@lru_cache(maxsize=2)
def get(case):return produce(PROTOCOL,case)

@pytest.mark.parametrize('case',CASES)
def test_c06_c08_exact_source_evidence_deterministically_replay(case):
    raw=(EV/(case+'_build3d_binary64_local_witness.json')).read_bytes()
    assert json.loads(raw)==get(case)
    c=get(case)
    assert c['schema']==SCHEMA and c['parent_dev43_archive_sha256']==PARENT_SHA
    assert c['sampled_state_count']==5
    assert c['conditional_survivor_newborn_path_count']==3
    assert c['source_binary64_primitive_exp_probe_count']>=55
    assert c['all_1153156_transition_arcs_binary64_certified'] is False
    assert c['complete_original_source_binary64_posterior_error_certified'] is False
    assert c['continuous_beta_quadrature_error_certified'] is False

@pytest.mark.parametrize('case',CASES)
def test_local_actual_source_numerical_errors_bounded_but_not_global(case):
    c=get(case)
    assert {w['category'] for w in c['selected_source_worlds']}=={
        'empty_field0','single_field0','single_field1','pair_separate_field0','pair_grouped_field1'}
    assert {w['category'] for w in c['conditional_source_worlds']}=={
        'survivor_plus_newborn','one_survivor_from_pair','two_survivors_grouped'}
    for w in c['selected_source_worlds']+c['conditional_source_worlds']:
        assert w['spatial']
        for factor in w['spatial']+w['emissions']:
            bounds=tuple(F(x) for x in factor['exact_real_interval_outward'])
            observed=F.from_float(float.fromhex(factor['float_hex']))
            assert bounds[0]<=bounds[1]
            assert factor['binary64_absolute_error_upper_1e30_ceiling']>=max(abs(observed-bounds[0]),abs(observed-bounds[1]))*10**30
            assert factor['binary64_absolute_error_upper_1e30_ceiling']<10**18

@pytest.mark.parametrize('case',CASES)
def test_all_recorded_math_exp_source_arguments_are_bracketed(case):
    c=get(case)
    for x in c['source_float_exp_probes']:
        h=x['argument_hex'];y=x['source_math_exp_result_hex']
        e=exp_interval(F.from_float(float.fromhex(h)))
        assert [str(i) for i in e]==x['exact_real_exp_enclosure_outward']
        assert max(abs(F.from_float(float.fromhex(y))-k) for k in e)*10**30 <= x['binary64_absolute_error_upper_1e30_ceiling']

@pytest.mark.parametrize('arg',[F(0),F(1,4),F(-1,4),F(13,10),F(-5),F(17)])
def test_verified_exp_taylor_interior_and_reciprocal(arg):
    a,b=exp_interval(arg)
    assert 0<a<=b
    if arg==0:assert a<=1<=b
    if arg>0:assert a>=1
    if arg<0:assert b<=1
    # Python's result only a diagnostic; proof comes from rational Taylor remainder.
    import math
    v=F.from_float(math.exp(float(arg))); eps=max(F(1),abs(v))*F(1,10**13)
    assert a-eps<v<b+eps


def test_pi_and_gaussian_sqrt_rational_brackets():
    lo,hi=pi_interval()
    assert F(3141592653589793,10**15) < lo < hi < F(3141592653589794,10**15)
    a,b=sqrt_interval(F(2));assert a*a<=2<b*b
    for value in [gaussian_interval(F(0),F(0),F(1)),gaussian_interval(F(-1,4),F(1,2),F(3,4))]:
        assert 0<value[0]<value[1]<2


def test_distinct_c06_unavailable_vs_c08_marked_source():
    c06=get(CASES[0]);c08=get(CASES[1])
    assert all(w['emissions'][2]['sensor_B_status']=='UNAVAILABLE' for w in c06['selected_source_worlds'])
    assert all(w['emissions'][2]['sensor_B_status']=='ACTIVE' for w in c08['selected_source_worlds'])
    assert len(c08['source_float_exp_probes'])>len(c06['source_float_exp_probes'])


def test_independent_reviewer_accepts_exact_source_c06_c08():
    p=subprocess.run([sys.executable,str(REVIEW),str(ROOT)],capture_output=True,text=True,timeout=60)
    assert p.returncode==0,p.stderr
    d=json.loads(p.stdout)
    assert d['result']=='PASS' and len(d['cases'])==2


def test_exact_byte_regeneration_from_source(tmp_path):
    dest=tmp_path/'generated'
    result=generate(PROTOCOL,dest)
    for file in [*CASES]:
        n=file+'_build3d_binary64_local_witness.json'
        assert (dest/n).read_bytes()==(EV/n).read_bytes()
    assert (dest/'BUILD3D_EVIDENCE_INDEX.json').read_bytes()==(EV/'BUILD3D_EVIDENCE_INDEX.json').read_bytes()


def test_unsupported_and_changed_source_refused(tmp_path):
    with pytest.raises(Refusal):produce(PROTOCOL,'C05_B1_scheduled_missing')
    p=tmp_path/'frozen.json';p.write_bytes(PROTOCOL.read_bytes()+b'\n')
    with pytest.raises(Refusal):produce(p,CASES[0])
    with pytest.raises(Refusal):exp_interval(F(25))


def _minimal(tmp_path):
    root=tmp_path/'candidate'; (root/'evidence/b017_build3d_stage').mkdir(parents=True)
    (root/'ffbbp').symlink_to(ROOT/'ffbbp',target_is_directory=True)
    (root/'evidence/e7_e3g_d24r_research').symlink_to(ROOT/'evidence/e7_e3g_d24r_research',target_is_directory=True)
    for x in EV.iterdir():shutil.copyfile(x,root/'evidence/b017_build3d_stage'/x.name)
    return root


def _rehash(root,name):
    p=root/'evidence/b017_build3d_stage'/name
    idx=root/'evidence/b017_build3d_stage/BUILD3D_EVIDENCE_INDEX.json'
    d=json.loads(idx.read_bytes())
    for entry in d['cases']:
        if entry['filename']==name:entry['sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
    idx.write_text(json.dumps(d,sort_keys=True,separators=(',',':'))+'\n')

@pytest.mark.parametrize('mutation',[
    'false_exp_ceiling','forged_exp_return','forged_exp_interval','false_emission_ceiling',
    'false_spatial_bound','forged_science_claim','forged_universal_libm','forged_full_arcs',
    'changed_parent_state','changed_child_identity','duplicate_json_key','forged_case_identity'])
def test_rehashed_hostile_evidence_cannot_pass_independent_reviewer(tmp_path,mutation):
    root=_minimal(tmp_path)
    name=CASES[0]+'_build3d_binary64_local_witness.json'
    p=root/'evidence/b017_build3d_stage'/name
    obj=json.loads(p.read_bytes())
    if mutation=='false_exp_ceiling':obj['source_float_exp_probes'][0]['binary64_absolute_error_upper_1e30_ceiling']=0
    elif mutation=='forged_exp_return':obj['source_float_exp_probes'][0]['source_math_exp_result_hex']='0x1.123456p+0'
    elif mutation=='forged_exp_interval':obj['source_float_exp_probes'][0]['exact_real_exp_enclosure_outward']=['0','1']
    elif mutation=='false_emission_ceiling':obj['selected_source_worlds'][0]['emissions'][0]['binary64_absolute_error_upper_1e30_ceiling']=0
    elif mutation=='false_spatial_bound':obj['selected_source_worlds'][1]['spatial'][0]['exact_real_interval_outward']=['0','0']
    elif mutation=='forged_science_claim':obj['general_joint_accuracy_established']=True
    elif mutation=='forged_universal_libm':obj['universal_libm_accuracy_claim']=True
    elif mutation=='forged_full_arcs':obj['all_1153156_transition_arcs_binary64_certified']=True
    elif mutation=='changed_parent_state':obj['conditional_source_worlds'][0]['parent_state_sha256']='0'*64
    elif mutation=='changed_child_identity':obj['conditional_source_worlds'][1]['child_transition_source_row_index']=999
    elif mutation=='forged_case_identity':obj['case_id']='C08_B1_shift_minus025'
    if mutation=='duplicate_json_key':
        p.write_bytes(p.read_bytes()[:-2]+b',"schema":"second"}\n')
    else:
        p.write_text(json.dumps(obj,sort_keys=True,separators=(',',':'))+'\n')
    _rehash(root,name)
    v=subprocess.run([sys.executable,str(REVIEW),str(root)],capture_output=True,text=True,timeout=60)
    assert v.returncode!=0 and 'BUILD3D_INDEPENDENT_REFUSAL' in v.stderr, (mutation,v.stdout,v.stderr)
