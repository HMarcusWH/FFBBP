"""Reproducibly issue the frozen N23 exact-rational source-conditional certificate."""
from __future__ import annotations
import argparse
from pathlib import Path
from ffbbp.b017_n23_issued_ideal import canonical,produce

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--root',required=True);ap.add_argument('--out',required=True)
 a=ap.parse_args();d=produce(a.root);o=Path(a.out);o.parent.mkdir(exist_ok=True,parents=True);o.write_bytes(canonical(d))
 print('N23 PASS_SCOPED_ONLY; two finite-q2 cases; bytes',o.stat().st_size)
if __name__=='__main__':main()
