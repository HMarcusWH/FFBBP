from pathlib import Path
import json
import pytest
from ffbbp.p1_f001_contracts import Refusal
from tools.verify_p1_f001_registry import check

ROOT=Path(__file__).resolve().parent.parent
REGISTRY=ROOT/'release/P1_REFERENCE_PROFILE_REGISTRY.json'

def test_exact_registry_source_pinned():
    s=check(REGISTRY,ROOT)
    assert s['status']=='PASS_SCOPED_P1_REFERENCE_REGISTRY_INTEGRITY_ONLY'
    assert s['model_cards']==6 and not s['real_world_admission']


def _change(tmp_path,update):
    d=json.loads(REGISTRY.read_text());update(d)
    p=tmp_path/'reg.json';p.write_text(json.dumps(d));return p


def test_missing_profile_refuses(tmp_path):
    path=_change(tmp_path,lambda d:d['profiles'].pop())
    with pytest.raises(Refusal,match='REGISTRY_COVERAGE'):check(path,ROOT)


def test_changed_source_hash_refuses(tmp_path):
    path=_change(tmp_path,lambda d:d['profiles'][0].__setitem__('implementation_sha256','0'*64))
    with pytest.raises(Refusal,match='SOURCE_SHA_MISMATCH'):check(path,ROOT)


def test_real_admission_promotion_refuses(tmp_path):
    path=_change(tmp_path,lambda d:d['profiles'][1].__setitem__('real_world_admitted',True))
    with pytest.raises(Refusal,match='UNSUPPORTED_CLAIM_PROMOTION'):check(path,ROOT)


def test_profile_status_promotion_refuses(tmp_path):
    path=_change(tmp_path,lambda d:d['profiles'][1].__setitem__('admission_status','QUALIFIED_REAL_PROFILE'))
    with pytest.raises(Refusal,match='UNSUPPORTED_CLAIM_PROMOTION'):check(path,ROOT)


def test_path_escape_refuses(tmp_path):
    path=_change(tmp_path,lambda d:d['profiles'][0].__setitem__('implementation_file','../../outside.py'))
    with pytest.raises(Refusal,match='SOURCE_PATH_ESCAPE'):check(path,ROOT)


def test_claim_field_promotion_refuses(tmp_path):
    path=_change(tmp_path,lambda d:d['capability_claims'].__setitem__('real_sources','GRANTED'))
    with pytest.raises(Refusal,match='UNSUPPORTED_CLAIM_PROMOTION'):check(path,ROOT)
