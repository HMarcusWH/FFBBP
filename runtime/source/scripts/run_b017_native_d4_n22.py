"""Generate N22 from original N21 source, one sealed factor archive, no edited parent."""
from pathlib import Path
import argparse
from ffbbp.b017_native_d4_n22 import make,canonical

def main():
 a=argparse.ArgumentParser();a.add_argument('--root',required=True);a.add_argument('--indexed-archive',required=True);a.add_argument('--out',required=True);opts=a.parse_args()
 out=canonical(make(Path(opts.root),Path(opts.indexed_archive)))
 Path(opts.out).write_bytes(out)
 print('N22 original first-live W source-bound certificate',Path(opts.out),'bytes',len(out),flush=True)
if __name__=='__main__':main()
