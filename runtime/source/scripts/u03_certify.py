#!/usr/bin/env python3
"""Generate direct upstream and downstream R8.0 numerical enclosures."""
import argparse,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ffbbp_research_reference.u03_certify import certify
from ffbbp_research_reference.u03_review import review

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--case',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--review',action='store_true')
    a=p.parse_args();c=json.loads(a.case.read_text());r=certify(c)
    a.out.write_text(json.dumps(r,indent=2,allow_nan=False)+'\n')
    if a.review:a.out.with_suffix('.review.json').write_text(json.dumps(review(c,r),indent=2)+'\n')
    print(json.dumps({'component_count':r['component_count'],'max_output_width':r['max_output_width'],'programme_release':'DENY_FULL_RELEASE'}))
if __name__=='__main__':
    try:main()
    except ValueError as e:print(json.dumps({'refusal':str(e),'programme_release':'DENY_FULL_RELEASE'}));sys.exit(2)
