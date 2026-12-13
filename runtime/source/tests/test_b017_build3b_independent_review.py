"""Tamper-sensitive independent review, including recomputed hashes."""
from __future__ import annotations
from pathlib import Path
import importlib.util,json,hashlib,shutil
import pytest

ROOT=Path(__file__).resolve().parents[1]
EVIDENCE=ROOT/'evidence/b017_build3b_stage'
SPEC=importlib.util.spec_from_file_location('fresh_dev42_independent_reviewer',ROOT/'scripts/review_b017_build3b_survivors.py')
assert SPEC and SPEC.loader
reviewer=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(reviewer)

def test_independent_reviewer_pass():
    output=reviewer.review(ROOT,EVIDENCE)
    assert output['status']=='PASS'
    assert output['survivor_scalar_checks']==32
    assert output['complete_integrands'] is False
    assert output['continuous_beta_TV'] is False

@pytest.mark.parametrize('mutant',[
    'promote_index','promote_case','distort_source_quantile','distort_beta_shape',
    'forged_CDF_underbound','remove_node','alter_parent','wrong_protocol'])
def test_independent_reviewer_rejects_rehashed_forgery(tmp_path,mutant):
    evidence=tmp_path/'evidence'
    shutil.copytree(EVIDENCE,evidence)
    idxfile=evidence/'BUILD3B_EVIDENCE_INDEX.json'
    idx=json.loads(idxfile.read_text())
    record=idx['cases'][0]
    certfile=evidence/record['filename']
    cert=json.loads(certfile.read_text())
    if mutant=='promote_index':
        idx['full_joint_posterior_TV_certified']=True
    elif mutant=='promote_case':
        cert['continuous_beta_quadrature_error_certified']=True
    elif mutant=='distort_source_quantile':
        cert['survivor_node_certificates'][0]['source_survivor_value']+=1e-8
    elif mutant=='distort_beta_shape':
        cert['survivor_node_certificates'][0]['alpha_lower']='4'
    elif mutant=='forged_CDF_underbound':
        cert['survivor_node_certificates'][0]['CDF_at_lower_upper_outward']='1/100'
    elif mutant=='remove_node':
        cert['survivor_node_certificates']=cert['survivor_node_certificates'][:-1]
    elif mutant=='alter_parent':
        cert['survivor_node_certificates'][0]['source_parent_pair'][0]+=1e-6
    elif mutant=='wrong_protocol':
        cert['protocol_sha256']='0'*64
    if mutant!='promote_index':
        new=(json.dumps(cert,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
        certfile.write_bytes(new)
        idx['cases'][0]['sha256']=hashlib.sha256(new).hexdigest()
    idxfile.write_text(json.dumps(idx,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n')
    with pytest.raises(ValueError,match='BUILD3B_INDEPENDENT_REFUSAL'):
        reviewer.review(ROOT,evidence)
