"""Regenerate both frozen D24BH source-factor subgraph certificates."""
import argparse,json
from pathlib import Path
from ffbbp.d24bh_zero_birth_factor_audit import audit_case,CASES

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,required=True);ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    for case in CASES:
        ans=audit_case(args.source,case)
        (args.output/(case+'.D24BH_CERT.json')).write_text(json.dumps(ans,sort_keys=True,indent=2)+'\n')
        from fractions import Fraction as Q
        print(case, 'old', float(Q(ans['count_TV_previous_upper_exact'])),'new',float(Q(ans['count_TV_new_upper_exact'])))
if __name__=='__main__':main()
