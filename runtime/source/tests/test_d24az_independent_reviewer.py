"""D24AZ sealed mathematical witness negative tests, no source imports in reviewer."""
import copy,json
from pathlib import Path
import pytest
from tools.verify_d24az_independent import review,ReviewRefusal

WITNESS=Path(__file__).resolve().parents[1]/'evidence/d24az_revisioned_owner/D24AZ_SYNTHETIC_WITNESS.json'

def witness():return json.loads(WITNESS.read_text())

def test_external_standalone_reviewer_passes_all():
    r=review(witness())
    assert r['status']=='PASS_SOURCE_SCOPED_ONLY'
    assert r['independent_event_updates']==15

@pytest.mark.parametrize('field',[ 'parent_D24AY_sha256', 'claim','classification',
   'model_role','independent_native_W3W4_port_parity','real_actor_attribution',
   'continuous_Beta_precision_certified','bogus_new_claim'])
def test_forged_authority_rejected(field):
    w=witness()
    if field in ('independent_native_W3W4_port_parity','real_actor_attribution','continuous_Beta_precision_certified'):
        w[field]=True
    else:w[field]='NEW_AUTHORITY'
    with pytest.raises((ReviewRefusal,ValueError,KeyError)):review(w)

@pytest.mark.parametrize('field',['source_case','proposal','posterior','marginals','evidence','journal_tip','generation'])
def test_mutated_exact_evidence_rejected(field):
    w=witness(); e=w['cases'][0]['events'][0]
    if field=='source_case':e['revision']['source_case']['observations'][0]['marks']=['0']
    elif field=='proposal':e['revision']['proposal']['likelihoods'][0]='0'
    elif field=='posterior':e['snapshot']['posterior'][0]='0'
    elif field=='marginals':e['snapshot']['marginals']['H'][0]='0'
    elif field=='evidence':e['snapshot']['evidence']='1'
    elif field=='journal_tip':e['journal_tip']='0'*64
    else:e['generation']+=1
    with pytest.raises((ReviewRefusal,ValueError,KeyError)):review(w)

def test_missing_case_refused():
    w=witness();w['cases']=w['cases'][:-1]
    with pytest.raises(ReviewRefusal):review(w)

def test_missing_correction_refused():
    w=witness();w['cases'][0]['events'].pop()
    with pytest.raises(ReviewRefusal):review(w)

def test_duplicate_sourced_factor_refused_even_with_new_event(tmp_path):
    w=witness();x=w['cases'][0]['events'][2]['revision']
    x['source_case']['observations'][0]['raw_root']='camera-A0'
    with pytest.raises(ReviewRefusal):review(w)
