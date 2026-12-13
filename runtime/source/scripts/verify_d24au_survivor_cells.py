#!/usr/bin/env python3
"""Source SHA and independent reviewer on emitted D24AU certificates."""
from pathlib import Path
import json,argparse
from ffbbp.d24au_survivor_beta_cells import CASES
from tools.verify_d24au_independent import review

def run(src,certdir):
 src=Path(src);certdir=Path(certdir)
 p=src/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
 for case in CASES:
  c=json.loads((certdir/(case+'.D24AU_CERT.json')).read_text())
  saved=json.loads((certdir/(case+'.INDEPENDENT_REVIEW.json')).read_text())
  computed=review(c,p,src)
  if computed!=saved:raise ValueError('independent review byte semantics mismatch '+case)
  print(case,computed['decision'],'count TV',computed['new_W_free_count_TV_upper_exact'][:55])
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('--source',type=Path,default=Path(__file__).resolve().parents[1])
 p.add_argument('--certdir',type=Path,required=True)
 a=p.parse_args();run(a.source,a.certdir)
