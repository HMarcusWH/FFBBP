"""Bounded N19 actual-source numerical certificate and adversarial refusals."""
from __future__ import annotations
import copy,hashlib,json,os
from fractions import Fraction as F
from pathlib import Path
import pytest
from ffbbp.common import Refusal
from ffbbp.b017_native_transition_n19 import (
 canonical,produce,preflight,source_ideal_weights,support,SCHEMA,PARENT_SHA,CEILING,group_ideal)
from tools.verify_b017_n19_independent import review,exp_ref,read_json

ROOT=Path(__file__).resolve().parents[1]
CERT=ROOT/'evidence/b017_n19/N19_FINITE_Q2_FULL_NATIVE_TRANSITION_CERTIFICATE.json'
REFERENCE=ROOT/'evidence/b017_n19/N19_INDEPENDENT_RATIONAL_REVIEW.json'

@pytest.fixture(scope='module')
def document():return read_json(CERT)

def tamper(tmp_path,document,fn):
 altered=copy.deepcopy(document);fn(altered)
 dst=tmp_path/'forged.json';dst.write_bytes(canonical(altered))
 with pytest.raises(Refusal):review(ROOT,dst)

def test_source_parent_is_still_frozen():
 m=preflight(ROOT)
 assert m.model_digest=='cdc86bdf9b1bf449050088790c6f054f8a7be5d5113a3a8049f6eaf3952bddb6'

def test_two_cases_and_no_actor_promotions(document):
 assert document['source_cases']==['C06_B1_unavailable_unscheduled','C08_B1_shift_minus025']
 assert document['claim']=='SOFT_ONLY' and document['classification']=='PRIVATE'
 assert document['native_global_posterior_TV_certified'] is False
 assert document['real_world_field_or_operational_qualification'] is False

def test_actual_first_second_support(document):
 assert (document['first_world_count'],document['second_epoch_native_arcs'])==(1058,1153156)
 assert document['maximum_native_branch_terms_per_transition_row']==1090

def test_finite_w_and_spatial_certification_counts(document):
 assert len(document['spatial_rows'])==5030
 assert document['source_spatial_invocations']==86814
 assert document['unique_exact_spatial_exponents']==2059
 assert sum(len(row['branches']) for row in document['spatial_rows'])==19390

def test_source_group_mass_defect_preserved(document):
 assert F(document['source_group_max_raw_row_mass_defect_exact'])==F(1,2**54)
 assert any(F(row['raw_sum_exact'])!=1 for row in document['group_rows'])

def test_full_raw_row_l1_strict_limit(document):
 assert F(document['conservative_complete_native_transition_l1_upper_exact'])<CEILING
 assert F(document['max_source_population_raw_vs_real_l1_exact'])>0

def test_exact_producer_replay_byte_identity():
 assert canonical(produce(ROOT))==CERT.read_bytes()

def test_independent_review_complete_byte_identity():
 result=review(ROOT,CERT)
 assert result['spatial_configurations']==5030
 assert canonical(result)==REFERENCE.read_bytes()

def test_independent_exp_interval_zero():
 assert exp_ref(F(0))==(F(1),F(1))

def test_independent_exp_interval_reciprocal():
 l,u=exp_ref(F(2,5));nl,nu=exp_ref(F(-2,5))
 assert l>0 and l<u and nl==1/u and nu==1/l

def test_independent_exp_geometric_tail_known_bounds():
 l,u=exp_ref(F(1,2))
 assert F(8,5)<l<u<F(17,10)

def test_preflight_refuses_bad_root(tmp_path):
 with pytest.raises(Refusal):preflight(tmp_path)

def test_certificate_cannot_be_noncanonical(tmp_path):
 dest=tmp_path/'bad.json';dest.write_bytes(CERT.read_bytes().replace(b'"PRIVATE"',b'"PRIVATE" ',1))
 with pytest.raises(Refusal):review(ROOT,dest)

def test_duplicated_json_keys_refused(tmp_path):
 raw=CERT.read_text()
 dest=tmp_path/'duplicate.json';dest.write_text(raw.replace('"schema":','"schema":"INJECTED","schema":',1))
 with pytest.raises(Refusal):review(ROOT,dest)

def test_claim_elevation_refused(tmp_path,document):
 tamper(tmp_path,document,lambda x:x.__setitem__('native_global_posterior_TV_certified',True))

def test_malicious_parent_digest_refused(tmp_path,document):
 tamper(tmp_path,document,lambda x:x.__setitem__('parent_N18_zip_sha256','0'*64))

def test_model_digest_switch_refused(tmp_path,document):
 tamper(tmp_path,document,lambda x:x.__setitem__('model_sha256','0'*64))

def test_spatial_evidence_removal_refused(tmp_path,document):
 tamper(tmp_path,document,lambda x:x['spatial_rows'].pop())

def test_spatial_issued_probability_mutation_refused(tmp_path,document):
 def edit(x):x['spatial_rows'][0]['branches'][0]['native_hex']='0x1.0000000000000p-1'
 tamper(tmp_path,document,edit)

def test_spatial_interval_narrowing_refused(tmp_path,document):
 def edit(x):x['spatial_rows'][1]['branches'][0]['upper_grid']=0
 tamper(tmp_path,document,edit)

def test_group_defect_concealment_refused(tmp_path,document):
 tamper(tmp_path,document,lambda x:x.__setitem__('source_group_max_raw_row_mass_defect_exact','0'))

def test_group_event_relabel_refused(tmp_path,document):
 def edit(x):x['group_rows'][0]['branches'][0]['event']='MERGE'
 tamper(tmp_path,document,edit)

def test_field_marginal_mutation_refused(tmp_path,document):
 def edit(x):x['field_rows'][0]['native_hex'][0]='0x1.0000000000000p-1'
 tamper(tmp_path,document,edit)

def test_extent_component_mutation_refused(tmp_path,document):
 def edit(x):x['extent_component_rows'][0]['native_hex'][0]='0x1.0000000000000p-1'
 tamper(tmp_path,document,edit)

def test_error_budget_forgery_refused(tmp_path,document):
 tamper(tmp_path,document,lambda x:x.__setitem__('max_source_spatial_raw_vs_real_l1_upper_exact','0'))

def test_falsified_precision_refused(tmp_path,document):
 tamper(tmp_path,document,lambda x:x.__setitem__('complete_native_transition_l1_strict_uniform_upper','1/1000000000000000000'))

def test_source_quadrature_uncertainty_not_merged(document):
 assert document['N16_quantile_error_and_continuous_W_quadrature_bias_separate'] is True
 assert document['exact_real_comparator_conditions_on_source_issued_q2_W_not_ideal_algebraic_nodes'] is True
