"""Issue frozen, conditional R8.3 scalar enclosures; never promote model release."""
import argparse,hashlib,json
from pathlib import Path
from ffbbp_research_reference import p1p2_r83_interval_count as I

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--fixture',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--mesh',type=int,default=16384)
    args=p.parse_args()
    data=args.fixture.read_bytes(); manifest=json.loads(data)
    if manifest.get('schema')!='FFBBP_R83_CERTIFIED_SCALAR_INPUT_FIXTURES_V1':raise SystemExit('REFUSE_UNFROZEN_FIXTURE_SCHEMA')
    out={'schema':'FFBBP_R83_FROZEN_CONDITIONAL_INTERVAL_RECEIPTS_V1',
         'input_sha256':hashlib.sha256(data).hexdigest(),
         'source_parent_sha256':manifest['parent_r80_whole_sha256'],
         'qualification':'CONDITIONAL_SCALAR_ONLY',
         'release':'DENY_FULL_RELEASE','certificates':[]}
    for z in manifest['fixtures']:
        n=32768 if z['params']['count']>=5 else args.mesh
        cert=I.integrate(**z['params'],N=n,max_normalized_width=0.00001)
        out['certificates'].append({'fixture_id':z['fixture_id'],'source_case_sha256':z['source_case_sha256'],
          'component_id':z['selected_component_id'],'component_sha256':z['selected_component_sha256'],'certificate':cert})
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(out,sort_keys=True,separators=(',',':'),ensure_ascii=False)+'\n')
    print('PASS_R83_CONDITIONAL_SCALAR_INTERVAL_ONLY',len(out['certificates']))
if __name__=='__main__':main()
