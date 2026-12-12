#!/usr/bin/env python3
"""S7-D prospective WITHIN-RUN, source-bound synthetic horizon investigation.

Four distinct executable stages: freeze, generate, infer, score. No data
selection/tuning after freeze. `infer` reads observation-only input, never the
sealed generator oracle. Stratified 7-family sampling is *not* IID mixture
risk certification. Source SHA lock is local (not third-party timestamp).
"""
import argparse
import hashlib
import json
import math
import random
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SELF=Path(__file__).resolve()
SOURCE_PATHS=(
 'ffbbp/e7_mechanism_reference.py',
 'ffbbp/e7_s2_probe.py',
 'ffbbp/e7_s4_drifting_calibration.py',
 'ffbbp/e7_s5_reference_integrity.py',
 'ffbbp/e7_s7_d_temporal.py',
 'ffbbp/e7_s7_d_report.py',
 'scripts/e7_s5_independent_generator.py',
 'scripts/e7_s7_d_study.py',
)
FAMILIES=('independent','physical_field','interaction_only','sensor_nuisance',
          'field_plus_interaction','equiv_field','equiv_sensor')
HORIZONS=(8,16)
N_PER_FAMILY=16
BASE_SEED='S7_D_HORIZON_FROZEN_LOCAL_20261014_V1'


def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False,ensure_ascii=True)
def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def filehash(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,x):
    if p.exists():raise RuntimeError('Existing sealed artifact refused: '+p.name)
    p.write_text(json.dumps(x,indent=2,sort_keys=True)+'\n',encoding='utf8')

def manifest():return {s:filehash(ROOT/s) for s in SOURCE_PATHS}

def protocol(directory):
    p=directory/'FROZEN_PROTOCOL.json'
    r=json.loads(p.read_text());g=r['study']
    if r['source_hashes']!=manifest():raise RuntimeError('S7-D source lock violation')
    if (g['horizons']!=list(HORIZONS) or g['cases_per_family_horizon']!=N_PER_FAMILY
        or g['families']!=list(FAMILIES) or g['seed_namespace']!=BASE_SEED
        or g['confirmed_class_definition']!=['physical_field','field_plus_interaction']
        or g['decision_threshold']!=.85):raise RuntimeError('S7-D study settings not frozen')
    return r


def freeze(out):
    out.mkdir(parents=True,exist_ok=True)
    if any(out.iterdir()):raise RuntimeError('freeze requires empty output directory')
    p={'schema':'FFBBP_E7_S7_D_FROZEN_STRATIFIED_SYNTHETIC_HORIZON_V1',
       'source_hashes':manifest(),
       'study':{'horizons':list(HORIZONS),'families':list(FAMILIES),
                'cases_per_family_horizon':N_PER_FAMILY,
                'seed_namespace':BASE_SEED,
                'confirmed_class_definition':['physical_field','field_plus_interaction'],
                'decision_threshold':.85,
                'study_status':'FROZEN_SOURCE_BOUND_WITHIN_RUN_NOT_EXTERNAL_PREREGISTRATION',
                'no_select_after_inspecting_CONFIRM':True,
                'stratified_equal_family_quotas_not_IID_mixture':True,
                'calibration_support':'ORIGINAL_S5_SYNTHETIC_IN_MODEL',
                'no_authentic_reference_or_real_world_certification':True,
                'metrics':['per_horizon_TP','per_horizon_FP','per_horizon_decision_coverage',
                           'per_horizon_definite_error','per_horizon_Brier','per_family_dispositions'],
                'positive_class_definitions':2,'nonfield_family_definitions':5,
                'no_success_gate_or_claim_promotion':True}}
    dump(out/'FROZEN_PROTOCOL.json',p)
    print('FROZEN',filehash(out/'FROZEN_PROTOCOL.json'))


def new_worlds(p):
    # Generator independently constructs the physical stochastic process.
    from e7_s5_independent_generator import sample_world
    pairs=[(n,f,k) for n in HORIZONS for f in FAMILIES for k in range(N_PER_FAMILY)]
    rng=random.Random(int(digest({'protocol':p,'seed':'case_shuffle'})[:16],16))
    rng.shuffle(pairs)
    public=[];oracle=[]
    for i,(n,f,k) in enumerate(pairs):
        case=f'case_{i:04d}'
        spec={'mechanism':f,'physical_memory':1.0,'field_strength':2.3,
              'interaction_strength':1.35,'nuisance_strength':1.8,
              'observable_strength':1.35,'latent_persistence':.84}
        seed=int(digest({'protocol_digest':digest(p),'source_seed':BASE_SEED,
                         'horizon':n,'family':f,'replicate':k})[:16],16)
        observations,truth=sample_world(spec,seed,epochs=n,regime='IN_SUPPORT',
                                         channel_dropout=.10,reference_dropout=.13,witness_dropout=.12)
        public.append({'case_id':case,'horizon':n,'observations':observations})
        oracle.append({'case_id':case,'horizon':n,'truth':truth,'world_seed':seed})
    return public,oracle


def generate(out):
    p=protocol(out)
    if (out/'PUBLIC_OBSERVATIONS.json').exists() or (out/'ORACLE_SCORING_ONLY.json').exists():
        raise RuntimeError('never regenerate/overwrite a frozen horizon cohort')
    pub,truth=new_worlds(p)
    dump(out/'PUBLIC_OBSERVATIONS.json',pub)
    dump(out/'ORACLE_SCORING_ONLY.json',truth)
    dump(out/'GENERATION_RECEIPT.json',{
        'public_sha256':filehash(out/'PUBLIC_OBSERVATIONS.json'),
        'oracle_sha256':filehash(out/'ORACLE_SCORING_ONLY.json'),
        'protocol_sha256':filehash(out/'FROZEN_PROTOCOL.json'),
        'cases':len(pub),'oracle_never_available_to_inference_interface':True,
        'claim':'SOFT_ONLY'})
    print('GENERATED',len(pub),'worlds')


def infer(out):
    # Intentionally does not name, open or parse the oracle path.
    p=protocol(out)
    gen=json.loads((out/'GENERATION_RECEIPT.json').read_text())
    if filehash(out/'PUBLIC_OBSERVATIONS.json')!=gen['public_sha256']:
        raise RuntimeError('public observations changed')
    from ffbbp.e7_s5_reference_integrity import compare_s5
    public=json.loads((out/'PUBLIC_OBSERVATIONS.json').read_text())
    if len(public)!=N_PER_FAMILY*len(FAMILIES)*len(HORIZONS):raise RuntimeError('case count changed')
    results=[]
    for case in public:
        data=compare_s5(case['observations'],threshold=.85)
        results.append({'case_id':case['case_id'],'horizon':case['horizon'],
                        'decision':data['selective_decision'],
                        'p_field':data['physical_field_class_probability'],
                        'model_posterior':data['model_posterior'],
                        'guard_status':data['reference_guard']['status']})
    dump(out/'SEALED_INFERENCE.json',results)
    dump(out/'INFERENCE_SEAL.json',{'schema':'FFBBP_E7_S7_D_OBSERVATIONS_ONLY_INFERENCE_SEAL_V1',
        'source_hashes':p['source_hashes'],'protocol_sha256':filehash(out/'FROZEN_PROTOCOL.json'),
        'observations_sha256':gen['public_sha256'],
        'inference_sha256':filehash(out/'SEALED_INFERENCE.json'),
        'oracle_opened_by_inference':False,'decision_threshold':.85,'claim':'SOFT_ONLY'})
    print('INFERRED',len(results),'worlds; oracle never opened')


def score(out):
    p=protocol(out)
    seal=json.loads((out/'INFERENCE_SEAL.json').read_text())
    if seal['protocol_sha256']!=filehash(out/'FROZEN_PROTOCOL.json') or seal['source_hashes']!=p['source_hashes']:
        raise RuntimeError('invalid inference source seal')
    if seal['inference_sha256']!=filehash(out/'SEALED_INFERENCE.json'):
        raise RuntimeError('inference modified after sealing')
    gen=json.loads((out/'GENERATION_RECEIPT.json').read_text())
    if gen['public_sha256']!=filehash(out/'PUBLIC_OBSERVATIONS.json'):
        raise RuntimeError('public observations changed')
    # Only the post-seal scorer is permitted to read the separate oracle.
    if filehash(out/'ORACLE_SCORING_ONLY.json')!=gen['oracle_sha256']:
        raise RuntimeError('oracle modified after generation')
    truth=json.loads((out/'ORACLE_SCORING_ONLY.json').read_text())
    pred=json.loads((out/'SEALED_INFERENCE.json').read_text())
    if [x['case_id'] for x in pred]!=[y['case_id'] for y in truth]:
        raise RuntimeError('case order or identity mismatch')
    summaries={}
    for n in HORIZONS:
        rows=[(y,pm) for y,pm in zip(truth,pred) if y['horizon']==n]
        pos=0;fp=0;tp=0;definite=0;wrong=0;brier=0.;byfamily={}
        for row,prediction in rows:
            family=row['truth']['true_family']
            is_positive=family in ('physical_field','field_plus_interaction')
            pos+=bool(is_positive)
            decision=prediction['decision']
            detected=decision=='DETECT_FIELD_WITHIN_S5_FINITE_MODEL'
            negative=decision=='NO_STRONG_FIELD_EVIDENCE'
            definite+=int(detected or negative)
            tp+=int(detected and is_positive)
            fp+=int(detected and not is_positive)
            wrong+=int((detected and not is_positive) or (negative and is_positive))
            brier+=(prediction['p_field']-int(is_positive))**2
            entry=byfamily.setdefault(family,{'n':0,'detected':0,'definite':0,'wrong_definite':0})
            entry['n']+=1;entry['detected']+=int(detected)
            entry['definite']+=int(detected or negative)
            entry['wrong_definite']+=int((detected and not is_positive) or (negative and is_positive))
        neg=len(rows)-pos
        if len(rows)!=7*N_PER_FAMILY or pos!=2*N_PER_FAMILY or neg!=5*N_PER_FAMILY:
            raise RuntimeError('frozen class denominators incorrect')
        summaries[str(n)]={'cases':len(rows),'positive':pos,'nonfield':neg,
                          'tp':tp,'fp':fp,'definite':definite,'wrong_definite':wrong,
                          'coverage_descriptive':definite/len(rows),
                          'sensitivity_descriptive':tp/pos,
                          'false_positive_rate_descriptive':fp/neg,
                          'selective_error_descriptive':wrong/definite if definite else None,
                          'brier_descriptive':brier/len(rows),'by_family':byfamily}
    dump(out/'SEALED_SYNTHETIC_HORIZON_SCORE.json',{
        'schema':'FFBBP_E7_S7_D_STRATIFIED_IN_MODEL_SCIENCE_DESCRIPTIVE_ONLY_V1',
        'claim':'SOFT_ONLY', 'source_hashes':p['source_hashes'],
        'source_lock_local_not_external_preregistration':True,
        'protocol_sha256':filehash(out/'FROZEN_PROTOCOL.json'),
        'generation_sha256':filehash(out/'GENERATION_RECEIPT.json'),
        'inference_sha256':seal['inference_sha256'],
        'source_truth_unavailable_during_inference':True,
        'positive_world_denominators_FIXED_QUOTA_NOT_IID_RISK_CERT':True,
        'not_calibrated_independent_physical_sensor':True,
        'no_horizon_or_threshold_retraining':True,
        'no_ood_sensitivity_guarantee':True,
        'no_E3_G_qualification':True,'no_operational_permission':True,
        'by_horizon':summaries})
    print('SCORED',json.dumps({k:{x:v[x] for x in ('tp','fp','definite','wrong_definite')} for k,v in summaries.items()},sort_keys=True))


def main():
    a=argparse.ArgumentParser()
    a.add_argument('stage',choices=('freeze','generate','infer','score'))
    a.add_argument('--out-dir',required=True)
    args=a.parse_args();p=Path(args.out_dir);p.mkdir(parents=True,exist_ok=True)
    {'freeze':freeze,'generate':generate,'infer':infer,'score':score}[args.stage](p)

if __name__=='__main__':main()
