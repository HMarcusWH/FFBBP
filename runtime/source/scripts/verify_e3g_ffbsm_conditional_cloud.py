#!/usr/bin/env python3
"""Predeclared synthetic E3/G FFBSm benchmark: cloud math versus actual model truth.

Two separate judgments:
(A) Exact finite-cloud mass/ancestry checks + independent FFBSi conditional-MC
    comparisons are SOFTWARE checks of a frozen empirical cloud posterior.
(B) Bounded 3-ordinal/2-epoch independent order-1 Gauss-Jacobi posterior checks
    measure actual in-model approximation error, NOT certified posterior bounds.
Three-epoch cases have NO independent complete-history truth reference.
"""
from __future__ import annotations
import argparse,json,math,random,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ffbbp.common import Refusal,BudgetExceeded,NumericInconclusive,write_json,digest
from ffbbp.gaussian_group_bridge_three_entity_multiaxis_reference import three_entity_multiaxis_two_epoch_reference
from ffbbp.gaussian_group_bridge_marginal_smoothing import GaussianGroupBridgeMarginalSmoother,conditional_ffbsi_hoeffding_radius
from scripts.verify_e3g_three_multiaxis import model_for_case
from scripts.verify_e3_g_bridge import world_step,gen_epoch

# Freeze before new case execution; 28 particles intentionally has broad MC error.
# NOT population calibration, not a statistical acceptance test of real fields.
DIAGNOSTIC_LIMITS={'log_evidence':.70,'smoothed_cardinality_epoch0':.50,
                   'smoothed_field_epoch0':.50,'smoothed_cogroup_0_1_epoch0':.50,
                   'smoothed_cardinality_epoch1':.50,'smoothed_field_epoch1':.50}


def pair01(row):
    return next((x['p_both_exist_and_cogroup'] for x in row['ordinal_pair_posteriors']
                 if x['birth_ordinals']==[0,1]),0.)


def run(*,reference_cases=12,temporal_cases=12,particles=28,paths=100,seed=20261013,
        max_terms=1600000,out=None):
    if not(1<=reference_cases<=48 and 0<=temporal_cases<=48 and 8<=particles<=96 and
           10<=paths<=500 and 1000<=max_terms<=5000000):
        raise Refusal('B019+FFBSm source-separated campaign bounded envelope')
    cases=[];event_counts={'STAY':0,'SPLIT':0,'MERGE':0};total_time=0.
    for k in range(reference_cases+temporal_cases):
        epochs_total=2 if k<reference_cases else 3
        model=model_for_case(k,seed)
        rng=random.Random(seed+1973*k+431)
        state=None;epochs=[];private_truth=[]
        for t in range(epochs_total):
            state,event=world_step(model,state,rng)
            private_truth.append((event,len(state[0][2])))
            event_counts[event]+=1
            epochs.append(gen_epoch(model,state,rng,k,t))
        case={'index':k,'epochs':epochs_total,'model_digest':model.model_digest,
              'source_digest':digest([e.to_dict() for e in epochs]),
              'oracle_events_for_coverage_only':[e for e,n in private_truth],
              'truth_not_provided_to_solver':True,
              'marks':sum(len(op.marks) for ep in epochs for op in ep.opportunities)}
        started=time.monotonic()
        try:
            smoother=GaussianGroupBridgeMarginalSmoother(model,particles=particles,
                       seed=seed+433*k+18,max_epochs=3,max_total_draws=400000)
            filtering=smoother.run(epochs)
            exact_cloud=smoother.smooth_marginal(max_backward_terms=particles*particles*max(1,epochs_total-1),
                                                  return_weights=False)
            sampled=smoother.smooth(paths=paths,seed=seed+923*k+171,
                                      max_backward_terms=particles*paths*(epochs_total-1))
            assert all(abs(sum(x['cardinality_posterior'].values())-1)<1e-10
                       for x in exact_cloud['smoothed_epochs'])
            assert all(abs(sum(x['field_posterior'].values())-1)<1e-10
                       for x in exact_cloud['smoothed_epochs'])
            # One bounded [0,1] scalar indicator query for each cardinality,
            # each field state, and each split/merge event per physical epoch.
            queries=epochs_total*(model.group.base.max_live+1+
                                 len(model.group.base.field_values)+3)
            radius=conditional_ffbsi_hoeffding_radius(paths,queries,delta=.05)
            differences=[]
            for det,mc in zip(exact_cloud['smoothed_epochs'],sampled['smoothed_epochs']):
                for key in ('cardinality_posterior','field_posterior','event_posterior'):
                    differences.extend(abs(det[key][j]-mc[key][j]) for j in det[key])
            max_mc_difference=max(differences)
            case['cloud_comparison']={
                'conditional_ffbsi_max_indicator_deviation':max_mc_difference,
                'simultaneous_95pct_hoeffding_radius_given_cloud':radius,
                'within_hypothesized_MC_radius':max_mc_difference<=radius,
                'minimum_conditional_backward_ess':exact_cloud['diagnostics']['min_backward_conditional_ess'],
                'minimum_smoothed_cloud_ess':min(d['smoothed_cloud_ess'] for d in exact_cloud['diagnostics']['per_epoch']),
                'minimum_forward_cloud_ess':min(d['forward_cloud_ess'] for d in exact_cloud['diagnostics']['per_epoch']),
                'max_filter_smoother_TV_over_cloud_indices':max(d['filter_to_smoother_cloud_TV'] for d in exact_cloud['diagnostics']['per_epoch']),
                'density_evaluations':exact_cloud['diagnostics']['distinct_transition_density_evaluations']}
            if k<reference_cases:
                ref=three_entity_multiaxis_two_epoch_reference(model,epochs,order=1,max_terms=max_terms)
                first,last=exact_cloud['smoothed_epochs']
                errors={
                    'log_evidence':abs(filtering['log_evidence_estimate']-ref['log_evidence']),
                    'smoothed_cardinality_epoch0':max(abs(first['cardinality_posterior'][j]-v) for j,v in ref['cardinality_epoch0'].items()),
                    'smoothed_field_epoch0':max(abs(first['field_posterior'][j]-v) for j,v in ref['field_epoch0'].items()),
                    'smoothed_cogroup_0_1_epoch0':abs(pair01(first)-ref['p_cogroup_0_1_epoch0']),
                    'smoothed_cardinality_epoch1':max(abs(last['cardinality_posterior'][j]-v) for j,v in ref['cardinality_epoch1'].items()),
                    'smoothed_field_epoch1':max(abs(last['field_posterior'][j]-v) for j,v in ref['field_epoch1'].items())}
                mc_first,mc_last=sampled['smoothed_epochs']
                sampled_errors={
                    'smoothed_cardinality_epoch0':max(abs(mc_first['cardinality_posterior'][j]-v) for j,v in ref['cardinality_epoch0'].items()),
                    'smoothed_field_epoch0':max(abs(mc_first['field_posterior'][j]-v) for j,v in ref['field_epoch0'].items()),
                    'smoothed_cogroup_0_1_epoch0':abs(pair01(mc_first)-ref['p_cogroup_0_1_epoch0']),
                    'smoothed_cardinality_epoch1':max(abs(mc_last['cardinality_posterior'][j]-v) for j,v in ref['cardinality_epoch1'].items()),
                    'smoothed_field_epoch1':max(abs(mc_last['field_posterior'][j]-v) for j,v in ref['field_epoch1'].items())}
                case['sampled_FFBSi_errors_against_reference']=sampled_errors
                case['marginal_wins_by_error']={key: errors[key] < v for key,v in sampled_errors.items()}
                case['reference_kind']='INDEPENDENT_TWO_EPOCH_THREE_ORDINAL_NUMERICAL_QUADRATURE'
                case['errors_against_quadrature_reference']=errors
                case['diagnostic_limits_precommitted']=DIAGNOSTIC_LIMITS
                case['reference_diagnostic_gate_pass']=all(v<=DIAGNOSTIC_LIMITS[j] for j,v in errors.items())
            else:
                case['reference_kind']='NONE_THREE_EPOCH_CLOUD_INTERNAL_ONLY'
                case['reference_diagnostic_gate_pass']=None
            case['status']='PASS_CLOUD' if max_mc_difference<=radius else 'FAIL_MC_CONDITIONAL_DIAGNOSTIC'
            if case.get('reference_diagnostic_gate_pass') is False:
                case['status']='FAIL_REFERENCE_DIAGNOSTIC'
            case['log_evidence_estimate']=filtering['log_evidence_estimate']
        except (Refusal,BudgetExceeded,NumericInconclusive) as exc:
            case['status']='REFUSED';case['reason']=str(exc)
        case['wall_seconds']=time.monotonic()-started
        total_time+=case['wall_seconds']
        cases.append(case)
    reference=[c for c in cases if c.get('reference_kind')=='INDEPENDENT_TWO_EPOCH_THREE_ORDINAL_NUMERICAL_QUADRATURE']
    empirical_passed=sum(c['status']=='PASS_CLOUD' for c in cases)
    result={'schema':'FFBBP_E3_G_FFBSM_CLOUD_AND_MULTIEPOCH_BOUNDED_CAMPAIGN_V1',
            'claim':'SOFT_ONLY','seed':seed,'reference_cases':reference_cases,'three_epoch_cases':temporal_cases,
            'particles':particles,'sampled_paths':paths,'cases':cases,
            'cloud_passed':sum(c.get('cloud_comparison',{}).get('within_hypothesized_MC_radius') is True for c in cases),
            'reference_diagnostic_passed':sum(c.get('reference_diagnostic_gate_pass') is True for c in cases),
            'reference_diagnostic_failed':sum(c.get('reference_diagnostic_gate_pass') is False for c in cases),
            'refused':sum(c['status']=='REFUSED' for c in cases),
            'final_passed':empirical_passed,'total':len(cases),
            'event_counts':event_counts,
            'max_reference_discrepancy':{name:max((c['errors_against_quadrature_reference'][name] for c in reference),default=None)
                                         for name in DIAGNOSTIC_LIMITS},
            'paired_accuracy_diagnostic':{
                key:{
                    'mean_FFBSm_absolute_discrepancy':(sum(c['errors_against_quadrature_reference'][key] for c in reference)/len(reference) if reference else None),
                    'mean_FFBSi_absolute_discrepancy':(sum(c['sampled_FFBSi_errors_against_reference'][key] for c in reference)/len(reference) if reference else None),
                    'FFBSm_cases_with_lower_absolute_discrepancy':sum(c['marginal_wins_by_error'][key] for c in reference)
                } for key in ('smoothed_cardinality_epoch0','smoothed_field_epoch0','smoothed_cogroup_0_1_epoch0')},
            'total_wall_seconds':total_time,
            'engineering_success':empirical_passed==len(cases),
            'nonclaims':['FFBSm only exact as a backward marginal of represented filtering clouds',
                         'Conditional Monte Carlo Hoeffding radius excludes SMC/filtering approximation bias',
                         'Reference posterior is order-1 numerical quadrature, not certified integration',
                         'Three-epoch study has NO independent complete-history posterior reference',
                         'Synthetic source generator and model remain in-model, not external scientific qualification']}
    if out:write_json(out,result)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--reference-cases',type=int,default=12)
    p.add_argument('--three-epoch-cases',type=int,default=12)
    p.add_argument('--particles',type=int,default=28)
    p.add_argument('--paths',type=int,default=100)
    p.add_argument('--seed',type=int,default=20261013)
    p.add_argument('--out',required=True)
    a=p.parse_args();z=run(reference_cases=a.reference_cases,temporal_cases=a.three_epoch_cases,
                           particles=a.particles,paths=a.paths,seed=a.seed,out=a.out)
    print(json.dumps({k:v for k,v in z.items() if k!='cases'},indent=2))
    raise SystemExit(0 if z['engineering_success'] else 1)
