#!/usr/bin/env python3
"""Deterministic source-conditional D24AT certificate generator."""
from pathlib import Path
import argparse,json,sys
from ffbbp.d24at_birth_cell_envelopes import certify,CASES

def stable(data):return (json.dumps(data,indent=2,ensure_ascii=False,sort_keys=True)+'\n').encode('utf-8')

def run(source,out):
 source=Path(source);out=Path(out);out.mkdir(parents=True,exist_ok=True)
 proto=source/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
 for case in CASES:
  data=certify(proto,case,source)
  (out/(case+'.D24AT_CERT.json')).write_bytes(stable(data))
  print(case,data['new_D24AT_count_TV_upper_outward_12dp'])
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--source',required=True);a.add_argument('--out',required=True);args=a.parse_args();run(args.source,args.out)
