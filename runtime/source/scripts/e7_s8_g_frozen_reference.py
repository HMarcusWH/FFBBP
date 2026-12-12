#!/usr/bin/env python3
"""Recompute locally frozen S8-G research evidence without modifying the release."""
import argparse,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ffbbp.e7_s8_g_source_envelope import certificate,check_pinned_code,PINNED_SOURCE_SHA256
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'evidence/e7_s8_g_source_envelopes'
STAGES=tuple(f'{part}_{name}.json' for name in ('WIDE','NARROW') for part in ('SCENARIO','CERTIFICATE','INDEPENDENT','SOURCE_FLOAT'))

def digest(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return (json.dumps(x,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode()

def verify():
    assert check_pinned_code()
    protocol=json.loads((DATA/'FROZEN_PROTOCOL.json').read_text())
    assert protocol['schema']=='FFBBP_E7_S8_G_LOCALLY_FROZEN_SOURCE_REFERENCE_V1'
    assert protocol['source_definition_sha256']==PINNED_SOURCE_SHA256
    for name in ('WIDE','NARROW'):
        sc=json.loads((DATA/f'SCENARIO_{name}.json').read_text())
        assert canonical(certificate(sc))==(DATA/f'CERTIFICATE_{name}.json').read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            ind=Path(tmp)/'independent.json';src=Path(tmp)/'source.json'
            subprocess.run([sys.executable,str(ROOT/'scripts/verify_e7_s8_g_independent.py'),'--scenario',str(DATA/f'SCENARIO_{name}.json'),'--certificate',str(DATA/f'CERTIFICATE_{name}.json'),'--out',str(ind)],check=True,capture_output=True,text=True)
            subprocess.run([sys.executable,str(ROOT/'scripts/verify_e7_s8_g_source_float.py'),'--scenario',str(DATA/f'SCENARIO_{name}.json'),'--certificate',str(DATA/f'CERTIFICATE_{name}.json'),'--out',str(src)],check=True,capture_output=True,text=True)
            assert ind.read_bytes()==(DATA/f'INDEPENDENT_{name}.json').read_bytes()
            assert src.read_bytes()==(DATA/f'SOURCE_FLOAT_{name}.json').read_bytes()
    for n in STAGES:assert digest((DATA/n).read_bytes())==protocol['stage_sha256'][n],n
    return {'schema':'FFBBP_E7_S8_G_REPLAY_V1','status':'PASS','claim':'SOFT_ONLY',
            'stages_byte_identical':len(STAGES),'independent_full_history_checks':42,
            'original_source_float_checks':42,'physical_truth_authenticated':False}

if __name__=='__main__':
  a=argparse.ArgumentParser();a.add_argument('--stage',choices=['replay'],required=True);a.add_argument('--out')
  args=a.parse_args();r=verify()
  if args.out:Path(args.out).write_bytes(canonical(r))
  print(json.dumps(r,sort_keys=True))
