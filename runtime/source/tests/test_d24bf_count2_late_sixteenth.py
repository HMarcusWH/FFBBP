"""D24BF scoped mathematical and negative tests; never operational validation."""
from __future__ import annotations
from pathlib import Path
from fractions import Fraction as F
import copy,hashlib,json
import pytest
from ffbbp.d24bf_count2_late_sixteenth import (
    birth_sixteenth_mass,source_parent_box,conservative_child_mass,
    certify,source_integral,load_parent,Refusal,COUNT,PARENT_CERT_SHA256,
)
from tools.verify_d24bf_independent import (
    review,independent_mass,independent_conditional,independent_cdf_at_eighth,
)
from ffbbp.d24be_eighth_parent import conditional_axis0_eighth

ROOT=Path(__file__).resolve().parents[1]
CASES=tuple(PARENT_CERT_SHA256)
PROTOCOL=ROOT/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'

@pytest.fixture(scope='module')
def records():
    return {case:certify(ROOT,case) for case in CASES}

@pytest.fixture(scope='module')
def reviewed(records):
    return {case:review(ROOT,records[case]) for case in CASES}


def test_exact_beta_22_partition_sums_one():
    assert sum((birth_sixteenth_mass(i) for i in range(16)),F(0))==1
    assert birth_sixteenth_mass(0)==birth_sixteenth_mass(15)
    assert birth_sixteenth_mass(7)==birth_sixteenth_mass(8)

@pytest.mark.parametrize('bad',[-1,16,32,0.3,'1',True,None])
def test_no_bad_sixteenth(bad):
    with pytest.raises(Refusal):birth_sixteenth_mass(bad)

@pytest.mark.parametrize('c0,c1',[(0,-1),(0,2),(16,0),(-1,1),(True,0),(1,'0')])
def test_parent_box_rejects_bad_domains(c0,c1):
    with pytest.raises(Refusal):source_parent_box(c0,c1)

@pytest.mark.parametrize('child',[(0,),(-1,0,0,0),(0,0,0,2),[0,0,0,0]])
def test_child_cell_rejects_bad_shape_or_type(child):
    with pytest.raises((Refusal,TypeError)):conservative_child_mass(0,0,child)

@pytest.mark.parametrize('parent',list(range(16)))
def test_eighth_envelope_contains_independent_child(parent):
    for h in (0,1):
        a=conditional_axis0_eighth(parent//2,h)
        b=independent_conditional(parent,h)
        assert 0<=a[0]<=b[0]<=b[1]<=a[1]<=1

@pytest.mark.parametrize('case',CASES)
def test_frozen_certification_finite_and_improved(records,case):
    d=records[case]
    assert d['classification']=='PRIVATE' and d['claim']=='SOFT_ONLY'
    assert d['count_TV_upper_strictly_improved']
    assert d['active_count']==2 and d['active_endpoint']=='UPPER'
    assert F(d['count_TV_new_upper_exact'])<F(d['count_TV_previous_upper_exact'])
    assert F(d['count_TV_new_upper_exact'])>F(1,100)
    assert F(d['total_evidence_lower_exact'])>0
    assert d['source_history_intersection']['strict_upper_improvement']

@pytest.mark.parametrize('case',CASES)
def test_identical_source_and_nine_history_records(records,case):
    d=records[case];p=load_parent(ROOT,case)
    assert d['parent_D24BE_SHA256']==PARENT_CERT_SHA256[case]
    assert d['finite_q2_count_posterior_exact']==p['finite_q2_count_posterior_exact']
    diffs=[]
    for old,new in zip(p['history_intervals'],d['history_intervals']):
        assert new['terminal_count']==COUNT[new['history']]
        if old!=new:diffs.append(new['history'])
    assert diffs==['1_births_survive_1_late']

@pytest.mark.parametrize('case',CASES)
def test_independent_math_review(reviewed,records,case):
    r=reviewed[case];d=records[case]
    assert r['exhaustive_vertices']==1024
    assert r['independent_field_pairs']==4
    assert r['independent_source_law_group_kernel_check']
    assert r['independent_history_mass_nested']
    assert F(r['independent_tv_exact'])==F(d['count_TV_new_upper_exact'])
    assert r['full_source_instruction_DAG_proved'] is False

@pytest.mark.parametrize('case',CASES)
def test_independent_mass_nested(records,case):
    d=records[case];lo,hi,fields=independent_mass(ROOT,case)
    raw=d['new_source_history']
    assert F(raw['lower_exact'])<=lo<=hi<=F(raw['upper_exact'])
    for name,pair in fields.items():
        prod=raw['field_pair_terms'][name]
        assert F(prod['lower_exact'])<=pair[0]<=pair[1]<=F(prod['upper_exact'])

@pytest.mark.parametrize('case',CASES)
def test_reviewer_detects_forged_stronger_claim(records,case):
    bad=copy.deepcopy(records[case]);bad['one_percent_or_high_fidelity_accuracy_proved']=True
    with pytest.raises(ValueError,match='forged'):review(ROOT,bad)

@pytest.mark.parametrize('case',CASES)
def test_reviewer_detects_changed_mass(records,case):
    bad=copy.deepcopy(records[case]);bad['history_intervals'][0]['upper_exact']='1/2'
    with pytest.raises(ValueError):review(ROOT,bad)

@pytest.mark.parametrize('case',CASES)
def test_reviewer_detects_changed_q2(records,case):
    bad=copy.deepcopy(records[case]);bad['finite_q2_count_posterior_exact'][0]='1/2'
    with pytest.raises(ValueError):review(ROOT,bad)

@pytest.mark.parametrize('case',CASES)
def test_reviewer_detects_missing_history(records,case):
    bad=copy.deepcopy(records[case]);bad['history_intervals'].pop()
    with pytest.raises(ValueError):review(ROOT,bad)

@pytest.mark.parametrize('case',CASES)
def test_reviewer_detects_forged_parent_hash(records,case):
    bad=copy.deepcopy(records[case]);bad['parent_D24BE_SHA256']='0'*64
    with pytest.raises(ValueError):review(ROOT,bad)

@pytest.mark.parametrize('case',CASES)
def test_reviewer_detects_forged_tv(records,case):
    bad=copy.deepcopy(records[case]);bad['count_TV_new_upper_exact']='0'
    with pytest.raises(ValueError):review(ROOT,bad)

@pytest.mark.parametrize('case',CASES)
def test_reviewer_detects_changed_group_cardinality(records,case):
    bad=copy.deepcopy(records[case]);bad['new_source_history']['parent_axis0_sixteenths']=32
    with pytest.raises(ValueError):review(ROOT,bad)


def test_unadmitted_C05_C07_refused():
    for case in ('C05_B1_scheduled_missing','C07_B1_active_empty'):
        with pytest.raises(Refusal):source_integral(PROTOCOL,case)


def test_protocol_mutation_refused(tmp_path):
    test=tmp_path/'protocol.json';test.write_bytes(PROTOCOL.read_bytes()+b' ')
    with pytest.raises(Refusal):source_integral(test,CASES[0])


def test_source_parent_digest_mutation_refused(tmp_path):
    case=CASES[0]
    directory=tmp_path/'evidence'/'d24be_eighth_beta';directory.mkdir(parents=True)
    src=ROOT/'evidence'/'d24be_eighth_beta'/(case+'.D24BE_CERT.json')
    (directory/src.name).write_bytes(src.read_bytes()+b' ')
    with pytest.raises(Refusal):load_parent(tmp_path,case)


def test_all_current_outputs_abstain(records):
    prohibited=('full_source_exact_real_instruction_DAG_proved',
                'continuous_atomic_W_full_TV_small_proved',
                'one_percent_or_high_fidelity_accuracy_proved',
                'native_HGCO_full_runtime_qualified',
                'external_source_rights_clock_and_authenticity_qualified',
                'real_world_identity_causality_or_operational_actions_allowed',
                'github_or_lean_used')
    for doc in records.values():
        for key in prohibited:assert doc[key] is False
        assert doc['original_B001_B068_new_full_acceptances']==0


def test_deterministic_canonical_witness_bytes(records):
    canonical=lambda x:(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'))+'\n').encode()
    for case,d in records.items():
        p=ROOT/'evidence/d24bf_count2_sixteenth'/(case+'.D24BF_CERT.json')
        assert canonical(d)==p.read_bytes()


def test_frozen_parent_case_digest_positive():
    for name,sha in PARENT_CERT_SHA256.items():
        data=(ROOT/'evidence/d24be_eighth_beta'/(name+'.D24BE_CERT.json')).read_bytes()
        assert hashlib.sha256(data).hexdigest()==sha
