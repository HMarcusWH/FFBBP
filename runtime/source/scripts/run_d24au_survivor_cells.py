#!/usr/bin/env python3
"""D24AU: deterministic two-case source-conditional certificate producer."""
from pathlib import Path
import argparse,json,hashlib
from ffbbp.d24au_survivor_beta_cells import certify,CASES

def write(path,obj):
 path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
 data=(json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode('utf-8')
 path.write_bytes(data)
 return hashlib.sha256(data).hexdigest()

def run(src,output):
 src=Path(src);output=Path(output)
 proto=src/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
 from tools.verify_d24au_independent import review
 for name in CASES:
  c=certify(proto,name,src)
  h=write(output/(name+'.D24AU_CERT.json'),c)
  r=review(c,proto,src)
  k=write(output/(name+'.INDEPENDENT_REVIEW.json'),r)
  print(name,'certificate SHA256',h,'review SHA256',k,'TV',c['D24AU_TV_outward_12dp'])

if __name__=='__main__':
 parser=argparse.ArgumentParser()
 parser.add_argument('--source',type=Path,default=Path(__file__).resolve().parents[1])
 parser.add_argument('--output',type=Path,required=True)
 args=parser.parse_args();run(args.source,args.output)
