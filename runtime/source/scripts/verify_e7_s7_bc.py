#!/usr/bin/env python3
"""Source-pinned S7 B/C bounded nonalias study. No simulation or new CONFIRM."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ffbbp.e7_s7_bc_report import run_s7_bc

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',required=True)
    p.add_argument('--terms',type=int,default=30)
    args=p.parse_args()
    r=run_s7_bc(terms=args.terms)
    output=Path(args.out);output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(r,sort_keys=True,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':'S7_BC_PASS','scope':'S5_IDEAL_REAL_FIVE_MARK_ONE_EPOCH_ONLY',
                      'models_checked':r['normalization']['families'],
                      'fixed_mask_checks':r['normalization']['checks'],
                      'source_parity_comparisons':r['independent_binary64_source_parity_diagnostic']['comparisons'],
                      'claim':'SOFT_ONLY'},sort_keys=True))
if __name__=='__main__':main()
