"""Regenerate sealed C06/C08 structural factor witnesses without native accuracy promotion."""
from __future__ import annotations
from pathlib import Path
from argparse import ArgumentParser
import json
from ffbbp.d24bt_phase6_structural_catalog import produce,canonical,CASES
from tools.verify_d24bt_phase6_independent import inspect

def run(root:Path,out:Path):
 out.mkdir(parents=True,exist_ok=True)
 ledger={}
 for case in CASES:
  c=produce(root,case,subdivision_level=1)
  r=inspect(root,case,c)
  if r['status']!='PASS_SCOPED_ONLY':raise RuntimeError('mathematical review incomplete')
  (out/f'{case}.D24BT_PHASE6_CERT.json').write_bytes(canonical(c))
  (out/f'{case}.D24BT_PHASE6_INDEPENDENT_REVIEW.json').write_bytes(canonical(r))
  ledger[case]={'t0_structures':c['t0_positive_structural_states'],
          't01_paths':c['t01_positive_discrete_structural_paths'],
          'factor_Janossy_signatures':c['factor_Janossy_signatures'],
          'factor_spatial_signatures':c['factor_spatial_signatures'],
          'review':r['status'], 'all_W_subboxes_selected_N2':c['one_selected_N2_dyadic_subboxes']}
 (out/'D24BT_PHASE6_SCOPED_SUMMARY.json').write_bytes(canonical({
   'schema':'FFBBP_D24BT_PHASE6_SCOPED_SUMMARY_V1',
   'classification':'PRIVATE','claim':'SOFT_ONLY',
   'frozen_full_native_gate':'NUMERIC_INCONCLUSIVE',
   'complete_original_B001_B068_new_acceptances':0,
   'no_native_libm_SciPy_or_complete_history_certification':True,
   'cases':ledger}))
 return ledger

if __name__=='__main__':
 p=ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 a=p.parse_args();print(json.dumps(run(a.root,a.out),sort_keys=True,indent=2))
