"""D24BR scoped original-source k2 finite population and group regression."""
from __future__ import annotations
import json,math
from fractions import Fraction as F
from pathlib import Path
from itertools import product
from hashlib import sha256
import pytest
from ffbbp.d24br_finite_k2_gate import (
    produce, f, interval_div, interval_mul, finite_subset_deviation, old_world,
    expected_group, validate_root, TV, Refusal,
)
from tools.verify_d24br_finite_gate import check, Rejected
from ffbbp.d24bj_survivor_origin_audit import source_inputs

ROOT=Path(__file__).resolve().parents[1]
CASES=tuple(TV)
EVIDENCE=ROOT/'evidence/d24br_finite_gate'

@pytest.fixture(scope='module')
def docs():return {c:produce(ROOT,c) for c in CASES}

@pytest.mark.parametrize('case',CASES)
def test_source_custody_hash_and_original_model(case):
 m,pins=validate_root(ROOT,case)
 assert m.max_ever_born==m.max_live==2
 assert len(pins)==2
 assert all(sha256((ROOT/k).read_bytes()).hexdigest()==h for k,h in pins.items())

@pytest.mark.parametrize('case',CASES)
def test_certificate_byte_identical_to_generated(case,docs):
 want=json.dumps(docs[case],sort_keys=True,indent=2)+'\n'
 assert (EVIDENCE/(case+'.D24BR_CERT.json')).read_text()==want

@pytest.mark.parametrize('case',CASES)
def test_independent_review_byte_identical(case):
 result=check(ROOT,case,EVIDENCE/(case+'.D24BR_CERT.json'))
 want=json.dumps(result,sort_keys=True,indent=2)+'\n'
 assert (EVIDENCE/(case+'.D24BR_INDEPENDENT_REVIEW.json')).read_text()==want
 assert result['contexts']==16 and result['joint_mask_group_cases']==80

@pytest.mark.parametrize('case',CASES)
def test_all_cases_no_native_rounding_promotion(case,docs):
 d=docs[case]
 assert d['full_original_k2_history_with_Janossy_integrated'] is False
 assert d['uniform_original_native_libm_weight_cell_certified'] is False
 assert d['original_complete_history_native_rounding_proved'] is False
 assert d['original_B001_B068_new_full_acceptances']==0
 assert d['source_conditional_Wfree_count_TV_bound_unchanged']==TV[case]

@pytest.mark.parametrize('case',CASES)
def test_all_contexts_counts_and_distinctness(case,docs):
 rows=docs[case]['rows']
 assert len(rows)==16
 assert len({(x['field'],tuple(x['site_pair']),x['old_group_together']) for x in rows})==16
 assert sum(len(x['joint_outcomes']) for x in rows)==80
 assert sum(len(x['physical_masks']) for x in rows)==64

@pytest.mark.parametrize('case',CASES)
def test_finite_exact_source_group_row_defect_retained(case,docs):
 m,_,_=source_inputs(ROOT,case)
 g=sum((F.from_float(x) for x in m.group.base.group_event_weights),F(0))
 assert g==F(18014398509481985,18014398509481984)
 assert g-1==F(1,18014398509481984)
 assert all(F(v['raw_group_row_sum_exact'])==g for row in docs[case]['rows'] for v in row['group_rows'])

@pytest.mark.parametrize('case',CASES)
def test_native_mask_subsets_within_certificate_bound(case,docs):
 assert F(docs[case]['max_native_mask_finite_subset_deviation_upper_exact'])>0
 assert F(docs[case]['max_native_joint_finite_subset_deviation_upper_exact'])>0
 assert F(docs[case]['max_native_mask_finite_subset_deviation_upper_exact'])<F(1,10**12)
 assert F(docs[case]['max_native_joint_finite_subset_deviation_upper_exact'])<F(1,10**12)

@pytest.mark.parametrize('case',CASES)
def test_fields_only_pop_w_independent(case,docs):
 for row in docs[case]['rows']:
  twin=next(x for x in docs[case]['rows'] if x['site_pair']==row['site_pair'] and
    x['old_group_together']==row['old_group_together'] and x['field']!=row['field'])
  assert row['physical_masks']==twin['physical_masks']
  assert row['group_rows']==twin['group_rows']
  assert row['joint_outcomes']==twin['joint_outcomes']

@pytest.mark.parametrize('case',CASES)
def test_full_finite_mask_weight_is_normalized(case,docs):
 for row in docs[case]['rows']:
  l,h=map(F,row['mask_probability_sum_interval'])
  assert 0<l<=1<=h
  assert len(row['joint_outcomes'])==5

@pytest.mark.parametrize('case',CASES)
def test_source_group_stay_vs_split_merge(case,docs):
 for row in docs[case]['rows']:
  mask=next(g for g in row['physical_masks'] if g['mask']==[0,1])
  assert mask['native_mask_hex'].startswith('0x')
  two=[j for j in row['joint_outcomes'] if j['mask']==[0,1]]
  assert {j['event'] for j in two}==({'STAY','SPLIT'} if row['old_group_together'] else {'STAY','MERGE'})

@pytest.mark.parametrize('case',CASES)
def test_no_new_birth_once_two_ordinals_exhausted(case):
 m,_,_=source_inputs(ROOT,case)
 for s0,s1,together in product((0,1),(0,1),(False,True)):
  old=old_world(0,s0,s1,together)
  assert {k for _,k,_ in m.group.base.population_kernel(old)}=={0}
  assert len(m.group.base.population_kernel(old))==4

@pytest.mark.parametrize('case',CASES)
def test_one_group_row_defect_not_reinterpreted_as_full_history(case):
 p=EVIDENCE/(case+'.D24BR_CERT.json')
 obj=json.loads(p.read_text());obj['full_original_k2_history_with_Janossy_integrated']=True
 with pytest.raises(Rejected):check(ROOT,case,_write_tmp(obj,case,'overclaim'))

def _write_tmp(doc,case,suffix):
 import tempfile
 fd,path=tempfile.mkstemp(prefix='D24BR_'+suffix+'_',suffix='.json')
 import os
 with os.fdopen(fd,'w') as f:json.dump(doc,f)
 return Path(path)

@pytest.mark.parametrize('case',CASES)
def test_reviewer_refuses_source_specific_count_tv_forgery(case):
 p=EVIDENCE/(case+'.D24BR_CERT.json')
 obj=json.loads(p.read_text());obj['source_conditional_Wfree_count_TV_bound_unchanged']='0.00001'
 with pytest.raises(Rejected):check(ROOT,case,_write_tmp(obj,case,'tv'))

@pytest.mark.parametrize('case',CASES)
def test_reviewer_refuses_independently_tampered_native_bits(case):
 p=EVIDENCE/(case+'.D24BR_CERT.json')
 obj=json.loads(p.read_text());obj['rows'][0]['physical_masks'][0]['native_mask_hex']='0x0.0p+0'
 with pytest.raises(Rejected):check(ROOT,case,_write_tmp(obj,case,'native'))

@pytest.mark.parametrize('case',CASES)
def test_reviewer_refuses_selfconsistent_scientific_row_rewrite(case):
 p=EVIDENCE/(case+'.D24BR_CERT.json')
 obj=json.loads(p.read_text());obj['rows'][0]['joint_outcomes'][0]['joint_exactreal_interval']=['0','10000']
 # Claiming a much broader but self-consistent interval is not a proof and
 # should fail under independent re-evaluation of exact native error bytes.
 with pytest.raises(Rejected):check(ROOT,case,_write_tmp(obj,case,'broad'))

@pytest.mark.parametrize('case',CASES)
def test_reviewer_refuses_duplicate_context(case):
 p=EVIDENCE/(case+'.D24BR_CERT.json')
 obj=json.loads(p.read_text());obj['rows'][1]=obj['rows'][0]
 with pytest.raises(Rejected):check(ROOT,case,_write_tmp(obj,case,'duplicate'))

@pytest.mark.parametrize('case',CASES)
def test_reviewer_refuses_source_group_weight_forgery(case):
 p=EVIDENCE/(case+'.D24BR_CERT.json')
 obj=json.loads(p.read_text());obj['rows'][0]['joint_outcomes'][3]['mathematical_group_weight']='1'
 with pytest.raises(Rejected):check(ROOT,case,_write_tmp(obj,case,'group'))

@pytest.mark.parametrize('case',CASES)
def test_no_W_dependency_for_all_binary64_weights(case):
 m,_,_=source_inputs(ROOT,case)
 for sites in product((0,1),repeat=2):
  for together in (False,True):
   old=old_world(0,*sites,together)
   from ffbbp.continuous_influence import _base_stub
   C1=(0,2,((0,sites[0],(0.1,0.9)),(1,sites[1],(0.88,0.12))),old[3])
   C2=(0,2,((0,sites[0],(0.25,0.25)),(1,sites[1],(0.25,0.25))),old[3])
   assert _base_stub(m.group,C1)==_base_stub(m.group,C2)==old

def test_domain_rejections():
 with pytest.raises(Refusal):f(float('nan'))
 with pytest.raises(Refusal):f(True)
 with pytest.raises(Refusal):interval_div(F(1),F(2),F(0),F(0))
 with pytest.raises(Refusal):interval_mul((F(-1),F(2)),(F(1),F(2)))
 with pytest.raises(Refusal):finite_subset_deviation([0.1]*9,[(F(0),F(1))]*9)

def test_empty_set_is_not_forced_half_L1_for_defective_mass():
 vals=[0.25,0.25,0.25,0.25]
 intervals=[(F(1,4)+F(1,10**12),F(1,4)+F(1,10**12))]*4
 # Full-set mass defect matters, so half-L1 would be incorrect.
 assert finite_subset_deviation(vals,intervals)>=F(4,10**12)

@pytest.mark.parametrize('case',CASES)
@pytest.mark.parametrize('sites0,sites1,together,field',product((0,1),(0,1),(False,True),(0,1)))
def test_every_native_source_discrete_context_against_certified_row(case,sites0,sites1,together,field,docs):
    doc=docs[case]
    row=next(x for x in doc['rows'] if x['field']==field and x['site_pair']==[sites0,sites1]
             and x['old_group_together']==together)
    model,_,_=source_inputs(ROOT,case)
    old=old_world(field,sites0,sites1,together)
    native={(tuple(s),k):p for s,k,p in model.group.base.population_kernel(old)}
    assert all(len(v['mask'])<3 for v in row['physical_masks'])
    for maskrow in row['physical_masks']:
        mask=tuple(maskrow['mask'])
        assert maskrow['native_mask_hex']==native[(mask,0)].hex()
        a,b=map(F,maskrow['exactreal_interval'])
        assert 0<a<=b<=1
        assert F(maskrow['native_absolute_discrepancy_upper'])>=max(
            abs(F.from_float(native[(mask,0)])-a),abs(F.from_float(native[(mask,0)])-b))
    assert sum(len(m['partition'])>0 for m in row['joint_outcomes'])>=3
