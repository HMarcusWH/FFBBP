"""Regenerate N16 source-only certificate from a verified frozen source tree.

Usage: PYTHONPATH=. python -B scripts/run_b017_native_beta_n16.py --root . --out /tmp/n16_cert.json
"""
import argparse,hashlib,json
from pathlib import Path
from ffbbp.b017_native_beta_n16 import produce,canonical
from tools.verify_b017_n16_independent import review

def main():
 ap=argparse.ArgumentParser()
 ap.add_argument('--root',type=Path,required=True)
 ap.add_argument('--out',type=Path,required=True)
 args=ap.parse_args()
 args.out.parent.mkdir(parents=True,exist_ok=True)
 payload=canonical(produce(args.root))
 args.out.write_bytes(payload)
 r=review(args.root,args.out)
 print(json.dumps({'source_model_locked':True,'certificate':str(args.out),'sha256':hashlib.sha256(payload).hexdigest(),
  'independent_review':r['result'],'scalar_inverse_nodes':20,'global_numeric_error_certified':False,
  'claim':'SOFT_ONLY'},sort_keys=True))
if __name__=='__main__':main()
