"""Reproduce FFBBP D24BE synthetic source-conditional certificates and reviewers."""
from __future__ import annotations
import argparse,hashlib,json
from pathlib import Path
from fractions import Fraction as F
from ffbbp.d24be_eighth_parent import child_cdf_eighth_endpoint,new_certificate
from tools.verify_d24be_independent import verify

def enc(path,obj):
    data=(json.dumps(obj,indent=2,sort_keys=True,ensure_ascii=False)+'\n').encode()
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(data)
    return {'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}

def run(source:Path,output:Path):
    source=Path(source);output=Path(output);output.mkdir(parents=True,exist_ok=True)
    hashes={}
    cdf={str(i):[str(x) for x in child_cdf_eighth_endpoint(i)] for i in range(9)}
    hashes['PARENT_BETA_CDFS.json']=enc(output/'PARENT_BETA_CDFS.json',cdf)
    rows=[]
    for case in ('C06_B1_unavailable_unscheduled','C08_B1_shift_minus025'):
        cert=new_certificate(source,case)
        review=verify(source,cert)
        fn=case+'.D24BE_CERT.json';rn=case+'.INDEPENDENT_REVIEW.json'
        hashes[fn]=enc(output/fn,cert)
        hashes[rn]=enc(output/rn,review)
        old,new=F(cert['parent_D24AX_TV_upper_exact']),F(cert['new_TV_upper_exact'])
        rows.append({'case_id':case,'old_count_TV_upper_exact':str(old),
                     'new_count_TV_upper_exact':str(new),'strict_improvement':new<old,
                     'improvement_absolute_exact':str(old-new)})
    summary={'schema':'FFBBP_D24BE_WFREE_COUNT_SOURCE_CONDITIONAL_SUMMARY_V1',
       'classification':'PRIVATE','claim':'SOFT_ONLY',
       'results':rows,'source_file_evidence':hashes,
       'new_full_B001_B068_task_acceptances':0,
       'inherited_full_instruction_DAG_proved':False,
       'continuous_atomic_W_small_TV_proved':False,
       'high_fidelity_one_percent_proved':False,
       'real_world_data_or_identity_permission':False,
       'github_or_lean_used':False}
    hashes['D24BE_SCOPED_SUMMARY.json']=enc(output/'D24BE_SCOPED_SUMMARY.json',summary)
    return summary
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    print(json.dumps(run(args.source,args.output),sort_keys=True,indent=2))
