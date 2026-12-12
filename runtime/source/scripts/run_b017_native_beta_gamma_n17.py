"""Create N17 exact-dyadic / directed-MPFR scoped certificate."""
from pathlib import Path
import argparse
from ffbbp.b017_native_beta_gamma_n17 import produce,canonical
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
a=p.parse_args();d=produce(a.root);a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_bytes(canonical(d));print('N17 PASS_SCOPED_ONLY',len(d['rows_beta']),len(d['rows_poisson']))
