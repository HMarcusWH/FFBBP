"""Independent hidden-history vs matrix-DP E7-S2 oracle parity, finite <=3 epochs."""
import argparse,hashlib,json,math,pathlib,random,sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ffbbp.e7_mechanism_reference import default_bank
from ffbbp.e7_s2_probe import model_log_evidence, PROBE_GAIN, ENV_GAIN
from ffbbp.e7_s2_history_oracle import histories

def main():
 p=argparse.ArgumentParser();p.add_argument('--per-family',type=int,default=50);p.add_argument('--out',required=True)
 a=p.parse_args()
 if a.per_family<1 or a.per_family>500:raise ValueError('out of budget')
 errors=[];records=[]
 for m in default_bank():
  for i in range(a.per_family):
   seed=int.from_bytes(hashlib.sha256(f'FFBBP-E7-S2-ALTERNATE-ORACLE:{m.mechanism}:{i}'.encode()).digest()[:8],'big')
   rng=random.Random(seed)
   n=rng.randrange(1,4)
   observations=[]
   for t in range(n):
    values=[(rng.randrange(2) if rng.random()>.18 else None) for _ in range(5)]
    observations.append({'epoch':t,'channels':values[:2],'physical_probes':values[2:4],
                         'environment_probe':values[4]})
   reference=histories(m,observations,PROBE_GAIN,ENV_GAIN)
   product_log=model_log_evidence(m,observations,PROBE_GAIN,ENV_GAIN)
   err=abs(product_log-reference)
   records.append({'mechanism':m.mechanism,'seed':seed,'epochs':n,'difference':err})
   if err>1e-11:errors.append({'model':m.mechanism,'case':i,'difference':err})
 report={'schema':'E7_S2_INDEPENDENT_ALTERNATE_ORACLE_V1','cases':len(records),
    'passed':len(records)-len(errors),'failed':len(errors),'max_abs_log_evidence_error':max(x['difference'] for x in records),
    'errors':errors,'records':records,'scope':'FINITE_1_TO_3_EPOCHS_SIMULATOR_MEASURE_NOT_E3_G_PROOF',
    'status':'PASS' if not errors else 'FAIL'}
 path=pathlib.Path(a.out);path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
 print(json.dumps({k:v for k,v in report.items() if k!='records'},indent=2))
 return 1 if errors else 0

if __name__=='__main__':sys.exit(main())
