"""Reproducible extra A/B/streaming differential tests, separate from pytest.

Synthetic conditional-law checks, not predictive/operational validation.
"""
from pathlib import Path
import sys,json,argparse,time
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R))
import numpy as np
from ffbbp.model import example_model,Model
from ffbbp.gaussian_model import gaussian_example,GaussianModel
from ffbbp.field import make_filter
from ffbbp.reference import likelihood_a as fa,likelihood_b as fb
from ffbbp.gaussian_reference import likelihood_a as ga,likelihood_b as gb
from ffbbp.observations import Scan
from ffbbp.common import Budget,digest,write_json

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);a=ap.parse_args();records=[];started=time.monotonic()
 b=Budget(max_hypotheses=None,history_lag=None,max_associations=1000000,max_reference_terms=3000000,timeout_seconds=30)
 for family in ('finite','gaussian'):
  for seed in range(100):
   rng=np.random.default_rng(884001+seed);T=int(rng.integers(1,4));K=int(rng.integers(1,3));D=int(rng.integers(1,4));M=int(rng.integers(1,min(2,D)+1))
   m=example_model(D=D,M=M,K=K,finite=False) if family=='finite' else gaussian_example(X=D,M=M,K=K)
   spec=m.to_dict();spec['birth']=(np.asarray(spec['birth'])*rng.uniform(.2,4)).tolist();spec['clutter_rate']=0. if seed%4==0 else float(rng.uniform(.02,.8))
   if family=='finite':
    spec['survival']=rng.uniform(.2,.95,D).tolist();spec['detection']=rng.uniform(.2,.95,D).tolist();spec['transition']=rng.dirichlet(np.ones(D),size=D).tolist()
    spec['motion_response']=rng.normal(0,.3,(D,D,K)).tolist();m=Model(spec)
   else:
    spec['survival']=float(rng.uniform(.2,.98));spec['detection']=float(rng.uniform(.2,.98));spec['motion_response']=rng.normal(0,.03,(D,D,K)).tolist();m=GaussianModel(spec)
   ss=[]
   for t in range(T):
    active=bool(rng.random()>.15);n=int(rng.integers(0,3)) if active else 0
    ss.append(Scan(t,float(t),'differential-synthetic',f'{family}-{seed}-{t}',tuple(map(tuple,rng.normal(0,1,(n,M)))),active=active,detection_scale=float(rng.uniform(.4,1)),extra_covariance=tuple(map(tuple,np.eye(M)*.03))))
   F=rng.normal(0,.7,(T,K));A=(fa if family=='finite' else ga)(m,ss,F,b);B=(fb if family=='finite' else gb)(m,ss,F,b);tracker=make_filter(m,b)
   for scan,f in zip(ss,F):tracker.update(scan,f)
   error=max(abs(A['log_evidence']-B['log_evidence']),abs(A['log_evidence']-tracker.log_evidence))
   summary=tracker.summary();norm=float(sum(summary['cardinality_pmf']))+summary['cardinality_unrepresented_tail']
   if error>1e-9 or abs(norm-1)>1e-10:raise RuntimeError(f'differential failure {family} {seed}: {error} {norm}')
   records.append({'family':family,'seed':seed,'epochs':T,'states_or_state_dimension':D,'marks_dimension':M,'field_dimension':K,'marks':sum(len(s.marks) for s in ss),'model_digest':m.digest,'input_digest':digest([s.to_dict() for s in ss]),'field_path_digest':digest(F),'max_log_likelihood_disagreement':error})
 report={'status':'PASS','cases':len(records),'finite_cases':100,'continuous_gaussian_cases':100,'three_constructions_per_case':True,'max_log_evidence_disagreement':max(r['max_log_likelihood_disagreement'] for r in records),'source':'this included reproducible synthetic driver','external_validation':False,'seconds':time.monotonic()-started,'records':records}
 write_json(a.out,report);print(json.dumps({k:v for k,v in report.items() if k!='records'},indent=2))
if __name__=='__main__':main()
