#!/usr/bin/env python3
"""Deterministic Phase D mathematical reference; no study-oracle inputs."""
import json,sys,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ffbbp.e7_s7_d_report import run_s7_d

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--out',required=True)
    args=parser.parse_args()
    data=run_s7_d();p=Path(args.out);p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(data,sort_keys=True,indent=2)+'\n')
    print(json.dumps({'status':'S7_D_PASS','horizon_count':len(data['horizons']),
                      'new_source_checks':data['source_binary64_and_separate_history_diagnostic']['binary64_source_comparisons'],
                      'independent_history_checks':data['source_binary64_and_separate_history_diagnostic']['independent_complete_history_checks'],
                      'claim':'SOFT_ONLY'},sort_keys=True))
if __name__=='__main__':main()
