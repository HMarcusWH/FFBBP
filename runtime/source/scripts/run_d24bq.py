"""D24BQ source-conditional complete observed history producer; exact-real scope only."""
import argparse
from pathlib import Path
from ffbbp.d24bq_controlled_whole_history import certify,dump
from ffbbp.d24bj_survivor_origin_audit import CASES

def main():
 p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--output',required=True)
 a=p.parse_args();out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
 for case in CASES:
  x=certify(Path(a.source),case);dump(out/(case+'.D24BQ_CERT.json'),x)
  print(case,'W-free source conditional terminal-count TV upper',round(float(__import__('fractions').Fraction(x['new_count_TV_upper_exact'])),15))
if __name__=='__main__':main()
