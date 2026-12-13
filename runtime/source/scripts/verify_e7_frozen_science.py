"""E7-S1 source-separated, in-run-frozen *synthetic* mechanisms study.

Sequence is FREEZE => GENERATE => INFER => SCORE. The INFER stage only loads
an observation file; SCORE consumes truth only after the complete scored
inference file exists. No adaptation to confirmation labels is allowed.
"""
from __future__ import annotations
import argparse
from collections import Counter
from hashlib import sha256
from itertools import product
import json, math, pathlib, sys

BASE=pathlib.Path(__file__).resolve().parents[1]
GENERATOR=BASE/'scripts'/'e7_independent_generator.py'
INFER=BASE/'ffbbp'/'e7_mechanism_reference.py'
sys.path.insert(0,str(BASE))
from ffbbp.e7_mechanism_reference import (default_bank, compare_bank,
           FAMILIES, sha, canonical, forward_log_evidence, MEASURE)
from e7_independent_generator import sample_world


def digest_file(path):return sha256(path.read_bytes()).hexdigest()


def dump(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,indent=2,sort_keys=True,ensure_ascii=False,allow_nan=False)+'\n')


def jsonlines(path,rows):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w') as f:
        for x in rows:f.write(canonical(x)+'\n')


def loadlines(path):
    return [json.loads(s) for s in path.read_text().splitlines() if s]


def protocol_spec():
    return {'schema':'FFBBP_E7_S1_FROZEN_PROTOCOL_V1','release':'2.0.0.post2.dev20',
       'date':'2026-10-13','experiment':'TWO_SOURCE_FINITE_MECHANISM_NULLS_IN_MODEL_ONLY',
       'measurement_base':MEASURE,
       'models':[m.to_dict() for m in default_bank()],
       'model_priors':[1/7]*7,
       'physical_field_class':['physical_field','field_plus_interaction'],
       'aliased_causal_claim':['equiv_field','equiv_sensor'],
       'partitions':{'SELECT':{'per_family':8,'seed_domain':'select-v1'},
                     'CONFIRM':{'per_family':64,'seed_domain':'confirm-v1'},
                     'AUDIT':{'per_family':16,'seed_domain':'audit-v1'}},
       'epochs':8,'holdout_start':5,'independent_sensor_dropout':0.10,
       'soft_detection_probability_threshold':0.85,
       'proposal_prestudy':'NO_TRAIN_OR_SELECT_TUNING_FOR_THIS_FIXED_PROTOCOL',
       'predeclared_descriptive_endpoints':['physical_field_class_sensitivity',
             'physical_field_class_false_positive_rate','model_log_score',
             'heldout_mixture_log_predictive_density','heldout_independent_log_predictive_density',
             'binary_class_brier','binary_class_calibration_bins','observational_equivalence_abstention'],
       'engineering_acceptance':['complete_case_accounting','source_oracle_separation',
            'normalized_finite_laws','correct_alias_abstention','exact_model_evidence_replay'],
       'accuracy_gate':'NONE_PREDECLARED_SCOUTING_DIAGNOSTIC_ONLY',
       'independence_limit':'Separate source-code generator, common declared model laws, same investigator, NO external/blinded real study',
       'claim':'SOFT_ONLY'}


def freeze(out):
    out.mkdir(parents=True,exist_ok=True)
    protocol=protocol_spec();locks={'protocol_digest':sha(protocol),
       'inference_source_sha256':digest_file(INFER),
       'generator_source_sha256':digest_file(GENERATOR),
       'runner_source_sha256':digest_file(pathlib.Path(__file__).resolve()),
       'status':'FROZEN_BEFORE_CONFIRMATION','external_trusted_timestamp':False}
    dump(out/'FROZEN_PROTOCOL.json',protocol);dump(out/'PROTOCOL_LOCK.json',locks)
    return locks


def require_lock(out):
    p=json.loads((out/'FROZEN_PROTOCOL.json').read_text())
    lock=json.loads((out/'PROTOCOL_LOCK.json').read_text())
    if sha(p)!=lock['protocol_digest']:raise RuntimeError('precommitted protocol digest mismatch')
    if p!=protocol_spec():raise RuntimeError('precommitted protocol differs from coded profile')
    for key,file in [('inference_source_sha256',INFER),('generator_source_sha256',GENERATOR),
                     ('runner_source_sha256',pathlib.Path(__file__).resolve())]:
        if digest_file(file)!=lock[key]:raise RuntimeError('SOURCE_CHANGED_AFTER_E7_FREEZE: '+key)
    return p,lock


def seed_for(partition,family,index):
    return int.from_bytes(sha256(f'E7-S1-20261013:{partition}:{family}:{index}'.encode()).digest()[:8],'big')


def generated_cases(protocol,part):
    import random
    conf=protocol['partitions'][part]
    rows=[];truth=[]
    for family in FAMILIES:
        model=next(x for x in protocol['models'] if x['mechanism']==family)
        for i in range(conf['per_family']):
            seed=seed_for(part,family,i)
            obs,latent=sample_world(model,seed,epochs=protocol['epochs'],dropout=protocol['independent_sensor_dropout'])
            key=sha({'partition':part,'seed':seed,'protocol':protocol['schema']})[:20]
            rows.append({'case_id':key,'partition':part,'source_sha256':sha(obs),'observations':obs})
            truth.append({'case_id':key,'partition':part,'source_sha256':sha(obs),
                          'ground_truth_model':family,'hidden_history':latent,
                          'seed_oracle_only':seed})
    # Shuffle records without revealing model order to inference.
    ordering=random.Random(seed_for(part,'shuffle',0))
    ordering.shuffle(rows);ordering.shuffle(truth)
    return rows,truth


def generate(out,partition):
    p,_=require_lock(out)
    if partition not in p['partitions']:raise RuntimeError('invalid partition')
    obs_path=out/f'{partition}_OBSERVATIONS_ONLY.jsonl';oracle_path=out/f'{partition}_ORACLE_RESTRICTED.jsonl'
    if obs_path.exists() or oracle_path.exists():raise RuntimeError('source partition already written; no reset')
    obs,truth=generated_cases(p,partition)
    jsonlines(obs_path,obs);jsonlines(oracle_path,truth)
    receipt={'partition':partition,'cases':len(obs),'observed_file_sha256':digest_file(obs_path),
             'oracle_file_sha256':digest_file(oracle_path),'independent_seed_count':len({q['seed_oracle_only'] for q in truth}),
             'no_oracle_in_observation_file':all('ground_truth_model' not in r and 'hidden_history' not in r and 'seed_oracle_only' not in r for r in obs)}
    dump(out/f'{partition}_ACQUISITION_RECEIPT.json',receipt)
    return receipt


def infer(out,partition):
    p,_=require_lock(out)
    in_path=out/f'{partition}_OBSERVATIONS_ONLY.jsonl'
    out_path=out/f'{partition}_INFERENCE_ONLY.jsonl'
    if out_path.exists():raise RuntimeError('inference already completed; no rewrite or retuning')
    rows=loadlines(in_path)
    if digest_file(in_path)!=json.loads((out/f'{partition}_ACQUISITION_RECEIPT.json').read_text())['observed_file_sha256']:
        raise RuntimeError('observation hash changed since acquisition')
    results=[]
    for r in rows:
        if set(r)!={'case_id','partition','source_sha256','observations'}:raise RuntimeError('oracle data leaked into inference records')
        if r['partition']!=partition or sha(r['observations'])!=r['source_sha256']:
            raise RuntimeError('source identity changed')
        v=compare_bank(r['observations'],holdout_start=p['holdout_start'])
        if v['reference_measure']!=p['measurement_base']:raise RuntimeError('measure mismatch')
        results.append({'case_id':r['case_id'],'source_sha256':r['source_sha256'],
            'inference':v})
    jsonlines(out_path,results)
    digest=digest_file(out_path)
    dump(out/f'{partition}_INFERENCE_SEAL.json',{
        'partition':partition,'cases':len(results),'source_digest':digest_file(in_path),
        'inference_digest':digest,'oracle_opened_for_inference':False,
        'no_refit':True,'claim':'SOFT_ONLY'})
    return {'cases':len(results),'inference_digest':digest}


def wilson(success,n,z=1.959963984540054):
    if n==0:return {'n':0,'events':0,'interval_95':None}
    q=success/n;d=1+z*z/n
    center=(q+z*z/(2*n))/d
    half=z*math.sqrt(q*(1-q)/n+z*z/(4*n*n))/d
    return {'n':n,'events':success,'rate':q,'interval_95':[max(0,center-half),min(1,center+half)]}


def score(out,partition):
    p,_=require_lock(out)
    seal=json.loads((out/f'{partition}_INFERENCE_SEAL.json').read_text())
    infpath=out/f'{partition}_INFERENCE_ONLY.jsonl'
    oracle_path=out/f'{partition}_ORACLE_RESTRICTED.jsonl'
    if digest_file(infpath)!=seal['inference_digest']:raise RuntimeError('unsealed inference changed')
    acquisition=json.loads((out/f'{partition}_ACQUISITION_RECEIPT.json').read_text())
    if digest_file(oracle_path)!=acquisition['oracle_file_sha256']:
        raise RuntimeError('heldout truth changed')
    scores=loadlines(infpath)
    labels=loadlines(oracle_path)
    byid={r['case_id']:r for r in labels}
    if len(byid)!=len(labels) or len(scores)!=len(labels):raise RuntimeError('incomplete source/truth partition')
    npos=nneg=tp=fp=0
    outcomes=[];family_counts=Counter()
    for row in scores:
        key=row['case_id'];truth=byid[key]
        if row['source_sha256']!=truth['source_sha256']:raise RuntimeError('source truth mismatch')
        fam=truth['ground_truth_model'];family_counts[fam]+=1
        positive=fam in p['physical_field_class']
        prob=row['inference']['structural_claims']['physical_field_response_class']
        if positive:npos+=1
        else:nneg+=1
        hit=prob>=p['soft_detection_probability_threshold']
        if positive and hit:tp+=1
        if not positive and hit:fp+=1
        probs=row['inference']['model_probabilities']
        aliases=row['inference']['structural_claims']['equivalent_alias_conditional_probability']
        if abs(aliases[0]-.5)>1e-12 or abs(aliases[1]-.5)>1e-12:
            raise RuntimeError('observable equivalent alias not abstaining')
        outcomes.append({'case_id':key,'true_family':fam,'p_physical_field':prob,
            'soft_field_threshold_crossed':hit,'brier_physical_field':(prob-int(positive))**2,
            'log_probability_of_generating_model':math.log(max(probs[fam]['posterior_model_probability'],1e-300)),
            'heldout_mixture_log_predictive_density':row['inference']['no_refit_heldout_log_predictive_density'],
            'heldout_independent_log_predictive_density':row['inference']['null_independent_heldout_log_predictive_density'],
            'alias_label':'NOT_IDENTIFIABLE'})
    if set(x['case_id'] for x in outcomes)!=set(byid):raise RuntimeError('not all oracle cases accounted')
    bins=[]
    for k in range(5):
        a=[x for x in outcomes if k/5<=x['p_physical_field']<((k+1)/5 if k<4 else 1.0000000001)]
        bins.append({'range':[k/5,(k+1)/5], 'n':len(a),
             'mean_predicted':math.fsum(x['p_physical_field'] for x in a)/len(a) if a else None,
             'actual_positive_fraction':sum(x['true_family'] in p['physical_field_class'] for x in a)/len(a) if a else None})
    summary={'status':'E7_S1_COMPLETED_SOURCE_SEPARATED_FINITE_SYNTHETIC_STUDY',
      'partition':partition,'frozen_protocol_digest':sha(p),'inference_sha256':seal['inference_digest'],
      'observations_sha256':seal['source_digest'],'oracle_sha256':acquisition['oracle_file_sha256'],
      'cases':len(outcomes),'by_generating_family':dict(sorted(family_counts.items())),
      'field_response_sensitivity_descriptive_wilson_95':wilson(tp,npos),
      'field_response_false_positive_descriptive_wilson_95':wilson(fp,nneg),
      'physical_field_brier_mean':math.fsum(x['brier_physical_field'] for x in outcomes)/len(outcomes),
      'mean_log_probability_true_model':math.fsum(x['log_probability_of_generating_model'] for x in outcomes)/len(outcomes),
      'mean_heldout_mixture_log_score':math.fsum(x['heldout_mixture_log_predictive_density'] for x in outcomes)/len(outcomes),
      'mean_heldout_independent_null_log_score':math.fsum(x['heldout_independent_log_predictive_density'] for x in outcomes)/len(outcomes),
      'five_predeclared_calibration_bins':bins,
      'equivalent_pair_conditional_abstention':all(x['alias_label']=='NOT_IDENTIFIABLE' for x in outcomes),
      'selection_or_refit_on_CONFIRM':False,'accuracy_gate':'NO_SCIENTIFIC_POWER_GATE_PREDECLARED',
      'scientific_claim':'SOFT_ONLY_IN_MODEL_GENERATOR_STUDY_NOT_EXTERNAL_VALIDATION',
      'limits':['only two known binary channels; no uncertain associations or Gaussian multi-return',
        'generator is independently coded but follows same predeclared finite model laws',
        'no externally blinded source/data administrator or trusted preregistration',
        'Wilson intervals describe within-generator trial rate, not real-world population',
        'exactly equivalent causal labels are observationally unidentifiable']}
    dump(out/f'{partition}_SCIENCE_SUMMARY.json',summary)
    jsonlines(out/f'{partition}_SCORING_ORACLE_ONLY.jsonl',outcomes)
    return summary


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=pathlib.Path,required=True)
    parser.add_argument('--step',choices=['freeze','generate','infer','score'],required=True)
    parser.add_argument('--partition',choices=['SELECT','CONFIRM','AUDIT'],default='CONFIRM')
    args=parser.parse_args()
    if args.step=='freeze':res=freeze(args.out)
    elif args.step=='generate':res=generate(args.out,args.partition)
    elif args.step=='infer':res=infer(args.out,args.partition)
    else:res=score(args.out,args.partition)
    print(json.dumps(res,sort_keys=True,allow_nan=False))

if __name__=='__main__':main()
