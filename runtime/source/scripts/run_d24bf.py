"""Deterministic source-conditional D24BF witness; no public/operational claims."""
from __future__ import annotations
import argparse,hashlib,json
from pathlib import Path
from ffbbp.d24bf_count2_late_sixteenth import certify,PARENT_CERT_SHA256

CASES=tuple(PARENT_CERT_SHA256)

def canonical(obj):return (json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(',',':'))+'\n').encode()

def run(root:Path,out:Path):
    root=Path(root);out=Path(out)
    if out.is_symlink():raise ValueError('symlink output directory')
    out.mkdir(parents=True,exist_ok=True)
    if out.resolve()==root.resolve():raise ValueError('cannot write into source root')
    results={}
    for case in CASES:
        doc=certify(root,case)
        data=canonical(doc)
        fn=case+'.D24BF_CERT.json'
        (out/fn).write_bytes(data)
        results[case]={'case_id':case,'source_cert_sha256':hashlib.sha256(data).hexdigest(),
          'previous_tv_upper_exact':doc['count_TV_previous_upper_exact'],
          'new_tv_upper_exact':doc['count_TV_new_upper_exact'],
          'active_count':doc['active_count'],'active_endpoint':doc['active_endpoint']}
    summary={'schema':'FFBBP_D24BF_SCOPED_GENERATION_SUMMARY_V1',
      'claim':'SOFT_ONLY','classification':'PRIVATE',
      'cases':results,'original_B001_B068_new_full_acceptances':0,
      'full_source_instruction_exact_real_audited':False,
      'real_world_operational_permission':False,
      'full_continuous_W_TV_accuracy_proved':False,'github_or_lean_used':False}
    (out/'D24BF_SCOPED_SUMMARY.json').write_bytes(canonical(summary))
    return summary

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();print(json.dumps(run(a.source,a.output),indent=2))
