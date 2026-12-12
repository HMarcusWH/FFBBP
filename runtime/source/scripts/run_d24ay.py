"""Emit D24AY exact error-budget and synthetic H/G/C/O evidence only."""
from pathlib import Path
import argparse,hashlib,json
from ffbbp.d24ay_error_budget import CASES,run
from ffbbp.d24ay_hgco_typed_pilot import example_case,example_model,example_run
from tools.verify_d24ay_error_budget_independent import check
from tools.verify_d24ay_hgco_independent import review


def emit(root:Path,out:Path):
    out.mkdir(parents=True,exist_ok=True)
    for case in CASES:
        v=run(root,case)
        p=out/(case+'.ERROR_BUDGET.json')
        p.write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
        result=check(root,p)
        rp=out/(case+'.INDEPENDENT_REVIEW.json')
        rp.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    model=example_model()
    entries=[]
    for status in ('ACTIVE','UNAVAILABLE','SCHEDULED_MISSING'):
        source=example_case(status);owner=example_run(status)
        entries.append({'sensor_B_status':status,'source_sha256':source.case_sha256,
                        'factor_count':len(owner.accepted_blocks),
                        'table_digests':[h for _,h in source.factor_commitments],
                        'evidence_exact':str(sum(owner.unnormalized)),
                        'posterior_exact':[str(p) for p in owner.posterior],
                        'marginals_exact':{k:{u:str(q) for u,q in v.items()} for k,v in owner.marginals().items()}})
    witness={'schema':'FFBBP_D24AY_TYPED_HGCO_TINY_WITNESS_V1','classification':'PRIVATE','claim':'SOFT_ONLY',
             'source_class':'SYNTHETIC_TEST_ONLY','model_id':model.model_id,'model_digest':model.digest,
             'native_HGCO_integration_qualified':False,'real_source_or_actor_inference':False,
             'new_B_task_acceptances':0,'cases':entries}
    result=review(witness)
    (out/'D24AY_SYNTHETIC_HGCO_JOINT_REVIEW.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    p=out/'D24AY_SYNTHETIC_HGCO_JOINT_WITNESS.json'
    p.write_text(json.dumps(witness,sort_keys=True,indent=2)+'\n')
    summary={'schema':'FFBBP_D24AY_SCOPED_PRODUCER_SUMMARY_V1',
             'source_baseline':'immutable dev50 / D24AX history boxes',
             'math':'EXACT_BOX_ENDPOINT_ERROR_BUDGET_NO_NEW_INTEGRATION',
             'contract':'SYNTHETIC_TINY_SINGLE_JOINT_OWNER_NOT_NATIVE_W3_OR_W4',
             'claim':'SOFT_ONLY','classification':'PRIVATE',
             'results':[{'case_id':c,'sha256':hashlib.sha256((out/(c+'.ERROR_BUDGET.json')).read_bytes()).hexdigest(),
                         'TV_upper_exact':run(root,c)['TV_upper_exact']} for c in CASES],
             'hgco_witness_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),
             'full_backlog_acceptances':0,'source_instruction_DAG_certified':False,
             'external_scientific_or_operational_permission':False,'github_or_lean_used':False}
    (out/'D24AY_SOURCE_SCOPED_SUMMARY.json').write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n')
    return summary

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();print(json.dumps(emit(args.source,args.output),sort_keys=True))
