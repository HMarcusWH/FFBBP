"""Private source-conditional k2/s2 D24BT phase-one producer."""
from __future__ import annotations
from argparse import ArgumentParser
import json
from pathlib import Path
import ffbbp
ffbbp.__path__.append(str(Path(__file__).resolve().parents[1]/'ffbbp'))
from ffbbp.d24bt_shared_parameter_vertex import run,CASES

def main():
 p=ArgumentParser();p.add_argument('--source',required=True,type=Path);p.add_argument('--output',required=True,type=Path);p.add_argument('--case',choices=CASES,required=True)
 a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
 for label in (a.case,):
  print('BEGIN_CASE',label,flush=True)
  cert=run(a.source,label,status=lambda c,f0,f1:print('FIELD_PAIR',c,f0,f1,flush=True))
  target=a.output/(label+'.D24BT_PHASE1_CERT.json')
  if target.is_symlink():raise ValueError('symlink output forbidden')
  target.write_text(json.dumps(cert,indent=2,sort_keys=True)+'\n')
  print('SOURCE_CONDITIONAL_RESULT',label,cert['D24BT_source_conditional_count_TV_upper_exact'],flush=True)
if __name__=='__main__':main()
