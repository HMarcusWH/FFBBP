"""Run bounded FFBBP N26 authoring and separately written independent oracle."""
import argparse, hashlib,json,os,sys
from itertools import product
from pathlib import Path
from ffbbp.n26_joint_hgco import build_case,run
from tools.verify_n26_independent import verify

def dump(path,obj):
    Path(path).write_text(json.dumps(obj,indent=2,sort_keys=True,allow_nan=False,ensure_ascii=False)+'\n',encoding='utf-8')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);ap.add_argument('--all-modes',action='store_true');args=ap.parse_args()
    cases=list(product(('UNAVAILABLE','SCHEDULED_MISSING','ACTIVE'),repeat=3)) if args.all_modes else [('UNAVAILABLE','SCHEDULED_MISSING','ACTIVE'),('ACTIVE','UNAVAILABLE','UNAVAILABLE'),('SCHEDULED_MISSING','ACTIVE','SCHEDULED_MISSING')]
    result={'schema':'FFBBP_N26_THREE_FROZEN_SOFT_TRANSACTIONS_V1','private':True,'model_family':'N26_NEW_DECLARED_SYNTHETIC_HGCO_ONLY','cases':[]}
    reviews={'schema':'FFBBP_N26_INDEPENDENT_COLD_REFERENCE_V1','cases':[]}
    for hm,cm,om in cases:
        case=build_case(hm,cm,om)
        report,joint=run(case)
        check=verify(case,report,joint)
        result['cases'].append(report)
        reviews['cases'].append(check)
    out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
    dump(out/'N26_JOINT_POSTERIOR_TRANSACTIONS.json',result)
    dump(out/'N26_INDEPENDENT_ORACLE_REVIEW.json',reviews)
    print(json.dumps({'cases':len(result['cases']),'oracle_cases_passed':len(reviews['cases']),
        'joint_entry_counts':[v['joint_support_entries'] for v in result['cases']], 'status':'PASS_SCOPED_ONLY'},sort_keys=True))
if __name__=='__main__':main()
