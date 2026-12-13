#!/usr/bin/env python3
"""Independent-generator test of bounded Poisson-cluster PMBM vs Janossy A/B.

The world sampler is the earlier source-independent physical/population sampler,
NOT any FFBBP solver's `simulate`. The generator seals planted oracle histories
and does not supply them to likelihood evaluation. This is NOT an externally
blinded or calibrated scientific power experiment.
"""
from __future__ import annotations
import argparse,json,sys,math
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from verify_e3_multireturn import world
from ffbbp.gaussian_multireturn_reference import likelihood_a,likelihood_b
from ffbbp.gaussian_multireturn_pmbm import GaussianClusterPMBM,marginalize_markov_nuisance_pmbm
from ffbbp.temporal_sensor_nuisance import nuisance_marginal
from ffbbp.common import Budget,BudgetExceeded,digest,write_json


def run(count=120,seed=20261014):
    budget=Budget(max_hypotheses=None,history_lag=None,max_reference_terms=500000,
                  max_associations=500000,timeout_seconds=35.)
    records=[]
    max_ab=0.;max_bp=0.;max_nuisance=0.;positive_multi=0
    for i in range(count):
        correlated=(i%4==0)
        T=1+i%3;M=1+i%2
        model,epochs,field,profile,nuisance,truth=world(seed+i,T,M,correlated)
        nmarks=sum(len(o.marks) for ep in epochs for o in ep.opportunities)
        multiple=any(len(o.marks)>1 for ep in epochs for o in ep.opportunities)
        if multiple:positive_multi+=1
        common={'index':i,'marks':nmarks,'epochs':T,'mark_dimension':M,
                'nuisance':correlated,'more_than_one_return_at_opportunity':multiple,
                'source_digest':digest([e.to_dict() for e in epochs]),
                'sealed_oracle_truth_digest':digest(truth)}
        if nmarks>6:
            for fn in (lambda:likelihood_a(model,epochs,field,profile,budget),
                       lambda:GaussianClusterPMBM(model,profile,budget).run_epochs(epochs,field)):
                try:fn()
                except BudgetExceeded:pass
                else:raise AssertionError(f'seed {seed+i} over-mark-budget computation was not refused')
            records.append(dict(common,status='BUDGET_REFUSED',reason='more than six marks'))
            continue
        if nuisance is None:
            a=likelihood_a(model,epochs,field,profile,budget)
            b=likelihood_b(model,epochs,field,profile,budget)
            st=GaussianClusterPMBM(model,profile,budget)
            posterior=st.run_epochs(epochs,field)
            assert posterior['represented_hypotheses_untruncated'] is True
            cp=st.checkpoint()
            if i%12==1:
                re=GaussianClusterPMBM.verify_checkpoint(model,profile,cp,budget)
                assert re.log_evidence==st.log_evidence
            az=a['log_evidence'];bz=b['log_evidence'];pz=posterior['log_evidence']
            max_ab=max(max_ab,abs(az-bz));max_bp=max(max_bp,abs(az-pz))
            if max(az,bz,pz)-min(az,bz,pz)>1e-8:
                raise AssertionError(f'seed {seed+i} conditional A/B/PMBM evidence disagrees')
            common.update(status='PASS',A=az,B=bz,PMBM=pz,
                          candidates=st.ledger[-1]['hypothesis_candidates'],
                          source_immutable=True)
        else:
            a=nuisance_marginal(model,epochs,field,profile,nuisance,algorithm='A',budget=budget)
            b=nuisance_marginal(model,epochs,field,profile,nuisance,algorithm='B',budget=budget)
            posterior=marginalize_markov_nuisance_pmbm(model,epochs,field,profile,nuisance,budget=budget)
            az=a['log_evidence'];bz=b['log_evidence'];pz=posterior['log_evidence']
            max_nuisance=max(max_nuisance,max(abs(az-bz),abs(az-pz)))
            if max(az,bz,pz)-min(az,bz,pz)>1e-8 or not np.allclose(a['nuisance_state_posterior'],posterior['nuisance_state_posterior'],atol=1e-9,rtol=0):
                raise AssertionError(f'seed {seed+i} nuisance A/B/PMBM evidence/posterior disagree')
            common.update(status='PASS',A=az,B=bz,PMBM=pz,
                          complete_nuisance_paths=posterior['represented_nuisance_paths'],
                          nuisance_posterior_max_discrepancy=float(np.max(np.abs(np.array(a['nuisance_state_posterior'])-np.array(posterior['nuisance_state_posterior'])))))
        records.append(common)
    result={'schema':'FFBBP_E3_POISSON_CLUSTER_PMBM_INDEPENDENT_GENERATOR_V1',
            'date':'2026-10-12','seed':seed,'cases':count,'pass':sum(r['status']=='PASS' for r in records),
            'budget_refused':sum(r['status']=='BUDGET_REFUSED' for r in records),
            'multi_return_worlds':positive_multi,
            'max_log_discrepancy_A_B':max_ab,'max_log_discrepancy_A_PMBM':max_bp,
            'max_nuisance_log_discrepancy':max_nuisance,
            'claim':'BOUNDED_IN_MODEL_BINARY64_PARITY_ONLY',
            'independent_world_generator_from_prior_milestone':True,
            'external_empirical_qualification':False,'all_cases_accounted_for':len(records)==count,
            'status':'PASS','records':records}
    return result


def main():
    p=argparse.ArgumentParser();p.add_argument('--cases',type=int,default=120)
    p.add_argument('--seed',type=int,default=20261014);p.add_argument('--out',required=True)
    args=p.parse_args()
    if not 1<=args.cases<=1000:raise SystemExit('case count must be in [1,1000]')
    result=run(args.cases,args.seed);write_json(args.out,result)
    print(json.dumps({k:v for k,v in result.items() if k!='records'},indent=2))
if __name__=='__main__':main()
