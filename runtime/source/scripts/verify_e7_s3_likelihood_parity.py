"""Independent tiny-history parity: complete hidden histories vs global-mix forward law.
Strictly synthetic, computationally bounded; no independent external source.
"""
import argparse,hashlib,json,math,random,pathlib,sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts'))
from ffbbp.e7_mechanism_reference import default_bank
from ffbbp.e7_s3_calibration import compare_s3,PROBE_GAINS,ENV_GAINS,PROBE_PRIOR,ENV_PRIOR
from ffbbp.e7_s3_history_oracle import reference_model_log_evidence
from e7_s2_independent_generator import sample_world


def main():
    p=argparse.ArgumentParser();p.add_argument('--out',required=True)
    p.add_argument('--cases-per-family',type=int,default=20)
    a=p.parse_args()
    if not 1<=a.cases_per_family<=100:raise ValueError('bad tiny parity case budget')
    errors=[];worst=0;cases=0
    for mod in default_bank():
        for i in range(a.cases_per_family):
            s=int.from_bytes(hashlib.sha256(f'E7-S3-ORACLE-PARITY:{mod.mechanism}:{i}'.encode()).digest()[:8],'big')
            obs,_=sample_world(mod.to_dict(),s,epochs=2,channel_dropout=.2,
               probe_dropout=.2,environment_dropout=.2,probe_gain=PROBE_GAINS[i%3],environment_gain=ENV_GAINS[(i//3)%3])
            native=compare_s3(obs)
            x=reference_model_log_evidence(mod,obs,PROBE_GAINS,ENV_GAINS,PROBE_PRIOR,ENV_PRIOR)
            delta=abs(x-native['model_log_marginal_evidence'][mod.mechanism])
            if delta>1e-10:errors.append({'family':mod.mechanism,'case':i,'abs_log_diff':delta})
            worst=max(worst,delta);cases+=1
    report={'schema':'E7_S3_COMPLETE_HISTORY_PARITY_V1','cases':cases,'failed':len(errors),
      'passed':cases-len(errors),'max_abs_log_diff':worst,
      'declared_numeric_gate':1e-10,'failure_details':errors,
      'same_model_law_independent_algorithm_not_real_domain_truth':True,
      'claim':'SOFT_ONLY'}
    pathlib.Path(a.out).write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='failure_details'},sort_keys=True))
    return 0 if not errors else 2

if __name__=='__main__':sys.exit(main())
