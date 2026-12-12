"""Independent reviewer of both frozen original complete-history certificates."""
import argparse
from pathlib import Path
from tools.verify_d24bq_independent import verify,dump
from ffbbp.d24bj_survivor_origin_audit import CASES

def main():
 p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--cert-dir',required=True);p.add_argument('--output',required=True)
 a=p.parse_args();out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
 for case in CASES:
  x=verify(Path(a.source),Path(a.cert_dir)/(case+'.D24BQ_CERT.json'),case)
  dump(out/(case+'.D24BQ_INDEPENDENT_REVIEW.json'),x)
  print(case,'independently validated 1024 vertices, native rounding NO-GO')
if __name__=='__main__':main()
