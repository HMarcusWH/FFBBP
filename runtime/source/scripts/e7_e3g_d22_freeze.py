"""Deterministic D22 stage/independent/status freeze. Never modify ancestors."""
from pathlib import Path
import argparse, json
from ffbbp.e7_e3g_d22_global_cardinality_bias import certify

def _write(out,data):
 p=Path(out);p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(json.dumps(data,sort_keys=True,indent=2)+'\n')

if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--root',required=True);a.add_argument('--mode',choices=['proof','independent','status'],required=True);a.add_argument('--out',required=True)
 z=a.parse_args();root=Path(z.root)
 if z.mode=='proof':res=certify(root)
 elif z.mode=='status':
  res={'schema':'FFBBP_D22_SCIENTIFIC_STATUS_V1','claim':'SOFT_ONLY','mandatory_abstention':True,
    'terminal_count_q2_global_continuous_W_error_certified_for_one_frozen_marked_record':True,
    'whole_joint_posterior_or_all_test_records_certified':False,
    'field_group_path_actor_attribution_or_deployment_certified':False,
    'full_canonical_dev39_1216_suite_rerun':False,'dev39_modified':False,
    'dev40_promoted':False,'Google_Drive_master_index_updated':False}
 else:
  from scripts.e7_e3g_d22_independent_fraction import check
  res=check(root,root/'evidence/e7_e3g_d22_research/D22_GLOBAL_CARDINALITY_Q2_CERTIFICATE.json')
 _write(z.out,res)
 print(z.mode,'PASS',z.out)
