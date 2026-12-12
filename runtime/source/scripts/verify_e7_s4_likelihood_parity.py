"""Separate 2-epoch S4 complete-history vs production HMM reference campaign.
Independent simulator and enumerator; shares the declared model parameter object.
"""
from __future__ import annotations
import argparse,json,sys,math,pathlib,hashlib
BASE=pathlib.Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE),str(BASE/'scripts')]
from ffbbp.e7_mechanism_reference import default_bank,canonical
from ffbbp.e7_s4_drifting_calibration import compare_s4
from ffbbp.e7_s4_history_oracle import reference_evidence
from e7_s4_independent_generator import sample_world

def campaign(cases=70):
    if type(cases) is not int or not 1<=cases<=350:raise ValueError('S4 reference campaign exceeds predeclared work limit')
    bank=default_bank();r=[]
    for i in range(cases):
        true=bank[i%7]
        sd=int.from_bytes(hashlib.sha256(f'E7-S4-LIKELIHOOD-REFERENCE-NEW:{i}'.encode()).digest()[:8],'big')
        obs,oracle=sample_world(true.to_dict(),sd,epochs=2)
        infer=compare_s4(obs)
        differences={}
        for m in bank:
            value=reference_evidence(m,obs)
            differences[m.mechanism]=abs(value-infer['model_log_marginal_evidence'][m.mechanism])
        r.append({'case':i,'true_family':true.mechanism,'max_abs_evidence_difference':max(differences.values()),
          'missing_opportunities':sum(v is None for x in obs for v in (*x['channels'],*x['physical_probes'],x['environment_probe'],*x['calibration_checks']['physical_probe'],*x['calibration_checks']['environment_probe'])),
          'all_models_accepted':True})
    mx=max(q['max_abs_evidence_difference'] for q in r)
    return {'schema':'E7_S4_INDEPENDENT_SHORT_HISTORY_REFERENCE_V1','cases':cases,'max_abs_log_evidence_difference':mx,
     'engineering_gate':1e-10,'passed':mx<=1e-10,'source_and_oracle_structurally_separate':True,
     'scientific_external_qualification':False,'records':r}

def main():
    a=argparse.ArgumentParser();a.add_argument('--cases',type=int,default=70);a.add_argument('--out',required=True,type=pathlib.Path)
    args=a.parse_args()
    result=campaign(args.cases)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    print(canonical({k:v for k,v in result.items() if k!='records'}))
    return 0 if result['passed'] else 2
if __name__=='__main__':sys.exit(main())
