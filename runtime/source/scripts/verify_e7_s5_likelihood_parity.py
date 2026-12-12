"""Independently sampled E7-S5 complete-history likelihood comparison campaign."""
import argparse,json,math,pathlib,sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts')]
from ffbbp.common import Refusal
from ffbbp.e7_mechanism_reference import default_bank,canonical
from ffbbp.e7_s5_reference_integrity import compare_s5
from ffbbp.e7_s5_history_oracle import reference_evidence
from e7_s5_independent_generator import sample_world

def run(cases):
    worlds=[];failures=[]
    for i in range(cases):
        model=default_bank()[i%7]
        records,truth=sample_world(model.to_dict(),166_713+997*i,epochs=2)
        result=compare_s5(records,holdout_start=1)
        errors={}
        for hypothesis in default_bank():
            s=reference_evidence(hypothesis,records,max_histories=1000000)
            d=abs(s-result['mechanism_log_evidence'][hypothesis.mechanism]);errors[hypothesis.mechanism]=d
            if d>3e-12:failures.append({'case':i,'model':hypothesis.mechanism,'error':d})
        worlds.append({'case':i,'generated_family':model.mechanism,
                       'max_abs_log_evidence_error':max(errors.values()),
                       'reference_guard':result['reference_guard']['status'],
                       'source_truth_was_not_supplied_to_inference':True})
    return {'schema':'FFBBP_E7_S5_ORACLE_CAMPAIGN_V1','cases':cases,'passed':cases-len({v['case'] for v in failures}),
        'failed_case_count':len({v['case'] for v in failures}),'failures':failures,
        'max_log_evidence_discrepancy':max(x['max_abs_log_evidence_error'] for x in worlds),
        'worlds':worlds,'claim':'FINITE_IN_MODEL_ONLY',
        'external_reference_certification':False}

def main():
    p=argparse.ArgumentParser();p.add_argument('--cases',type=int,default=140);p.add_argument('--out',required=True)
    a=p.parse_args()
    if not 1<=a.cases<=350:raise Refusal('S5 campaign requires 1..350 cases')
    result=run(a.cases)
    pathlib.Path(a.out).write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    print(canonical({'cases':a.cases,'passed':result['passed'],'failed_case_count':result['failed_case_count'],
        'max_abs_log_evidence_error':result['max_log_evidence_discrepancy']}))
    return 0 if not result['failures'] else 2
if __name__=='__main__':sys.exit(main())
