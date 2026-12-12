"""Bounded R8.4 conditional origin-mixture interval demonstration, no release."""
from __future__ import annotations
import argparse,hashlib,json,sys
from pathlib import Path
from ffbbp_research_reference import p1p2_r84_mixture_bounds as I

def main():
 p=argparse.ArgumentParser()
 p.add_argument('--input',required=True,type=Path)
 p.add_argument('--output',required=True,type=Path)
 p.add_argument('--max-width',type=float,default=.001)
 a=p.parse_args()
 raw=a.input.read_bytes();data=json.loads(raw)
 r=I.propagate(data,maximum_width=a.max_width)
 r['assumed_upstream_fixture_sha256']=hashlib.sha256(raw).hexdigest()
 r['verification_instructions']='THIS IS A CONDITIONAL DOWNSTREAM PROPAGATION; NO UPSTREAM MATRIX OR MASS ENCLOSURES HAVE BEEN INDEPENDENTLY PROVEN.'
 a.output.parent.mkdir(parents=True,exist_ok=True)
 a.output.write_text(json.dumps(r,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n')
 print('PASS_SCOPED_R84_CONDITIONAL_MIXTURE_PROPAGATION_ONLY',r['component_count'],'components',r['max_output_width'])

if __name__=='__main__':
 try:main()
 except Exception as ex:
  print('DENY_R84_UNSUPPORTED_BOUND:'+str(ex),file=sys.stderr)
  sys.exit(2)
