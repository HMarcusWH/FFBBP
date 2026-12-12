#!/usr/bin/env python3
"""Standalone D24AT independent reviewer; no producer imports."""
from pathlib import Path
import argparse,json
from tools.verify_d24at_independent import review,CASES

def stable(data):return (json.dumps(data,indent=2,ensure_ascii=False,sort_keys=True)+'\n').encode('utf-8')

def run(source,certificate_dir,out):
 source=Path(source);certificate_dir=Path(certificate_dir);out=Path(out);out.mkdir(parents=True,exist_ok=True)
 protocol=source/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
 for case in CASES:
  p=certificate_dir/(case+'.D24AT_CERT.json')
  c=json.loads(p.read_bytes())
  report=review(c,protocol,source)
  (out/(case+'.INDEPENDENT_REVIEW.json')).write_bytes(stable(report))
  print(case,report['decision'])
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--source',required=True);a.add_argument('--certificates',required=True);a.add_argument('--out',required=True);args=a.parse_args();run(args.source,args.certificates,args.out)
