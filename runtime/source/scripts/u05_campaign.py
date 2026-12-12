"""U05 declared pilot cases and matched-budget exact-reference study.

Outputs JSON with individual seed errors; no claim of monotonic improvement,
calibrated coverage, or universal scalability. Run from selected source root.
"""
from __future__ import annotations
import argparse,json,math,time
from pathlib import Path
from dataclasses import asdict
from ffbbp.common import digest,write_json
from ffbbp.u05_joint import demo_model,CountOpportunity,OperatorOpportunity,JointEpoch
from ffbbp.u05_joint_smc import CoupledGroupFilter
from ffbbp_research_reference.u05_joint_reference import discrete_full_history,continuous_quadrature
from ffbbp.multisensor_group import PhysicalEpoch,ObservationOpportunity


def _epoch(t):
    h=ObservationOpportunity('A',f'CAM-A-{t}','ACTIVE',(1,) if t==0 else (0,),source_sha256=digest(['H',t]))
    ep=PhysicalEpoch(t,float(t),(h,))
    c=CountOpportunity('C',f'CNT-{t}','ACTIVE',1 if t==0 else 0,.7,digest(['C',t]))
    o=OperatorOpportunity('O',f'OP-{t}','ACTIVE',.4 if t==0 else -.25,.5,digest(['O',t]))
    return JointEpoch(ep,c,o)


def run():
    e=(_epoch(0),_epoch(1));all_runs=[]
    for family,mode,ordinals in [('B016_EXACT','B016',2),('B017_GAUSS_JACOBI','B017',1)]:
        m=demo_model(continuous=(mode=='B017'),max_live=ordinals,max_ever_born=ordinals)
        start=time.perf_counter()
        r=discrete_full_history(m,e) if mode=='B016' else continuous_quadrature(m,e,order=10)
        ref_elapsed=time.perf_counter()-start
        if mode=='B017':
            r_hi=continuous_quadrature(m,e,order=13)
            quad_delta=abs(r_hi['log_evidence']-r['log_evidence'])
        else:quad_delta=None
        for n in (250,1000,4000):
            for seed in (13,17,29):
                t=time.perf_counter();f=CoupledGroupFilter(m,particles=n,seed=seed,event_boost=2.)
                x=f.run(e);elapsed=time.perf_counter()-t
                prob=abs(x['smoothing']['rows'][0]['cardinality']['1']-
                         r['smoothed'][0]['cardinality'].get('1',0.) if mode=='B016' else
                         x['smoothing']['rows'][0]['cardinality']['1']-r['smoothed'][0]['p_present'])
                mean=abs(x['smoothing']['rows'][0]['mean_population']-
                         r['smoothed'][0]['expected_population'] if mode=='B016' else
                         x['smoothing']['rows'][0]['mean_population']-r['smoothed'][0]['p_present'])
                all_runs.append({'family':family,'model_digest':m.model_digest,'particles':n,'seed':seed,
                                 'seconds':round(elapsed,6),'log_evidence_estimate':x['log_evidence_estimate'],
                                 'reference_log_evidence':r['log_evidence'],
                                 'abs_log_evidence_error':abs(x['log_evidence_estimate']-r['log_evidence']),
                                 'abs_early_one_cardinality_error':prob,
                                 'abs_early_expected_population_error':mean,
                                 'ess':[t['ess'] for t in x['trace']],
                                 'smoothing_origin_support':x['smoothing']['rows'][0]['support_ancestors'],
                                 'reference_seconds':round(ref_elapsed,6),
                                 'reference_quadrature_log_evidence_order_10_to_13_delta':quad_delta,
                                 'not_a_certified_error_bound':True})
    for n in (500,2500):
        m=demo_model(continuous=True,max_live=2,max_ever_born=2)
        t=time.perf_counter();x=CoupledGroupFilter(m,particles=n,seed=37,event_boost=2.).run(e)
        all_runs.append({'family':'B017_TWO_ORDINAL_UNCERTIFIED_SMOOTHING',
                         'particles':n,'seconds':round(time.perf_counter()-t,6),
                         'log_evidence_estimate':x['log_evidence_estimate'],
                         'group_events':x['filtered']['group_events'],
                         'group_pairs':x['filtered']['group_pairs'],
                         'overlap':x['filtered']['continuous_W'],
                         'exact_2_ordinal_Beta_oracle_available':False})
    return {'schema':'FFBBP_U05_ACCURACY_COST_FRONTIER_R1',
            'date':'2026-11-09','law':'U05_NEW_SHARED_LATENT_HGCO_B016_B017_NOT_R80',
            'frozen_two_epoch_inputs':[asdict(v) for v in e],
            'candidate_not_sanctioned_for_production':True,
            'replication_status':'SAME_OWNER_LOCAL_ONLY',
            'samples':all_runs}

if __name__=='__main__':
    args=argparse.ArgumentParser();args.add_argument('--output',required=True)
    opt=args.parse_args();write_json(opt.output,run())
