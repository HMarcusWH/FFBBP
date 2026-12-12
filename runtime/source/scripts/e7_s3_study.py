"""E7-S3: controlled calibration-uncertainty study, immutable stage protocol.
Run develop -> freeze -> generate -> infer -> score; never rerun or retune
CONFIRM. An independent generator hides true per-world reliability in oracle.
All scientific conclusions are finite in-model SOFT_ONLY.
"""
from __future__ import annotations
import argparse,hashlib,json,math,pathlib,random,sys
from collections import Counter
BASE=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE))
sys.path.insert(0,str(BASE/'scripts'))
from ffbbp.e7_mechanism_reference import FAMILIES,default_bank,canonical,sha
from ffbbp.e7_s2_probe import compare_s2
from ffbbp.e7_s3_calibration import (compare_s3,PROBE_GAINS,ENV_GAINS,PROBE_PRIOR,ENV_PRIOR,
                                     THRESHOLD,MIN_CALIBRATION_CLASS_PROB,S3_MEASURE)

POSITIVE=('physical_field','field_plus_interaction')
SOURCES={
 'base_law':BASE/'ffbbp'/'e7_mechanism_reference.py',
 'S2_law':BASE/'ffbbp'/'e7_s2_probe.py',
 'S2_independent_generator':BASE/'scripts'/'e7_s2_independent_generator.py',
 'S3_inference':BASE/'ffbbp'/'e7_s3_calibration.py',
 'S3_independent_generator':BASE/'scripts'/'e7_s3_independent_generator.py',
 'S3_complete_history':BASE/'ffbbp'/'e7_s3_history_oracle.py',
 'S3_runner':pathlib.Path(__file__).resolve(),
}


def digest(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()

def put(path,v):
    if path.exists():raise RuntimeError('immutable staged record already exists: '+str(path))
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(v,sort_keys=True,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf8')

def rows_put(path,rows):
    if path.exists():raise RuntimeError('immutable staged records already exist: '+str(path))
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',encoding='utf8') as f:
        for r in rows:f.write(canonical(r)+'\n')

def rows_read(path):return [json.loads(s) for s in path.read_text(encoding='utf8').splitlines() if s]

def spec():
    return {
       'schema':'FFBBP_E7_S3_GLOBAL_SENSOR_CALIBRATION_PRECONFIRM_PROTOCOL_V1',
       'release':'2.0.0.post2.dev22','date':'2026-10-14',
       'motivation':'Exploratory S2 postconfirm stress showed sensitivity fell when assumed and true sensor gains diverged. S2 CONFIRM is previously viewed; S3 is new simulation and model law.',
       'reference_measure':S3_MEASURE,'original_bank':[m.to_dict() for m in default_bank()],
       'model_prior':[1/7]*7,'positive_families':list(POSITIVE),
       'calibration_grid':{'physical_probe_gain':list(PROBE_GAINS),'environment_monitor_gain':list(ENV_GAINS),
                           'probe_prior':list(PROBE_PRIOR),'environment_prior':list(ENV_PRIOR),
                           'sampled_once_per_world':True,'global_nuisance_inference':True},
       'epochs':20,'holdout_start':12,
       'dropout':{'channels':.10,'physical_probes':.08,'environment_probe':.10},
       'threshold':THRESHOLD,'conditional_min_threshold':MIN_CALIBRATION_CLASS_PROB,
       'primary_rule':'DETECT_FIELD if P(field|all data) >= threshold AND minimum over declared fixed global calibration scenarios of P(field|all data,gains) >= conditional_min_threshold; ABSTAIN on calibration sensitivity; do not merge with other decisions',
       'partitions':{'TRAIN':{'per_family':16},'SELECT':{'per_family':24},
                     'CONFIRM':{'per_family':64},'AUDIT':{'per_family':32}},
       'deterministic_seed':'SHA256 E7-S3 NEW partition family ordinal + protocol digest; distinct from E7-S1/S2 and no reused confirmations',
       'endpoints':['guarded true positive/false positive with Wilson descriptive intervals',
                    'posterior-only sensitivity/false positives','abstention cases and rates by truth',
                    'Brier for posterior field class','no-refit heldout mixture log score',
                    'S2 fixed gain baseline on SAME NEW worlds',
                    'true calibration grid cell posterior mass, without implying external calibration',
                    'per calibration-gain strata','observational equivalence refusal','stage replay hash identity'],
       'engineering_gates':{'source_and_oracle_separation':True,'all_cases_accounted':True,
                            'alias_conditional_deviation_max':1e-12,
                            'likelihood_oracle_max_abs_log_difference':1e-10},
       'scientific_gate_examples_NOT_guaranteed':{'guarded_sensitivity_wilson_lower_min':.40,
                            'guarded_false_positive_wilson_upper_max':.065,
                            'mean_field_brier_max':.15},
       'stress_partition':{'scenario':'LOWER_CONTINUOUS_GAINS_OUTSIDE_GRID',
                           'true_physical_probe_gain':.85,'true_environment_gain':.45,
                           'per_family':32,'classification':'OOD_SEPARATE_DIAGNOSTIC_NOT_CONFIRM'},
       'AUDIT':'RESERVED_NOT_RUN',
       'known_prior_studies':['E7-S1 original two-channel 0/128 sensitivity','E7-S2 calibrated 220/256 sensitivity and OOD collapse'],
       'claim_ceiling':'SOFT_ONLY', 'not_external_admin':True,
       'no_E3G_gaussian_transfer':True,'no_causal_identification':True,
       'external_timestamp_attestation':False,
    }


def seed(part,fam,i,pr):
    return int.from_bytes(hashlib.sha256(f'E7-S3-NEW-SEED:{sha(pr)}:{part}:{fam}:{i}'.encode()).digest()[:8],'big')


def makecases(part,n,pr,ood=False):
    # Simulator imported ONLY by truth generation, never by inference stage.
    from e7_s3_independent_generator import sample_calibrated_world
    from e7_s2_independent_generator import sample_world
    obs=[];oracle=[]
    grid=pr['calibration_grid'];dropout=pr['dropout']
    for m in default_bank():
        for i in range(n):
            sv=seed(part,m.mechanism,i,pr)
            if ood:
                o,hidden=sample_world(m.to_dict(),sv,epochs=pr['epochs'],
                                      probe_gain=pr['stress_partition']['true_physical_probe_gain'],
                                      environment_gain=pr['stress_partition']['true_environment_gain'],
                                      channel_dropout=dropout['channels'],probe_dropout=dropout['physical_probes'],
                                      environment_dropout=dropout['environment_probe'])
                t={'true_probe_gain':pr['stress_partition']['true_physical_probe_gain'],
                   'true_environment_gain':pr['stress_partition']['true_environment_gain'],
                   'true_family':m.mechanism,'oracle_hidden_history':hidden,
                   'calibration_outside_support':True}
            else:
                o,t=sample_calibrated_world(m.to_dict(),sv,epochs=pr['epochs'],dropout=dropout,
                    probe_gains=grid['physical_probe_gain'],env_gains=grid['environment_monitor_gain'],
                    probe_prior=grid['probe_prior'],env_prior=grid['environment_prior'])
            cid=sha({'study':'E7-S3','part':part,'family':m.mechanism,'idx':i,'source':sha(o)})[:28]
            obs.append({'case_id':cid,'partition':part,'source_digest':sha(o),'observations':o})
            oracle.append({'case_id':cid,'source_digest':sha(o),'oracle':t,'seed_oracle_only':sv})
    random.Random(seed(part,'shuffle-observed',0,pr)).shuffle(obs)
    random.Random(seed(part,'shuffle-oracle',0,pr)).shuffle(oracle)
    return obs,oracle


def prediction(obs,pr):
    return compare_s3(obs,holdout_start=pr['holdout_start'],
                      threshold=pr['threshold'],min_calibration_class_prob=pr['conditional_min_threshold'])


def rates(records,mode):
    positive=sum(r['positive'] for r in records)
    negative=len(records)-positive
    field=sum(r['positive'] and r[mode] for r in records)
    false=sum(not r['positive'] and r[mode] for r in records)
    return {'positives':positive,'negatives':negative,'true_positive':field,'false_positive':false,
      'sensitivity':field/positive,'false_positive_rate':false/negative,
      'sensitivity_wilson95':wilson(field,positive),'false_positive_wilson95':wilson(false,negative)}


def wilson(k,n,z=1.959963984540054):
    p=k/n;den=1+z*z/n
    center=(p+z*z/(2*n))/den
    half=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return [max(0,center-half), min(1,center+half)]


def summarize_scoring(observations,oracles,pr, *, fixed_baseline=True):
    byid={v['case_id']:v for v in oracles}
    if len(byid)!=len(oracles) or len(observations)!=len(byid):raise RuntimeError('invalid / duplicate source-oracle case IDs')
    results=[]
    for source in observations:
        if set(source)!={'case_id','partition','source_digest','observations'} or sha(source['observations'])!=source['source_digest']:
            raise RuntimeError('bad observation-only source schema')
        oracle=byid.pop(source['case_id'])
        if oracle['source_digest']!=source['source_digest']:raise RuntimeError('oracle/source digest mismatch')
        infer=prediction(source['observations'],pr)
        pos=oracle['oracle']['true_family'] in POSITIVE
        fixed=compare_s2(source['observations'])['physical_field_class_probability'] if fixed_baseline else None
        p=infer['physical_field_class_probability']
        results.append({'case_id':source['case_id'],'true_family':oracle['oracle']['true_family'],
          'positive':pos, 'prob':p, 'detect_guarded':infer['selective_decision']=='DETECT_FIELD_WITHIN_FINITE_MODEL',
          'detect_posterior_only':p>=pr['threshold'],
          'decision':infer['selective_decision'],
          'conditional_min':infer['calibration_conditional_class_probability_range'][0],
          'brier':(p-int(pos))**2,
          'fixed_gain_S2_prob':fixed,
          'true_probe_gain_oracle_only':oracle['oracle']['true_probe_gain'],
          'true_environment_gain_oracle_only':oracle['oracle']['true_environment_gain'],
          'true_gain_grid_cell_posterior_mass':next((v['probability'] for v in infer['calibration_grid']
             if v['probe_gain']==oracle['oracle']['true_probe_gain'] and
                v['environment_gain']==oracle['oracle']['true_environment_gain']),None),
          'heldout_mixture_log_score':infer['heldout_mixture_log_score'],
          'heldout_null_log_score':infer['heldout_null_log_score']})
    if byid:raise RuntimeError('unmatched oracle/source records')
    return results


def aggregate(records,pr):
    n=len(records)
    guarded=rates(records,'detect_guarded');plain=rates(records,'detect_posterior_only')
    fixed=rates([dict(r,detect_fixed=(r['fixed_gain_S2_prob'] is not None and r['fixed_gain_S2_prob']>=pr['threshold'])) for r in records],'detect_fixed')
    counts=Counter(r['decision'] for r in records)
    def mean(field):return math.fsum(r[field] for r in records)/n
    subset={}
    for pg in pr['calibration_grid']['physical_probe_gain']:
        for eg in pr['calibration_grid']['environment_monitor_gain']:
            l=[r for r in records if r['true_probe_gain_oracle_only']==pg and r['true_environment_gain_oracle_only']==eg]
            if l:
                subset[f'{pg},{eg}']={'n':len(l),'positive':sum(r['positive'] for r in l),
                                     'guarded_hits':sum(r['positive'] and r['detect_guarded'] for r in l),
                                     'guarded_false':sum(not r['positive'] and r['detect_guarded'] for r in l)}
    gates=pr['scientific_gate_examples_NOT_guaranteed']
    tests={
      'guarded_sensitivity_Wilson_lower':guarded['sensitivity_wilson95'][0]>=gates['guarded_sensitivity_wilson_lower_min'],
      'guarded_false_positive_Wilson_upper':guarded['false_positive_wilson95'][1]<=gates['guarded_false_positive_wilson_upper_max'],
      'field_Brier':mean('brier')<=gates['mean_field_brier_max']}
    return {'cases':n,'per_family':dict(sorted(Counter(r['true_family'] for r in records).items())),
      'guarded':guarded,'posterior_only':plain,'fixed_calibrated_S2_baseline_on_same_worlds':fixed,
      'decision_counts':dict(counts),'brier_mean':mean('brier'),
      'mean_heldout_mixture_log_score':mean('heldout_mixture_log_score'),
      'mean_heldout_null_log_score':mean('heldout_null_log_score'),
      'mean_true_gain_grid_cell_posterior_mass':math.fsum(r['true_gain_grid_cell_posterior_mass'] for r in records if r['true_gain_grid_cell_posterior_mass'] is not None)/sum(r['true_gain_grid_cell_posterior_mass'] is not None for r in records) if any(r['true_gain_grid_cell_posterior_mass'] is not None for r in records) else None,
      'true_gain_strata':subset,'predeclared_research_gates':tests,'all_predeclared_research_gates_pass':all(tests.values()),
      'calibration_uncertainty_is_model_internal':True,'claim':'SOFT_ONLY'}


def develop(out):
    pr=spec()
    if (out/'SELECT_DEVELOPMENT.json').exists() or (out/'FROZEN_PROTOCOL.json').exists():raise RuntimeError('already developed/frozen')
    report={'status':'TRAIN_SELECT_ONLY_NO_CONFIRMATION','protocol_candidate_sha256':sha(pr),'partitions':{},
            'S1_and_S2_confirmations_are_previously_VIEWED':True}
    for part in ('TRAIN','SELECT'):
        observed,oracle=makecases(part,pr['partitions'][part]['per_family'],pr)
        scored=summarize_scoring(observed,oracle,pr)
        rows_put(out/f'{part}_OBSERVATIONS_ONLY.jsonl',observed)
        rows_put(out/f'{part}_ORACLE_RESTRICTED.jsonl',oracle)
        rows_put(out/f'{part}_SCORING_DEVELOPMENT.jsonl',scored)
        report['partitions'][part]=aggregate(scored,pr)
    put(out/'SELECT_DEVELOPMENT.json',report)
    return report


def freeze(out):
    pr=spec()
    if (out/'FROZEN_PROTOCOL.json').exists() or (out/'PROTOCOL_LOCK.json').exists():raise RuntimeError('cannot refreeze')
    development=json.loads((out/'SELECT_DEVELOPMENT.json').read_text())
    if development['protocol_candidate_sha256']!=sha(pr):raise RuntimeError('development/protocol mismatch')
    lock={'schema':'FFBBP_E7_S3_LOCAL_PRECONFIRM_SOURCE_LOCK_V1',
       'protocol_sha256':sha(pr),'development_file_sha256':digest(out/'SELECT_DEVELOPMENT.json'),
       'source_sha256':{k:digest(v) for k,v in SOURCES.items()},
       'before_S3_CONFIRM_generated':True,'external_trusted_timestamp':False,
       'no_prior_CONFIRM_used_as_NEW_CONFIRM':True}
    put(out/'FROZEN_PROTOCOL.json',pr)
    put(out/'PROTOCOL_LOCK.json',lock)
    return lock


def check(out):
    pr=json.loads((out/'FROZEN_PROTOCOL.json').read_text())
    lock=json.loads((out/'PROTOCOL_LOCK.json').read_text())
    if pr!=spec() or sha(pr)!=lock['protocol_sha256'] or digest(out/'SELECT_DEVELOPMENT.json')!=lock['development_file_sha256']:
        raise RuntimeError('frozen S3 protocol/development altered')
    for k,v in SOURCES.items():
        if digest(v)!=lock['source_sha256'][k]:raise RuntimeError('frozen S3 source altered: '+k)
    return pr


def generate(out,partition='CONFIRM'):
    pr=check(out)
    if partition!='CONFIRM':raise RuntimeError('AUDIT reserved: generate ONLY fresh S3 CONFIRM')
    a,b=makecases(partition,pr['partitions']['CONFIRM']['per_family'],pr)
    rows_put(out/'CONFIRM_OBSERVATIONS_ONLY.jsonl',a)
    rows_put(out/'CONFIRM_ORACLE_RESTRICTED.jsonl',b)
    rec={'cases':len(a),'observations_sha256':digest(out/'CONFIRM_OBSERVATIONS_ONLY.jsonl'),
         'oracle_sha256':digest(out/'CONFIRM_ORACLE_RESTRICTED.jsonl'),
         'truth_separate_from_inference_sources':True,
         'source_digest_per_case_present':True}
    put(out/'CONFIRM_ACQUISITION_RECEIPT.json',rec)
    return rec


def infer(out,partition='CONFIRM'):
    pr=check(out)
    if partition!='CONFIRM':raise RuntimeError('only new S3 CONFIRM admitted')
    source=out/'CONFIRM_OBSERVATIONS_ONLY.jsonl'
    original=json.loads((out/'CONFIRM_ACQUISITION_RECEIPT.json').read_text())
    if original['observations_sha256']!=digest(source):raise RuntimeError('admitted source tampered')
    records=rows_read(source)
    if len(records)!=pr['partitions']['CONFIRM']['per_family']*7:raise RuntimeError('incomplete observed confirm')
    predictions=[]
    for r in records:
        if set(r)!={'case_id','partition','source_digest','observations'} or r['partition']!='CONFIRM' or sha(r['observations'])!=r['source_digest']:
            raise RuntimeError('forbidden truth/role in inference input')
        predictions.append({'case_id':r['case_id'],'source_digest':r['source_digest'],
                             'inference':prediction(r['observations'],pr),
                             'fixed_S2_baseline':compare_s2(r['observations'])['physical_field_class_probability']})
    rows_put(out/'CONFIRM_INFERENCE_ONLY.jsonl',predictions)
    seal={'cases':len(predictions),'observation_sha256':digest(source),
          'inference_sha256':digest(out/'CONFIRM_INFERENCE_ONLY.jsonl'),
          'oracle_truth_read_by_inference':False,'no_refit':True}
    put(out/'CONFIRM_INFERENCE_SEAL.json',seal)
    return seal


def score(out,partition='CONFIRM'):
    pr=check(out)
    if partition!='CONFIRM':raise RuntimeError('only CONFIRM score')
    seal=json.loads((out/'CONFIRM_INFERENCE_SEAL.json').read_text())
    rec=json.loads((out/'CONFIRM_ACQUISITION_RECEIPT.json').read_text())
    if seal['inference_sha256']!=digest(out/'CONFIRM_INFERENCE_ONLY.jsonl') or rec['oracle_sha256']!=digest(out/'CONFIRM_ORACLE_RESTRICTED.jsonl'):
        raise RuntimeError('inference or oracle seal altered')
    byid={r['case_id']:r for r in rows_read(out/'CONFIRM_ORACLE_RESTRICTED.jsonl')}
    source={r['case_id']:r for r in rows_read(out/'CONFIRM_OBSERVATIONS_ONLY.jsonl')}
    predictions=rows_read(out/'CONFIRM_INFERENCE_ONLY.jsonl')
    if len(predictions)!=len(source) or len(predictions)!=len(byid):raise RuntimeError('missing source/oracle record')
    scored=[]
    for r in predictions:
        key=r['case_id']
        oracle=byid.pop(key)
        obs=source.pop(key)
        if r['source_digest']!=oracle['source_digest'] or r['source_digest']!=obs['source_digest']:
            raise RuntimeError('oracle leakage/source identity mismatch')
        result=r['inference'];p=result['physical_field_class_probability']
        if max(abs(a-.5) for a in result['equivalent_alias_conditional'])>1e-12:raise RuntimeError('alias erroneously identifiable')
        truth=oracle['oracle']
        scored.append({'case_id':key,'true_family':truth['true_family'],'positive':truth['true_family'] in POSITIVE,
            'true_probe_gain_oracle_only':truth['true_probe_gain'],
            'true_environment_gain_oracle_only':truth['true_environment_gain'],
            'true_gain_grid_cell_posterior_mass':next((x['probability'] for x in result['calibration_grid']
                if x['probe_gain']==truth['true_probe_gain'] and x['environment_gain']==truth['true_environment_gain']),None),
            'prob':p,'detect_guarded':result['selective_decision']=='DETECT_FIELD_WITHIN_FINITE_MODEL',
            'detect_posterior_only':p>=pr['threshold'],'decision':result['selective_decision'],
            'fixed_gain_S2_prob':r['fixed_S2_baseline'],
            'conditional_min':result['calibration_conditional_class_probability_range'][0],
            'brier':(p-int(truth['true_family'] in POSITIVE))**2,
            'heldout_mixture_log_score':result['heldout_mixture_log_score'],
            'heldout_null_log_score':result['heldout_null_log_score']})
    if byid or source:raise RuntimeError('unmatched sealed record')
    summary=aggregate(scored,pr)
    summary.update({'status':'E7_S3_NEW_CONFIRMATION_SCORED_UNCHANGED',
        'protocol_digest':sha(pr),'observation_sha256':seal['observation_sha256'],
        'oracle_sha256':rec['oracle_sha256'],'inference_sha256':seal['inference_sha256'],
        'AUDIT_reserved':True,'external_validation':False,
        'E7_S1_S2_frozen_results_unchanged':True,
        'do_not_pool_with_prior_confirmations':True})
    rows_put(out/'CONFIRM_SCORING_ORACLE_ONLY.jsonl',scored)
    put(out/'CONFIRM_SCIENCE_SUMMARY.json',summary)
    return summary


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',required=True,type=pathlib.Path)
    parser.add_argument('--step',required=True,choices=['develop','freeze','generate','infer','score'])
    a=parser.parse_args()
    try:
        if a.step=='develop':r=develop(a.out)
        elif a.step=='freeze':r=freeze(a.out)
        elif a.step=='generate':r=generate(a.out)
        elif a.step=='infer':r=infer(a.out)
        else:r=score(a.out)
    except (ValueError,FileNotFoundError,RuntimeError,KeyError,TypeError,ZeroDivisionError) as e:
        print(canonical({'status':'REFUSED','reason':str(e)}),file=sys.stderr)
        return 2
    print(canonical(r))
    return 0

if __name__=='__main__':sys.exit(main())
