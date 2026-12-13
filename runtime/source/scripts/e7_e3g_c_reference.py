#!/usr/bin/env python3
"""Locally source-hash-frozen five-case E7/E3G-C mathematical references.
Not independently registered, trusted timestamped, or physically calibrated.
"""
from __future__ import annotations
import argparse,hashlib,json,sys
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R));sys.path.insert(0,str(R/'scripts'))
from ffbbp.e7_e3g_c_count_error import from_scenario,from_janossy_scenario
from verify_e7_e3g_c_independent import verify
from verify_e7_e3g_c_janossy import verify as verify_janossy
D=R/'evidence/e7_e3g_c_count_bounds'
NAMES=('TWO_Q1','TWO_Q2','TWO_Q3','ONE_Q3','TWO_Q2_UNSCHEDULED',
       'JANOSSY_TWO_Q1','JANOSSY_TWO_Q2','JANOSSY_TWO_Q3')
FILE_TYPES=('SCENARIO','REPORT','INDEPENDENT')
FILES=tuple(f'{prefix}_{name}.json' for name in NAMES for prefix in FILE_TYPES)
SOURCE=('ffbbp/gaussian_group_bridge.py','ffbbp/e7_e3g_population_quadrature.py',
 'ffbbp/e7_e3g_c_count_error.py','scripts/verify_e7_e3g_c_independent.py',
 'scripts/e7_e3g_c_reference.py','scripts/verify_e7_e3g_c_janossy.py')

def encode(obj):return (json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode('utf-8')
def hashbytes(b):return hashlib.sha256(b).hexdigest()
def load_frozen_scenarios():
 two=json.loads((R/'evidence/e7_e3g_b_population/SCENARIO_INTERACTING_T2.json').read_text())
 one=json.loads((R/'evidence/e7_e3g_b_population/SCENARIO_SINGLE_T2.json').read_text())
 result={}
 for name in NAMES:
  src=one if name=='ONE_Q3' else two
  q=3 if name.endswith('Q3') else 2 if 'Q2' in name else 1
  if name.startswith('JANOSSY_'):
   # A measured Gaussian mark plus an independently scheduled missing source.
   # Input copies a fixed synthetic parent epoch; no generated world truth.
   epoch=json.loads(json.dumps(src['epochs'][0]))
   epoch['epoch']['opportunities'][1]['marks']=[[0.15]]
   result[name]={'schema':'FFBBP_E7_E3G_C_T1_JANOSSY_QUANTIZATION_INPUT_V1',
     'claim':'SOFT_ONLY','model':src['model'],'profile':src['profile'],
     'quadrature_order':q,'epoch':epoch}
   continue
  active=not name.endswith('UNSCHEDULED')
  result[name]={'schema':'FFBBP_E7_E3G_C_T1_COARSENED_COUNT_QUANTIZATION_V1',
   'claim':'SOFT_ONLY','model':src['model'],'profile':src['profile'],
   'quadrature_order':q,'sensor_schedule':{'A':'SCHEDULED' if active else 'UNAVAILABLE',
                                         'B':'SCHEDULED' if active else 'UNAVAILABLE'}}
 return result

def produce():
 outputs={}
 for name,d in load_frozen_scenarios().items():
  if name.startswith('JANOSSY_'):
   result=from_janossy_scenario(d);alt=verify_janossy(d,result)
  else:
   result=from_scenario(d);alt=verify(d,result)
  outputs[f'SCENARIO_{name}.json']=encode(d)
  outputs[f'REPORT_{name}.json']=encode(result)
  outputs[f'INDEPENDENT_{name}.json']=encode(alt)
 return outputs

def freeze():
 D.mkdir(parents=True,exist_ok=True)
 outputs=produce()
 for file,b in outputs.items():(D/file).write_bytes(b)
 ledger={'schema':'FFBBP_E7_E3G_C_LOCAL_PROOF_AND_NUMERICAL_FREEZE_V1','claim':'SOFT_ONLY',
  'cases':len(NAMES),'stage_files':len(outputs),'source_authenticity_externally_established':False,
  'continuous_mark_or_T2_G_integral_error_certified':False,
  'source_sha256':{n:hashbytes((R/n).read_bytes()) for n in SOURCE},
  'stage_sha256':{n:hashbytes(x) for n,x in outputs.items()},
  'fixed_ancestry':{'parent_version':'2.0.0.post2.dev38','parent_sha256':'0638265142b53cfbf77afa94aaa54eb4697d9dfb1f931a4ef36876e71b1a908d'}}
 (D/'FROZEN_PROTOCOL.json').write_bytes(encode(ledger))
 print('FREEZE',len(outputs),'local stages',len(ledger['source_sha256']),'source hashes')

def replay():
 ledger=json.loads((D/'FROZEN_PROTOCOL.json').read_text())
 assert ledger['schema']=='FFBBP_E7_E3G_C_LOCAL_PROOF_AND_NUMERICAL_FREEZE_V1'
 for name,sha in ledger['source_sha256'].items():
  assert hashbytes((R/name).read_bytes())==sha,name
 outputs=produce()
 assert set(outputs)==set(ledger['stage_sha256'])
 for name,b in outputs.items():
  assert (D/name).read_bytes()==b,name
  assert hashbytes(b)==ledger['stage_sha256'][name],name
 print('PASS',len(outputs),'byte-identical stages and source identities; SOFT_ONLY; NO PHYSICAL QUALIFICATION')

if __name__=='__main__':
 pa=argparse.ArgumentParser();pa.add_argument('--stage',choices=['freeze','replay'],required=True)
 a=pa.parse_args();(freeze if a.stage=='freeze' else replay)()
