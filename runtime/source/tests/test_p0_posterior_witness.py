"""Destructive/positive tests for the P0 historical complete-coordinate binding.

Run with FFBBP_P0_N33_DB pointing to the frozen N33 synthetic journal.
"""
import copy,os
from pathlib import Path
import pytest
from ffbbp_research_reference import p0_posterior_witness_builder as b
from ffbbp_research_reference import p0_independent_binding as v

DB_ENV='FFBBP_P0_N33_DB'

@pytest.fixture(scope='module')
def case():
    p=os.environ.get(DB_ENV)
    if not p:pytest.skip('requires frozen N33 synthetic journal, set FFBBP_P0_N33_DB')
    p=Path(p).resolve()
    return p,b.build(p,1)

def altered(x,modify):
    d=copy.deepcopy(x);modify(d);d['snapshot_sha256']=b.shao({k:v for k,v in d.items() if k!='snapshot_sha256'})
    return d

def refuse(w,db):
    with pytest.raises((AssertionError,ValueError,KeyError,TypeError)):
        v.audit(w,db)

def test_gen1_full_supported_coordinates_and_signature(case):
    db,w=case;r=v.audit(w,db)
    assert r['historical_coordinates_verified']==26800 and r['worker_signature_verified']=='VALID'
    assert r['max_abs_coordinate_deviation']<1e-12

def test_mutated_single_coordinate_even_if_summary_recomputed(case):
    db,w=case
    def edit(a):a['joint'][0]['prob_hex']=(float.fromhex(a['joint'][0]['prob_hex'])*1.001).hex()
    refuse(altered(w,edit),db)

def test_swapped_coordinate_mass_preserving_total(case):
    db,w=case
    def edit(a):
        a['joint'][0]['prob_hex'],a['joint'][-1]['prob_hex']=a['joint'][-1]['prob_hex'],a['joint'][0]['prob_hex']
    refuse(altered(w,edit),db)

def test_removed_coordinate(case):
    db,w=case;refuse(altered(w,lambda a:a['joint'].pop()),db)

def test_duplicate_coordinate(case):
    db,w=case
    def edit(a):a['joint'][1]['key']=copy.deepcopy(a['joint'][0]['key'])
    refuse(altered(w,edit),db)

def test_prepared_evidence_change_without_signature(case):
    db,w=case
    def edit(a):a['prepared']['report']['evidence_density']*=1.1
    refuse(altered(w,edit),db)

def test_prepared_review_forgery(case):
    db,w=case
    def edit(a):a['prepared']['review']['result']='PASS_ANYWAY'
    refuse(altered(w,edit),db)

def test_wrong_source_revision(case):
    db,w=case
    def edit(a):a['case_sha256']='0'*64
    refuse(altered(w,edit),db)

def test_unregistered_field_even_with_digest_recomputed(case):
    db,w=case
    def edit(a):a['scientific_validation']='FULLY_QUALIFIED'
    refuse(altered(w,edit),db)

def test_missing_signed_binding(case):
    db,w=case
    def edit(a):a['prepared']['joint_sha']='0'*64
    refuse(altered(w,edit),db)

def test_reject_incorrect_original_db_bytes(case,tmp_path):
    db,w=case
    # Non-destructive copy, mutate untrusted source bytes, and reject before loading SQLite.
    dest=tmp_path/'tampered.sqlite';dest.write_bytes(db.read_bytes()+b'\x00')
    refuse(w,dest)
