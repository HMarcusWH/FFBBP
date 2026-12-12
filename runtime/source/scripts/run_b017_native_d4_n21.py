"""Execute unchanged original D4 for both frozen C06/C08 cases; stable byte record.

Takes source root through PYTHONPATH; writes no source files, preserving all
historical releases. The original D4, rather than a copied implementation,
performs the nested per-parent math.fsum and binary64 divisions.
"""
from __future__ import annotations
import argparse,hashlib,json,platform,sys,time
from pathlib import Path
from ffbbp.b017_build3_source_bounds import admitted_case
from ffbbp.e7_e3g_d4_two_epoch_reference import stream_joint_T2
from ffbbp.common import Refusal

CASE_IDS=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')
SOURCE_SHA='5452c34166ef6102c51886826ec8342758412e6dbca59c069b281d0902bd9b19'
SCHEMA='FFBBP_B017_N21_ORIGINAL_UNCHANGED_D4_FLOAT_REPLAY_V1'
def serialize(o):return (json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode()

def native_run(root):
 root=Path(root)
 source=root/'ffbbp/e7_e3g_d4_two_epoch_reference.py'
 if hashlib.sha256(source.read_bytes()).hexdigest()!=SOURCE_SHA:raise Refusal('N21 D4 original source hash changed')
 record={'schema':SCHEMA,'source_sha256':SOURCE_SHA,'python':sys.version,'platform':platform.platform(),'cases':{}}
 for name in CASE_IDS:
  _,m,p,epochs=admitted_case(root/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json',name)
  start=time.perf_counter();ans=stream_joint_T2(m,epochs,p,q=2)
  record['cases'][name]={
   'native':ans,
   'float_hex':{k:v.hex() for k,v in ans.items() if type(v) is float},
   'W_hex':[w.hex() for w in ans['posterior_W_first_live_means_binary64']]}
  print(name,'source arcs',ans['full_transition_arcs'],'density',ans['joint_T2_event_density_binary64'].hex(),'seconds',round(time.perf_counter()-start,3),flush=True)
 return record

if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--root',required=True);ap.add_argument('--out',required=True);a=ap.parse_args()
 out=Path(a.out)
 if out.exists():raise SystemExit('Refusal: output exists; preserve frozen source/output')
 r=native_run(a.root)
 out.parent.mkdir(parents=True,exist_ok=True)
 out.write_bytes(serialize(r));print('N21_ORIGINAL_SOURCE_EXECUTION_COMPLETE',flush=True)
