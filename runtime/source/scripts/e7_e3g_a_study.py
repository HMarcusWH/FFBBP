#!/usr/bin/env python3
"""Locally frozen source-separated conditional E3/G selected-return micro-study.

This study does not sample interacting-group trajectory priors, does not use
trusted external data, and never makes a physical mechanism decision.
"""
import argparse,hashlib,json,math,random,sys
from pathlib import Path
from dataclasses import asdict
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ffbbp.common import digest
from ffbbp.gaussian_group_bridge import demo_model
from ffbbp.gaussian_multisensor_reference import GaussianPhysicalEpoch,GaussianSensorOpportunity
from ffbbp.e7_e3g_selected_gaussian import (SelectedGaussianEpoch,SelectedGaussianProfile,
  SelectedSensorProfile,compare_fixed_world_paths)

OUT=ROOT/'evidence/e7_e3g_a_selected_returns'
SEED=730142
CASE_REGIMES=('COMPLETE_INDEPENDENT','CORRELATED_COMPLETE','CORRELATED_SELECTED','EXOGENOUS_UNAVAILABLE')
VERSION='FFBBP_E7_E3G_A_LOCALLY_FROZEN_CONDITIONAL_SELECTION_V1'


def j(x):return json.dumps(x,indent=2,sort_keys=True,ensure_ascii=False)+'\n'
def write(path,value):path.write_text(j(value))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def paths():
    return {'EMPTY_WORLD':[((0,0,(),()),()),((1,0,(),()),())],
            'ONE_ENTITY_WORLD':[((0,1,((0,0,(.4,.6)),),((0,),)),((0,0),)),
                                ((1,1,((0,0,(.4,.6)),),((0,),)),((0,0),))]}
def zero_profile():return SelectedGaussianProfile(0.,{s:SelectedSensorProfile(0.,(0.,),1.,1.) for s in ('A','B')})
def corr_profile(complete=False):return SelectedGaussianProfile(.65,{
    'A':SelectedSensorProfile(.35,(.13,),1. if complete else .88,1. if complete else .48),
    'B':SelectedSensorProfile(.30,(-.08,),1. if complete else .92,1. if complete else .42)})
def poisson(rng,rate):
    if not 0<=rate<100:raise AssertionError(rate)
    prob=math.exp(-rate);v=1.;k=0
    while v>prob:v*=rng.random();k+=1
    return k-1

def selected_observation(model,truth_path,regime,case):
    """Direct conditionally Poisson-Gaussian generator; does not call new likelihood."""
    rng=random.Random(SEED+case*7193)
    profile=zero_profile() if regime=='COMPLETE_INDEPENDENT' else corr_profile(regime=='CORRELATED_COMPLETE')
    output=[]
    for t,world in enumerate(truth_path):
        rho=profile.shared_state_probability;u=rng.random()
        sign=0 if u<1-rho else (-1 if u<1-rho/2 else 1)
        missing=[];ops=[]
        for sid in ('A','B'):
            p=profile.sensors[sid]
            status='ACTIVE'
            if regime=='EXOGENOUS_UNAVAILABLE' and (t+case+ord(sid))%3==0:status='UNAVAILABLE'
            marks=[]
            if status=='ACTIVE':
                sensor=model.observation.sensors[sid]
                gain=1+sign*p.relative_count_gain
                cat=[(float(sensor['clutter_rate']),sensor['clutter_mean'],sensor['clutter_covariance'])]
                cat.extend((rate,sensor['means'][z],sensor['covariances'][z]) for _,z,rate in model.target_rates(world,sid))
                for baseline,mean,covar in cat:
                    for _ in range(poisson(rng,baseline*gain)):
                        marks.append((rng.gauss(float(mean[0])+sign*p.mark_bias[0],math.sqrt(float(covar[0,0]))),))
                report=p.report_empty if not marks else p.report_nonempty
                if rng.random()>report:
                    status='UNAVAILABLE';missing.append(sid);marks=[]
            raw=digest(['E3G-A test only',case,t,sid])
            ops.append(GaussianSensorOpportunity(t,sid,f'E3G_A_CASE{case}_T{t}_{sid}',raw,t+.5,tuple(marks),status,
                raw_origin_sha256=digest(['E3G-A ROOT',case,t,sid]),calibration_id='synthetic-not-authenticated'))
        output.append(SelectedGaussianEpoch(GaussianPhysicalEpoch(t,float(t),float(t+1),tuple(ops)),tuple(missing)))
    return output,profile

def freeze(out):
    out.mkdir(parents=True,exist_ok=True)
    model=demo_model(max_live=1,max_ever_born=1)
    world_paths=paths()
    manifest={'schema':VERSION,'claim':'SOFT_ONLY','seed':SEED,'regimes':list(CASE_REGIMES),
              'reps_per_world_regime':4,'epochs':2,'conditional_worlds':['EMPTY_WORLD','ONE_ENTITY_WORLD'],
              'no_true_G_transition_or_population_prior_integrated':True,
              'no_external_preregistration_or_source_authenticity':True,
              'source_hashes':{p:sha(ROOT/p) for p in
                ['ffbbp/e7_e3g_selected_gaussian.py','scripts/e7_e3g_a_study.py',
                 'scripts/verify_e7_e3g_a_independent.py']}}
    write(out/'FROZEN_PROTOCOL.json',manifest)
    public=[];oracle=[];case=0
    for regime in CASE_REGIMES:
        for truth in ('EMPTY_WORLD','ONE_ENTITY_WORLD'):
            for rep in range(4):
                observed,p=selected_observation(model,world_paths[truth],regime,case)
                pub={'case_id':f'CASE_{case:02d}','schema':'FFBBP_E7_E3G_A_CONDITIONAL_INPUT_V1',
                     'research_claim':'SOFT_ONLY','model':model.to_dict(),
                     'profile':p.to_dict(),
                     'world_paths':world_paths,
                     'epochs':[o.to_dict() for o in observed]}
                public.append(pub);oracle.append({'case_id':pub['case_id'],'hidden_truth':truth,'regime':regime,
                                                 'test_only_generator_seed':SEED+case*7193})
                case+=1
    write(out/'PUBLIC_OBSERVATIONS.json',public)
    write(out/'_ORACLE_PRIVATE_GENERATED.json',oracle)
    write(out/'GENERATION_RECEIPT.json',{'schema':VERSION,'cases':len(public),
             'public_sha256':sha(out/'PUBLIC_OBSERVATIONS.json'),'oracle_sha256':sha(out/'_ORACLE_PRIVATE_GENERATED.json'),
             'no_independent_physical_data':True})
    infer=[]
    for pub in public:
        e=[SelectedGaussianEpoch.from_dict(x) for x in pub['epochs']]
        path={k:v for k,v in world_paths.items()}
        res=compare_fixed_world_paths(model,path,e,SelectedGaussianProfile.from_dict(pub['profile']))
        infer.append({'case_id':pub['case_id'],'score':res['equal_prior_conditional_one_entity_weight'],
                      'conditional_evidences':res['conditional_world_likelihoods'],'decision':res['decision']})
    write(out/'SEALED_INFERENCE.json',infer)
    write(out/'INFERENCE_SEAL.json',{'sha256':sha(out/'SEALED_INFERENCE.json'),
                                   'observation_sha256':sha(out/'PUBLIC_OBSERVATIONS.json'),
                                   'oracle_truth_used_in_inference':False})
    sealed=json.loads((out/'INFERENCE_SEAL.json').read_text())
    assert sealed['sha256']==sha(out/'SEALED_INFERENCE.json')
    truth=json.loads((out/'_ORACLE_PRIVATE_GENERATED.json').read_text())
    by_regime={}
    for data,ref in zip(infer,truth):
        assert data['case_id']==ref['case_id']
        r=by_regime.setdefault(ref['regime'],{'cases':0,'mean_equal_prior_conditional_one_entity_weight':0.,
               'truly_one_entity_cases':0,'conditional_scores_above_half':0})
        r['cases']+=1
        r['truly_one_entity_cases']+=int(ref['hidden_truth']=='ONE_ENTITY_WORLD')
        r['conditional_scores_above_half']+=int(data['score']>0.5)
        r['mean_equal_prior_conditional_one_entity_weight']+=data['score']
    for d in by_regime.values():d['mean_equal_prior_conditional_one_entity_weight']/=d['cases']
    write(out/'ORACLE_SCORING_ONLY.json',{'schema':VERSION,'research_claim':'SOFT_ONLY',
          'no_field_decisions':True,'not_scientific_power_or_confusion_matrix':True,
          'fixed_quota_conditional_not_G_population_law':True,'results':by_regime})
    write(out/'FROZEN_STUDY_SCORE.json',{'schema':VERSION,'claim':'SOFT_ONLY','cases':case,
         'regimes':by_regime,'no_G_population_prior_or_trajectories_inferred':True,
         'real_sensor_qualification':False,'no_E7_detection_transfer':True})
    print('PASS freeze',case,'test-only conditionally generated cases')

FILES=['FROZEN_PROTOCOL.json','PUBLIC_OBSERVATIONS.json','_ORACLE_PRIVATE_GENERATED.json','GENERATION_RECEIPT.json',
       'SEALED_INFERENCE.json','INFERENCE_SEAL.json','ORACLE_SCORING_ONLY.json','FROZEN_STUDY_SCORE.json']
def replay(out):
    before={f:(out/f).read_bytes() for f in FILES}
    freeze(out)
    for f in FILES:assert (out/f).read_bytes()==before[f],f
    print('PASS byte-identical',len(FILES),'stage artifacts')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--stage',choices=['freeze','replay'],required=True)
    p.add_argument('--out',default=str(OUT));args=p.parse_args()
    (freeze if args.stage=='freeze' else replay)(Path(args.out))
