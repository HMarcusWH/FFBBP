"""N20 emit independently reproducible scoped emission numeric evidence."""
from __future__ import annotations
import argparse,hashlib
from pathlib import Path
from ffbbp.b017_native_emission_n20 import produce,canonical
from tools.verify_b017_n20_independent import review

def main():
 parser=argparse.ArgumentParser()
 parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
 parser.add_argument('--out',type=Path,required=True)
 parser.add_argument('--review-out',type=Path,required=True)
 ns=parser.parse_args()
 if ns.out.resolve()==ns.review_out.resolve():parser.error('distinct evidence files required')
 cert=canonical(produce(ns.root))
 ns.out.parent.mkdir(parents=True,exist_ok=True)
 ns.out.write_bytes(cert)
 ref=canonical(review(ns.root,ns.out))
 ns.review_out.parent.mkdir(parents=True,exist_ok=True)
 ns.review_out.write_bytes(ref)
 print('PASS_SCOPED_ONLY',hashlib.sha256(cert).hexdigest(),hashlib.sha256(ref).hexdigest())

if __name__=='__main__':main()
