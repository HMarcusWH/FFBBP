#!/usr/bin/env python3
"""Generate private B017 Build 3G-2 emission-only interval evidence."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ffbbp.b017_build3g2_spatial_emission import generate

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--root',type=Path,default=ROOT)
    ap.add_argument('--output',type=Path,default=ROOT/'evidence/b017_build3g2_stage')
    args=ap.parse_args()
    result=generate(args.root,args.output)
    print(json.dumps({'status':'SOFT_ONLY','schema':result['schema'],
                      'number_of_emission_case_epoch_records':len(result['emission_rows']),
                      'all_signatures_checked':result['complete_emission_signature_support_checked']},sort_keys=True))
