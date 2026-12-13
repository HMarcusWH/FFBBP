"""Hostile and cold evidence review, including rehashed mathematical forgeries."""
from pathlib import Path
import copy,hashlib,json,shutil
import pytest
from scripts.review_b017_build3_evidence import review
from scripts.generate_b017_build3_evidence import main as generate

ROOT=Path(__file__).resolve().parents[1]
EVIDENCE=ROOT/'evidence/b017_build3_stage'


def clone(tmp_path):
    for p in EVIDENCE.glob('*.json'):
        shutil.copy2(p,tmp_path/p.name)
    return tmp_path


def mutate(tmp_path,field,callback):
    root=clone(tmp_path)
    idx_path=root/'BUILD3_EVIDENCE_INDEX.json'
    index=json.loads(idx_path.read_text())
    f=root/index['cases'][0]['file']
    d=json.loads(f.read_text())
    callback(d)
    blob=(json.dumps(d,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
    f.write_bytes(blob)
    index['cases'][0]['sha256']=hashlib.sha256(blob).hexdigest()
    idx_path.write_text(json.dumps(index,sort_keys=True,separators=(',',':'))+'\n')
    return root


def test_independent_review_replay():
    assert review(ROOT,EVIDENCE)['review']=='PASS'


def test_evidence_cold_byte_stability(tmp_path):
    generate(ROOT,tmp_path)
    for p in EVIDENCE.glob('*.json'):
        assert (tmp_path/p.name).read_bytes()==p.read_bytes()
    assert review(ROOT,tmp_path)['review']=='PASS'

@pytest.mark.parametrize('tamper',[
    lambda d: d['no_birth_evidence_submeasure'].__setitem__('positive_evidence_lower_exact','1/10'),
    lambda d: d['no_birth_evidence_submeasure']['factors_exact'].__setitem__('t1_A_active_empty','1/2'),
    lambda d: d.__setitem__('joint_continuous_to_q2_error_certified',True),
    lambda d: d.__setitem__('survivor_beta_inverse_error_certified',True),
    lambda d: d['initial_beta_quantile_nodes'][0].__setitem__('source_beta_quantile_float',0.4),
    lambda d: d['initial_beta_quantile_nodes'][0].__setitem__('lower_bracket','0'),
    lambda d: d.__setitem__('raw_L1_mass_error_required_for_TV_at_most_1pct','1'),
    lambda d: d.__setitem__('source_float_evidence_observed',1.0)
])
def test_rehashed_mathematical_forgery_rejected(tmp_path,tamper):
    new=mutate(tmp_path,'misc',tamper)
    with pytest.raises(ValueError,match='REFUSAL'):
        review(ROOT,new)
