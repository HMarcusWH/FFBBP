"""Source-separated N29 variable observation integration benchmark.

`generate` writes protected truth to a separate artifact; `infer` loads only
OBSERVATIONS_ONLY. `review` independently reconstructs the 100-state oracle.
This is synthetic software/math compatibility, not causal power confirmation.
"""
from __future__ import annotations
import argparse,hashlib,json
from pathlib import Path

def jd(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)+'\n'
def digest(b):return hashlib.sha256(b).hexdigest()

def main():
 p=argparse.ArgumentParser();p.add_argument('--stage',choices=['generate','infer','review'],required=True)
 p.add_argument('--protocol',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
 args=p.parse_args();root=Path(__file__).resolve().parent.parent
 protocol=json.loads(args.protocol.read_text())
 for fname,expected in protocol['source_sha256'].items():
    if digest((root/fname).read_bytes())!=expected:raise RuntimeError('frozen source changed '+fname)
 assert protocol['schema']=='FFBBP_N29_FROZEN_VARIABLE_INTEGRATION_PROTOCOL_V1'
 args.out.mkdir(exist_ok=True,parents=True)
 if args.stage=='generate':
    from ffbbp_research_reference.n29_independent_generator import generate
    cases=[];truth=[]
    for row in protocol['cases']:
        c,t=generate(row['index'],row['seed']);cases.append(c);truth.append(t)
    (args.out/'N29_OBSERVATIONS_ONLY.json').write_text(jd({'schema':'FFBBP_N29_SYNTHETIC_OBSERVATIONS_ONLY_V1','cases':cases}))
    (args.out/'N29_EVALUATOR_ONLY_TRUTH.json').write_text(jd({'schema':'FFBBP_N29_EVALUATOR_ONLY_TRUTH_BANK_V1','roles':['EVALUATOR_ONLY'],'cases':truth}))
 elif args.stage=='infer':
    from ffbbp.n29_variable_hgco import run
    cases=json.loads((args.out/'N29_OBSERVATIONS_ONLY.json').read_text())['cases']
    assert len(cases)==len(protocol['cases'])
    reports=[]
    for c in cases:
        r,j=run(c)
        reports.append(r)
    (args.out/'N29_BLINDED_JOINT_REPORTS.json').write_text(jd({'schema':'FFBBP_N29_BLINDED_JOINT_REPORTS_V1','model':protocol['model_id'],'cases':reports,
         'evaluator_truth_not_loaded_by_inference':True,'claim':'SOFT_ONLY'}))
 elif args.stage=='review':
    from ffbbp.n29_variable_hgco import run
    from ffbbp_research_reference.n29_independent_variable_oracle import review
    cases=json.loads((args.out/'N29_OBSERVATIONS_ONLY.json').read_text())['cases']
    reports=json.loads((args.out/'N29_BLINDED_JOINT_REPORTS.json').read_text())['cases']
    reviews=[]
    for c,r in zip(cases,reports):
        generated,joint=run(c)
        assert generated==r
        reviews.append(review(c,r,joint))
    assert len(reviews)==len(protocol['cases'])
    report={'schema':'FFBBP_N29_INDEPENDENT_COMPLETE_JOINT_CHALLENGE_V1','model_id':protocol['model_id'],
       'protocol_sha256':digest(args.protocol.read_bytes()),
       'case_count':len(reviews),'joint_entries_checked':sum(x['full_joint_entries'] for x in reviews),
       'maximum_full_joint_abs_difference':max(x['max_joint_coordinate_abs_difference'] for x in reviews),
       'maximum_evidence_abs_difference':max(x['evidence_abs_difference'] for x in reviews),
       'maximum_operator_covariance_abs_difference':max(x['operator_covariance_abs_difference'] for x in reviews),
       'result':'PASS_SCOPED_ONLY','claim':'PRIVATE_SOFT_ONLY','individual_reviews':reviews}
    (args.out/'N29_INDEPENDENT_FULL_JOINT_CHALLENGE.json').write_text(jd(report))
 else:raise RuntimeError('bad mode')

if __name__=='__main__':main()
