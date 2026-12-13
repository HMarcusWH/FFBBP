"""Regenerate source-custody locked C06/C08 Phase5 certificates and reviews."""
from __future__ import annotations
from argparse import ArgumentParser
from pathlib import Path
from ffbbp.d24bt_phase5_witnesses import canonical,generate
from tools.verify_d24bt_phase5_independent import inspect
CASES=('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025')

def main():
 p=ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 for case in CASES:
  cert=generate(a.root,case)
  review=inspect(a.root,case,cert)
  if review['status']!='PASS_SCOPED_ONLY':raise ValueError('mathematical review refused')
  (a.out/f'{case}.D24BT_PHASE5_CERT.json').write_bytes(canonical(cert))
  (a.out/f'{case}.D24BT_PHASE5_INDEPENDENT_REVIEW.json').write_bytes(canonical(review))
  print(case,'10 all-W Janossy structural boxes; 8 spatial structural boxes; independent PASS_SCOPED_ONLY')
if __name__=='__main__':main()
