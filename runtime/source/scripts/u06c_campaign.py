#!/usr/bin/env python3
"""Fixed tiny-world accuracy/cost campaign; no learned/native-performance claim.

Separate pilot seeds choose per-method particle counts for a common CPU target.
All pilot costs, frozen counts, measured overshoots and evaluation errors remain
in the result. A common particle count is NOT described as equal compute.
"""
from __future__ import annotations
import argparse
from dataclasses import asdict
import json,math,os,platform,sys,time
from pathlib import Path
from statistics import mean
from ffbbp.common import digest
from ffbbp.multisensor_group import ObservationOpportunity,PhysicalEpoch
from ffbbp.u05_joint import demo_model,CountOpportunity,OperatorOpportunity,JointEpoch
from ffbbp.u05_joint_smc import CoupledGroupFilter
from ffbbp.u06c_filter import CorrectedCoupledGroupFilter
from ffbbp.u06c_proposals import ProposalSpec
from ffbbp_research_reference.u05_joint_reference import discrete_full_history,continuous_quadrature

SEEDS=(101,211,307,401)
BUDGETS=(250,1000,4000)
PILOT_SEED=98731
CPU_TARGET=.60


def event(t=0):
    c=1 if t==0 else 0;y=.4 if t==0 else -.25
    h=ObservationOpportunity('A',f'campaign-H-{t}','ACTIVE',(1,) if t==0 else (0,),source_sha256=digest(['U06C-H',t]))
    co=CountOpportunity('C',f'campaign-C-{t}','ACTIVE',c,.7,digest(['U06C-C',t]))
    op=OperatorOpportunity('O',f'campaign-O-{t}','ACTIVE',y,.5,digest(['U06C-O',t]))
    return JointEpoch(PhysicalEpoch(t,float(t),(h,)),co,op)


def run_one(model,epochs,method,n,seed):
    cpu=time.process_time();wall=time.perf_counter()
    if method=='U05_BOOTSTRAP': s=CoupledGroupFilter(model,particles=n,seed=seed)
    elif method=='U06C_PRIOR': s=CorrectedCoupledGroupFilter(model,particles=n,seed=seed,proposal=ProposalSpec(finite_kind='PRIOR'))
    else: s=CorrectedCoupledGroupFilter(model,particles=n,seed=seed,proposal=ProposalSpec())
    o=s.run(epochs)
    measured=time.process_time()-cpu;elapsed=time.perf_counter()-wall
    return o,{'method':method,'particles':n,'seed':seed,'process_cpu_seconds':measured,'wall_seconds':elapsed,
              'proposal_work':o.get('proposal_work',{}),
              'final_ess':o['trace'][-1]['ess'],'final_ancestor_count':o['smoothing']['rows'][0]['support_ancestors']}


def errors(o,ref,continuous):
    r={'absolute_log_evidence_error':abs(o['log_evidence_estimate']-ref['log_evidence'])}
    pop=[];tv=[];wm=[]
    for got,want in zip(o['smoothing']['rows'],ref['smoothed']):
        if continuous:
            n=want['p_present'];cards={'0':1-n,'1':n}
            if got['continuous_W'].get('0'):
                wm.extend(abs(a-b) for a,b in zip(got['continuous_W']['0']['mean_given_present'],want['continuous_W']['mean_given_present']))
        else:n=want['expected_population'];cards=want['cardinality']
        pop.append(abs(got['mean_population']-n))
        tv.append(.5*sum(abs(got['cardinality'].get(k,0.)-cards.get(k,0.)) for k in set(got['cardinality'])|set(cards)))
    r.update(max_smoothed_population_mean_error=max(pop),max_smoothed_cardinality_total_variation=max(tv))
    if wm:r['max_continuous_W_mean_error']=max(wm)
    return r


def campaign(outdir):
    outdir.mkdir(parents=True,exist_ok=False)
    contract={'schema':'U06C_FIXED_TINY_WORLD_COST_STUDY_V1','fixed_particles':BUDGETS,'evaluation_seeds':SEEDS,
      'pilot_seed':PILOT_SEED,'pilot_particles':[500,1500],'cpu_target_seconds':CPU_TARGET,
      'matched_count_rule':'floor((target-intercept)/slope), clamped 20..12000; one frozen count per method',
      'pilot_evaluation_seeds_disjoint':True,'likelihood_guide_strength':.75,
      'continuous_strength':2.,'continuous_mean':[.65,.55],'defensive_mass':.25,
      'same_host_only':True,'not_reserved_scientific_confirmation':True,'quad_is_not_interval_certified':True,
      'native_graph_performance_evaluated':False}
    (outdir/'FROZEN_STUDY_CONTRACT.json').write_text(json.dumps(contract,indent=2)+'\n')
    eps=(event(),event(1));result={'contract':contract,'environment':{'python':sys.version,'platform':platform.platform(),
        'threads':{k:os.environ.get(k) for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS')}},'workloads':[]}
    for con in (False,True):
        m=demo_model(continuous=con,max_live=1 if con else 2,max_ever_born=1 if con else 2)
        ref=continuous_quadrature(m,eps,order=12) if con else discrete_full_history(m,eps)
        low=continuous_quadrature(m,eps,order=9) if con else None
        methods=['U05_BOOTSTRAP','U06C_BETA_MIXTURE'] if con else ['U05_BOOTSTRAP','U06C_PRIOR','U06C_LIKELIHOOD_GUIDED']
        work={'name':'B017_CONTINUOUS_2EPOCH_1ORDINAL' if con else 'B016_FINITE_2EPOCH_2ORDINAL',
              'model_digest':m.model_digest,'input_digest':digest([asdict(e) for e in eps]),
              'reference_log_evidence':ref['log_evidence'],'reference_kind':'QUADRATURE_ORDER_12_NOT_CERTIFIED' if con else 'EXHAUSTIVE_FINITE_BINARY64',
              'quadrature_9_to_12_absolute_log_evidence_delta':abs(low['log_evidence']-ref['log_evidence']) if con else None,
              'pilot_rows':[],'matched_particle_plan':{},'fixed_rows':[],'matched_rows':[]}
        for method in methods:
            pilots=[]
            for n in (500,1500):
                _,row=run_one(m,eps,method,n,PILOT_SEED);pilots.append(row);work['pilot_rows'].append(row)
            slope=max(1e-8,(pilots[1]['process_cpu_seconds']-pilots[0]['process_cpu_seconds'])/1000.)
            intercept=max(0.,pilots[0]['process_cpu_seconds']-slope*500)
            count=max(20,min(12000,int(max(0.,CPU_TARGET-intercept)/slope)))
            work['matched_particle_plan'][method]={'particles':count,'cpu_slope':slope,'cpu_intercept':intercept,
                 'predicted_seconds':intercept+slope*count,'cap_hit':count in (20,12000)}
        (outdir/(work['name']+'_FROZEN_MATCHED_PLAN.json')).write_text(json.dumps(work,indent=2)+'\n')
        for mode in ('fixed','matched'):
            for method in methods:
                counts=BUDGETS if mode=='fixed' else (work['matched_particle_plan'][method]['particles'],)
                for n in counts:
                    for seed in SEEDS:
                        o,row=run_one(m,eps,method,n,seed);row.update(errors(o,ref,con))
                        if mode=='matched':row['actual_cpu_over_target']=row['process_cpu_seconds']/CPU_TARGET
                        work[mode+'_rows'].append(row)
        work['summary']=[]
        for mode in ('fixed','matched'):
            for method in methods:
                for n in sorted({r['particles'] for r in work[mode+'_rows'] if r['method']==method}):
                    rows=[r for r in work[mode+'_rows'] if r['method']==method and r['particles']==n]
                    keys=['absolute_log_evidence_error','process_cpu_seconds','wall_seconds','max_smoothed_population_mean_error','max_smoothed_cardinality_total_variation']
                    work['summary'].append({'mode':mode,'method':method,'particles':n,'seeds':len(rows),
                         **{'mean_'+k:mean(r[k] for r in rows) for k in keys},
                         'max_actual_cpu_over_target':max(r.get('actual_cpu_over_target',0) for r in rows) if mode=='matched' else None})
        result['workloads'].append(work)
        (outdir/'ACCURACY_COST_FRONTIER.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    return result

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
    r=campaign(args.out)
    print(json.dumps({'workloads':len(r['workloads']),'runs':sum(len(w['fixed_rows'])+len(w['matched_rows']) for w in r['workloads']),
                     'native_execution_claimed':False,'global_error_bound_claimed':False}))
