#!/usr/bin/env python3
"""S7 Phase A standalone deterministic scientific witness; no external CONFIRM."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ffbbp.e7_s7_report import run_phase_a

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',required=True)
    a=p.parse_args()
    r=run_phase_a()
    path=Path(a.out);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(r,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'status':'PASS','math_scope':'TOY_EXACT_RATIONAL_AND_S5_SOURCE_ALIAS',
                      'alias':r['alias_pinned']['status'],
                      'all_horizon_toy':r['restricted_Y_all_horizon_observational_equality']['status'],
                      'with_independent_Z':r['enriched_YZ_exact_distinct']['status'],
                      'independent_history_tests':len(r['independent_history_checks']),
                      'new_scientific_CONFIRM':'NOT_RUN'},sort_keys=True))
    return 0
if __name__=='__main__':sys.exit(main())
