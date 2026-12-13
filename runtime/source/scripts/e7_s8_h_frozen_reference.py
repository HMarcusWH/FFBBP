#!/usr/bin/env python3
"""Reproduce S8-H source-locked synthetic mathematical evidence byte-for-byte.

Local hashes are REPLAY INTEGRITY, never third-party preregistration or physical
source authentication. No external sensor records are used.
"""
from __future__ import annotations
import argparse,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ffbbp.e7_s8_h_temporal_envelope import certificate,check_pinned_code
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'evidence/e7_s8_h_temporal'
NAMES=('SHARED_T2','SHARED_T4','EPOCHWISE_T4','CALONLY_T4')

def canonical(x):return (json.dumps(x,indent=2,sort_keys=True,ensure_ascii=False)+'\n').encode()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def verify():
    check_pinned_code()
    locked=json.loads((DATA/'FROZEN_PROTOCOL.json').read_text())
    assert locked['schema']=='FFBBP_E7_S8_H_LOCALLY_FROZEN_REFERENCE_V1'
    for path,digest in locked['source_hashes'].items():
        assert sha(ROOT/path)==digest,'source changed: '+path
    count=0
    for name in NAMES:
        scenario=DATA/f'SCENARIO_{name}.json'
        cert=DATA/f'CERTIFICATE_{name}.json'
        assert canonical(certificate(json.loads(scenario.read_text())))==cert.read_bytes()
        count+=1
        with tempfile.TemporaryDirectory() as td:
            for label,script in (('INDEPENDENT','verify_e7_s8_h_independent.py'),('SOURCE_FLOAT','verify_e7_s8_h_source_float.py')):
                out=Path(td)/(label+'.json')
                result=subprocess.run([sys.executable,str(ROOT/'scripts'/script),'--scenario',str(scenario),'--certificate',str(cert),'--out',str(out)],
                                      capture_output=True,text=True)
                assert result.returncode==0,(name,label,result.stdout,result.stderr)
                assert out.read_bytes()==(DATA/f'{label}_{name}.json').read_bytes(),(name,label)
                count+=1
    for name,digest in locked['evidence_hashes'].items():
        assert sha(DATA/name)==digest,'reference changed: '+name
    return {'schema':'FFBBP_E7_S8_H_FROZEN_LOCAL_REPLAY_V1','claim':'SOFT_ONLY','status':'PASS',
            'byte_identical_rederived_outputs':count,'all_stage_files_matched':len(locked['evidence_hashes']),
            'high_precision_family_evidence_containments':4*21,
            'source_float_cases':4*3,
            'independent_physical_truth':False,'external_preregistration':False,
            'field_decision':'ABSTAIN'}

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--stage',choices=('replay',),required=True);a.add_argument('--out');opt=a.parse_args()
    result=verify()
    if opt.out:Path(opt.out).write_bytes(canonical(result))
    print(json.dumps(result,sort_keys=True))
