"""Run N22 separate Fraction checker, source-ordered first-live weighted means."""
import argparse
from pathlib import Path
from tools.verify_b017_n22_independent import verify,can

def main():
 p=argparse.ArgumentParser();p.add_argument('--root',required=True);p.add_argument('--indexed-archive',required=True);p.add_argument('--certificate',required=True);p.add_argument('--out',required=True);a=p.parse_args()
 doc=verify(a.root,a.indexed_archive,a.certificate)
 Path(a.out).write_bytes(can(doc))
 print(doc['status'],doc['total_path_records'],flush=True)
if __name__=='__main__':main()
