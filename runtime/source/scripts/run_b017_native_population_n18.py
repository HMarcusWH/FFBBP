"""Source-pinned N18 Gibbs population finite-q2 certificate generator."""
import argparse
from pathlib import Path
from ffbbp.b017_native_population_n18 import produce,canonical
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,required=True);ap.add_argument('--out',type=Path,required=True)
 args=ap.parse_args();args.out.parent.mkdir(parents=True,exist_ok=True)
 args.out.write_bytes(canonical(produce(args.root)))
 print(args.out)
