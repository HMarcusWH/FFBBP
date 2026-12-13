"""E7-S4 locally frozen, source/oracle-separated prospective-in-run evaluation.
Stages: develop -> freeze -> generate -> infer -> score -> stress_generate ->
stress_infer -> stress_score. CONFIRM is immutable after source lock.  No AUDIT run.
Local frozen hashes do NOT create a trusted external timestamp or blind administrator.
"""
from __future__ import annotations
import argparse,hashlib,json,math,pathlib,random,sys
from collections import Counter
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts')]
from ffbbp.e7_mechanism_reference import FAMILIES,default_bank,sha,canonical
from ffbbp.e7_s4_drifting_calibration import compare_s4,THRESHOLD,MIN_REFERENCE_BY_INSTRUMENT,OOD_LOWER_TAIL_ALPHA,S4_MEASURE
from ffbbp.e7_s3_calibration import compare_s3
POSITIVE=('physical_field','field_plus_interaction')
SOURCES={
 'base_e7_law':ROOT/'ffbbp/e7_mechanism_reference.py',
 's2_emission_law':ROOT/'ffbbp/e7_s2_probe.py',
 's3_comparison':ROOT/'ffbbp/e7_s3_calibration.py',
 's4_inference':ROOT/'ffbbp/e7_s4_drifting_calibration.py',
 's4_generator':ROOT/'scripts/e7_s4_independent_generator.py',
 's4_oracle':ROOT/'ffbbp/e7_s4_history_oracle.py',
 's4_runner':pathlib.Path(__file__).resolve(),
 's4_independent_campaign':ROOT/'scripts/verify_e7_s4_likelihood_parity.py',
}

def digest(path):return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()
def put(path,obj):
    if path.exists():raise RuntimeError('immutable S4 record exists: '+str(path))
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=False,allow_nan=False)+'\n')
def put_rows(path,rows):
    if path.exists():raise RuntimeError('immutable S4 rows exist: '+str(path))
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w') as f:
        for row in rows:f.write(canonical(row)+'\n')
def read_rows(path):return [json.loads(x) for x in path.read_text().splitlines() if x]

def spec():
    return {
     'schema':'FFBBP_E7_S4_PRECONFIRM_TIME_VARYING_INSTRUMENT_CALIBRATION_V1',
     'release':'2.0.0.post2.dev23','date':'2026-10-14',
     'motivation':'E7-S3 was sensitive to gains below admitted support; quantify dynamic gain drift and independent calibration-check information separately',
     'reference_measure':S4_MEASURE,'model_bank':[m.to_dict() for m in default_bank()],
     'model_prior':[1/7]*7,'physical_field_positive_families':list(POSITIVE),
     'epochs':20,'holdout_start':12,
     'sensor_dropout':{'channels':.10,'physical_probes':.10,'environment_probe':.12},
     'reference_check_dropout':.14,
     'reference_stimuli':{'physical_probe':[0,1],'environment_probe':[0,1]},
     'reference_standard_physically_certified':False,
     'calibration_model':{'probe_gains':[1.10,1.80,2.65],'environment_gains':[.65,1.20,1.80],
                          'probe_prior':[.30,.35,.35],'environment_prior':[.30,.35,.35],
                          'probe_stay':.82,'environment_stay':.82,'markov_per_epoch':True},
     'detector':{'field_threshold':THRESHOLD,'minimum_reference_by_instrument':MIN_REFERENCE_BY_INSTRUMENT,
                 'out_of_support_conservative_one_sided_p':OOD_LOWER_TAIL_ALPHA,
                 'decision':'Field posterior threshold AND reference checks nonmissing AND lower-tail not rejected; otherwise explicit abstention/no-strong-evidence'},
     'partitions':{'TRAIN':{'per_family':8},'SELECT':{'per_family':16},
                   'CONFIRM':{'per_family':64},'AUDIT':{'per_family':32}},
     'seed_derivation':'SHA256 S4-new world partition family ordinal complete protocol digest; no S1/S2/S3 CONFIRM seeds reused',
     'scoring':['guarded and unguarded sensitivity/false alarms with descriptive Wilson intervals',
                'field probability Brier','S3 fixed-world-gain marginal baseline on same new S4 observations WITHOUT reference checks',
                'calibration-check out-of-support abstentions','known reference availability/correctness',
                'latent gain path oracle-only, not inference input','no-refit heldout mixture and null scores',
                'alias label must remain NOT_IDENTIFIABLE'],
     'research_gates_NOT_external_claim':{'guarded_sensitivity_wilson_lower_min':.30,
                       'guarded_false_positive_wilson_upper_max':.07,'mean_Brier_max':.17},
     'stress_predeclared':{'per_family_per_regime':16,
                          'regimes':['LOW_GAIN_OUT_OF_GRID','FAST_DRIFT','REFERENCE_MISLABELED'],
                          'low_true_probe_gain':.10,'low_true_environment_gain':.08,
                          'fast_drift_stay':.20,'reference_mislabel_rate':.25,
                          'not_merged_into_CONFIRM':True},
     'AUDIT':'RESERVED_NOT_RUN',
     'predecessors':['S1 0/128 sensitivity','S2 calibrated 220/256','S3 guarded 64/128 and OOD 2/64'],
     'scientific_claim_ceiling':'SOFT_ONLY',
     'independent_external_administration':False,
     'external_timestamp_attestation':False,
     'real_world_sensor_identity_or_reference_certification':False,
     'no_E3G_multireturn_qualification':True,
    }

def seed(part,fam,i,protocol):
    return int.from_bytes(hashlib.sha256(f'E7-S4-DISTINCT:{sha(protocol)}:{part}:{fam}:{i}'.encode()).digest()[:8],'big')

def generate_cases(part,count,protocol,regime='IN_GRID_DRIFT'):
    from e7_s4_independent_generator import sample_world
    obs=[];oracle=[]
    for model in default_bank():
        for i in range(count):
            sv=seed(part,model.mechanism,i,protocol)
            truth_regime=('IN_GRID_DRIFT' if regime=='IN_GRID_DRIFT' else regime)
            mislabel=(protocol['stress_predeclared']['reference_mislabel_rate'] if regime=='REFERENCE_MISLABELED' else 0.)
            o,t=sample_world(model.to_dict(),sv,epochs=protocol['epochs'],
               dropout=protocol['sensor_dropout'],reference_dropout=protocol['reference_check_dropout'],
               regime=truth_regime,lower_gain_override=(protocol['stress_predeclared']['low_true_probe_gain'],
               protocol['stress_predeclared']['low_true_environment_gain']),reference_mislabel_rate=mislabel)
            cid=sha({'S4':sha(protocol),'partition':part,'family':model.mechanism,'ordinal':i,'source':sha(o)})[:30]
            obs.append({'case_id':cid,'partition':part,'source_digest':sha(o),'observations':o})
            oracle.append({'case_id':cid,'source_digest':sha(o),'oracle':t,'seed_oracle_only':sv})
    random.Random(seed(part,'shuffle-public',0,protocol)).shuffle(obs)
    random.Random(seed(part,'shuffle-truth',0,protocol)).shuffle(oracle)
    return obs,oracle

def infer_one(obs,pr):
    d=pr['detector']
    return compare_s4(obs,holdout_start=pr['holdout_start'],threshold=d['field_threshold'],
        min_reference=d['minimum_reference_by_instrument'],ood_alpha=d['out_of_support_conservative_one_sided_p'])

def baseline(obs):
    # Identical new S4 world, omit independent reference checks: a retrospective S3 comparison only.
    legacy=[{k:v for k,v in row.items() if k!='calibration_checks'} for row in obs]
    return compare_s3(legacy)['physical_field_class_probability']

def wilson(k,n,z=1.959963984540054):
    if n==0:return [None,None]
    p=k/n;d=1+z*z/n;c=(p+z*z/(2*n))/d
    half=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return [max(0,c-half),min(1,c+half)]

def summarize(scored,pr):
    positive=sum(x['positive'] for x in scored);negative=len(scored)-positive
    def rates(field):
        hit=sum(x['positive'] and x[field] for x in scored)
        fp=sum(not x['positive'] and x[field] for x in scored)
        return {'positive_total':positive,'negative_total':negative,
                'true_positive':hit,'false_positive':fp,
                'sensitivity':hit/positive if positive else None,
                'false_positive_rate':fp/negative if negative else None,
                'sensitivity_wilson95':wilson(hit,positive),
                'false_positive_wilson95':wilson(fp,negative)}
    guard=rates('guarded_detect');plain=rates('posterior_only_detect');old=rates('s3_baseline_detect')
    mean=lambda key:math.fsum(row[key] for row in scored)/len(scored)
    gates=pr['research_gates_NOT_external_claim']
    research_tests={'guarded_sensitivity_Wilson_lower':guard['sensitivity_wilson95'][0]>=gates['guarded_sensitivity_wilson_lower_min'],
         'guarded_false_positive_Wilson_upper':guard['false_positive_wilson95'][1]<=gates['guarded_false_positive_wilson_upper_max'],
         'mean_Brier':mean('brier')<=gates['mean_Brier_max']}
    return {'case_count':len(scored),'per_family':dict(sorted(Counter(row['true_family'] for row in scored).items())),
        'guarded':guard,'posterior_only':plain,'S3_global_gain_baseline_same_new_worlds':old,
        'decision_counts':dict(Counter(x['decision'] for x in scored)),
        'reference_guard_counts':dict(Counter(x['reference_guard'] for x in scored)),
        'mean_field_class_Brier':mean('brier'),
        'mean_heldout_mixture_log_score':mean('heldout_mixture_log_score'),
        'mean_heldout_null_log_score':mean('heldout_null_log_score'),
        'predeclared_research_gates':research_tests,
        'all_research_gates_pass':all(research_tests.values()),
        'source_and_oracle_honored':True,'claim_ceiling':'SOFT_ONLY'}

def score_rows(observed,truth,inferred,pr):
    sources={x['case_id']:x for x in observed}
    oracle={x['case_id']:x for x in truth}
    if len(oracle)!=len(truth) or len(sources)!=len(observed) or len(sources)!=len(oracle) or len(inferred)!=len(observed):
        raise RuntimeError('S4 stage length or duplicate ID mismatch')
    out=[]
    for prediction in inferred:
        case=prediction['case_id']
        if case not in oracle or case not in sources:raise RuntimeError('S4 unmatched source')
        o=oracle.pop(case);s=sources.pop(case)
        if prediction['source_digest']!=o['source_digest'] or o['source_digest']!=s['source_digest']:
            raise RuntimeError('S4 oracle/source mismatch')
        if prediction['inference']['observation_digest']!=s['source_digest']:
            raise RuntimeError('S4 inference not bound to source')
        z=prediction['inference'];prob=z['physical_field_class_probability']
        if max(abs(q-.5) for q in z['equivalent_alias_conditional'])>1e-12:raise RuntimeError('S4 alias improperly identified')
        pos=o['oracle']['true_family'] in POSITIVE
        dec=z['selective_decision'];r=z['reference_guard']['status']
        out.append({'case_id':case,'true_family':o['oracle']['true_family'],'positive':pos,
          'prob':prob,'decision':dec,'reference_guard':r,
          'guarded_detect':dec=='DETECT_FIELD_WITHIN_S4_FINITE_MODEL',
          'posterior_only_detect':prob>=pr['detector']['field_threshold'],
          's3_baseline_detect':prediction['s3_reference_free_baseline']>=pr['detector']['field_threshold'],
          'brier':(prob-int(pos))**2,
          'heldout_mixture_log_score':z['heldout_mixture_log_score'],
          'heldout_null_log_score':z['heldout_independent_null_log_score'],
          'true_gain_drifts_oracle_only':sum(q['true_probe_gain']!=o['oracle']['true_gain_trajectory'][t-1]['true_probe_gain'] or q['true_environment_gain']!=o['oracle']['true_gain_trajectory'][t-1]['true_environment_gain'] for t,q in enumerate(o['oracle']['true_gain_trajectory']) if t),
          'reference_correct_per_instrument':z['reference_guard']['reference_correct_per_instrument'],
          'reference_checks_per_instrument':z['reference_guard']['reference_checks_per_instrument']})
    if oracle or sources:raise RuntimeError('S4 leftover source/oracle')
    return out

def predict_rows(rows,pr,part):
    result=[]
    for case in rows:
        if set(case)!={'case_id','partition','source_digest','observations'} or case['partition']!=part or sha(case['observations'])!=case['source_digest']:
            raise RuntimeError('S4 inference must receive observation-only records')
        result.append({'case_id':case['case_id'],'source_digest':case['source_digest'],
              'inference':infer_one(case['observations'],pr),
              's3_reference_free_baseline':baseline(case['observations'])})
    return result

def develop(out):
    pr=spec()
    if (out/'SELECT_DEVELOPMENT.json').exists() or (out/'FROZEN_PROTOCOL.json').exists():raise RuntimeError('S4 protocol already developed/frozen')
    report={'status':'DEVELOPMENT_ONLY','candidate_protocol_sha256':sha(pr),'partitions':{},
            'prior_S1_S2_S3_CONFIRM_research_ALREADY_VIEWED':True}
    for part in ('TRAIN','SELECT'):
        obs,truth=generate_cases(part,pr['partitions'][part]['per_family'],pr)
        predictions=predict_rows(obs,pr,part)
        rows=score_rows(obs,truth,predictions,pr)
        put_rows(out/f'{part}_OBSERVATIONS_ONLY.jsonl',obs)
        put_rows(out/f'{part}_ORACLE_RESTRICTED.jsonl',truth)
        put_rows(out/f'{part}_INFERENCE_DEVELOPMENT.jsonl',predictions)
        put_rows(out/f'{part}_SCORING_DEVELOPMENT.jsonl',rows)
        report['partitions'][part]=summarize(rows,pr)
    put(out/'SELECT_DEVELOPMENT.json',report)
    return report

def freeze(out):
    pr=spec()
    if (out/'FROZEN_PROTOCOL.json').exists() or (out/'PROTOCOL_LOCK.json').exists():raise RuntimeError('S4 already frozen')
    development=json.loads((out/'SELECT_DEVELOPMENT.json').read_text())
    if development['candidate_protocol_sha256']!=sha(pr):raise RuntimeError('S4 selected protocol does not match development')
    lock={'schema':'FFBBP_E7_S4_LOCAL_SOURCE_PROTOCOL_LOCK_V1',
      'protocol_sha256':sha(pr),'development_sha256':digest(out/'SELECT_DEVELOPMENT.json'),
      'source_hashes':{k:digest(v) for k,v in SOURCES.items()},
      'created_before_CONFIRM_generation':True,'externally_timestamped':False,
      'no_previous_CONFIRM_reused':True}
    put(out/'FROZEN_PROTOCOL.json',pr);put(out/'PROTOCOL_LOCK.json',lock)
    return lock

def check(out):
    pr=json.loads((out/'FROZEN_PROTOCOL.json').read_text())
    lock=json.loads((out/'PROTOCOL_LOCK.json').read_text())
    if pr!=spec() or sha(pr)!=lock['protocol_sha256'] or digest(out/'SELECT_DEVELOPMENT.json')!=lock['development_sha256']:
        raise RuntimeError('S4 frozen protocol/development mismatch')
    if any(digest(path)!=lock['source_hashes'][name] for name,path in SOURCES.items()):
        raise RuntimeError('S4 frozen source hash mismatch')
    return pr

def generate(out):
    pr=check(out)
    obs,truth=generate_cases('CONFIRM',pr['partitions']['CONFIRM']['per_family'],pr)
    put_rows(out/'CONFIRM_OBSERVATIONS_ONLY.jsonl',obs)
    put_rows(out/'CONFIRM_ORACLE_RESTRICTED.jsonl',truth)
    rec={'cases':len(obs),'observations_sha256':digest(out/'CONFIRM_OBSERVATIONS_ONLY.jsonl'),
         'oracle_sha256':digest(out/'CONFIRM_ORACLE_RESTRICTED.jsonl'),
         'frozen_protocol_digest':sha(pr),'truth_isolated_from_inference':True}
    put(out/'CONFIRM_ACQUISITION_RECEIPT.json',rec)
    return rec

def infer(out):
    pr=check(out)
    acq=json.loads((out/'CONFIRM_ACQUISITION_RECEIPT.json').read_text())
    if digest(out/'CONFIRM_OBSERVATIONS_ONLY.jsonl')!=acq['observations_sha256']:
        raise RuntimeError('S4 observation source tampered')
    source=read_rows(out/'CONFIRM_OBSERVATIONS_ONLY.jsonl')
    if len(source)!=pr['partitions']['CONFIRM']['per_family']*len(FAMILIES):raise RuntimeError('S4 incomplete CONFIRM')
    # Crucial: stage intentionally NEVER opens or imports CONFIRM_ORACLE_RESTRICTED.
    predictions=predict_rows(source,pr,'CONFIRM')
    put_rows(out/'CONFIRM_INFERENCE_ONLY.jsonl',predictions)
    rec={'cases':len(predictions),'source_sha256':acq['observations_sha256'],
          'inference_sha256':digest(out/'CONFIRM_INFERENCE_ONLY.jsonl'),
          'oracle_file_opened':False,'no_refit':True}
    put(out/'CONFIRM_INFERENCE_SEAL.json',rec)
    return rec

def score(out):
    pr=check(out)
    acq=json.loads((out/'CONFIRM_ACQUISITION_RECEIPT.json').read_text())
    seal=json.loads((out/'CONFIRM_INFERENCE_SEAL.json').read_text())
    for name,key,rec in [('CONFIRM_OBSERVATIONS_ONLY.jsonl','observations_sha256',acq),
        ('CONFIRM_ORACLE_RESTRICTED.jsonl','oracle_sha256',acq),
        ('CONFIRM_INFERENCE_ONLY.jsonl','inference_sha256',seal)]:
        if digest(out/name)!=rec[key]:raise RuntimeError('S4 source/inference/oracle seal mismatch: '+name)
    obs=read_rows(out/'CONFIRM_OBSERVATIONS_ONLY.jsonl');truth=read_rows(out/'CONFIRM_ORACLE_RESTRICTED.jsonl')
    pred=read_rows(out/'CONFIRM_INFERENCE_ONLY.jsonl')
    cases=score_rows(obs,truth,pred,pr)
    summary=summarize(cases,pr)
    summary.update({'status':'S4_NEW_CONFIRMATION_FROZEN_AND_SCORED',
          'protocol_sha256':sha(pr),'source_sha256':acq['observations_sha256'],
          'oracle_sha256':acq['oracle_sha256'],'inference_sha256':seal['inference_sha256'],
          'older_S1_S2_S3_CONFIRM_untouched':True,
          'not_external_field_or_calibration_qualification':True,
          'AUDIT_reserved':True,'not_pool_with_prior_studies':True})
    put_rows(out/'CONFIRM_SCORING_ORACLE_ONLY.jsonl',cases)
    put(out/'CONFIRM_SCIENCE_SUMMARY.json',summary)
    return summary

def stress_generate(out):
    pr=check(out)
    if not (out/'CONFIRM_SCIENCE_SUMMARY.json').is_file():raise RuntimeError('S4 OOD studies after CONFIRM scoring only')
    obj=[];secret=[];n=pr['stress_predeclared']['per_family_per_regime']
    for regime in pr['stress_predeclared']['regimes']:
        a,b=generate_cases('STRESS_'+regime,n,pr,regime=regime)
        obj+=a;secret+=b
    put_rows(out/'STRESS_OBSERVATIONS_ONLY.jsonl',obj)
    put_rows(out/'STRESS_ORACLE_RESTRICTED.jsonl',secret)
    acq={'cases':len(obj),'observations_sha256':digest(out/'STRESS_OBSERVATIONS_ONLY.jsonl'),
         'oracle_sha256':digest(out/'STRESS_ORACLE_RESTRICTED.jsonl'),
         'predeclared_regimes':pr['stress_predeclared']['regimes'],'not_CONFIRM':True}
    put(out/'STRESS_ACQUISITION_RECEIPT.json',acq)
    return acq

def stress_infer(out):
    pr=check(out)
    acq=json.loads((out/'STRESS_ACQUISITION_RECEIPT.json').read_text())
    if digest(out/'STRESS_OBSERVATIONS_ONLY.jsonl')!=acq['observations_sha256']:raise RuntimeError('S4 stress source altered')
    source=read_rows(out/'STRESS_OBSERVATIONS_ONLY.jsonl')
    if len(source)!=pr['stress_predeclared']['per_family_per_regime']*7*len(pr['stress_predeclared']['regimes']):
        raise RuntimeError('S4 stress missing worlds')
    predictions=[]
    for row in source:
        if not row['partition'].startswith('STRESS_'):raise RuntimeError('wrong stress partition')
        predictions+=predict_rows([row],pr,row['partition'])
    put_rows(out/'STRESS_INFERENCE_ONLY.jsonl',predictions)
    seal={'cases':len(predictions),'inference_sha256':digest(out/'STRESS_INFERENCE_ONLY.jsonl'),
          'oracle_file_opened':False}
    put(out/'STRESS_INFERENCE_SEAL.json',seal)
    return seal

def stress_score(out):
    pr=check(out)
    acq=json.loads((out/'STRESS_ACQUISITION_RECEIPT.json').read_text())
    seal=json.loads((out/'STRESS_INFERENCE_SEAL.json').read_text())
    if digest(out/'STRESS_ORACLE_RESTRICTED.jsonl')!=acq['oracle_sha256'] or digest(out/'STRESS_INFERENCE_ONLY.jsonl')!=seal['inference_sha256']:
        raise RuntimeError('S4 stress oracle/source/inference mismatch')
    allobs={x['case_id']:x for x in read_rows(out/'STRESS_OBSERVATIONS_ONLY.jsonl')}
    alltru={x['case_id']:x for x in read_rows(out/'STRESS_ORACLE_RESTRICTED.jsonl')}
    allpred={x['case_id']:x for x in read_rows(out/'STRESS_INFERENCE_ONLY.jsonl')}
    data={}
    for regime in pr['stress_predeclared']['regimes']:
        part='STRESS_'+regime
        obs=[x for x in allobs.values() if x['partition']==part]
        tru=[alltru[x['case_id']] for x in obs]
        pred=[allpred[x['case_id']] for x in obs]
        scored=score_rows(obs,tru,pred,pr)
        data[regime]={'summary':summarize(scored,pr),'n':len(scored)}
    report={'status':'S4_PREDECLARED_OOD_NOT_CONFIRM',
       'protocol_sha256':sha(pr),'stress_regimes':data,
       'not_pooled_with_CONFIRM':True,'reference_standards_not_externally_certified':True}
    put(out/'STRESS_SCIENCE_SUMMARY.json',report)
    return report

def main():
    a=argparse.ArgumentParser();a.add_argument('--out',required=True,type=pathlib.Path)
    a.add_argument('--step',required=True,choices=['develop','freeze','generate','infer','score',
                                  'stress-generate','stress-infer','stress-score'])
    x=a.parse_args()
    fn={'develop':develop,'freeze':freeze,'generate':generate,'infer':infer,'score':score,
         'stress-generate':stress_generate,'stress-infer':stress_infer,'stress-score':stress_score}[x.step]
    try:r=fn(x.out)
    except (ValueError,KeyError,TypeError,RuntimeError,FileNotFoundError) as exc:
        print(canonical({'status':'REFUSED','reason':str(exc)}),file=sys.stderr);return 2
    print(canonical(r));return 0
if __name__=='__main__':sys.exit(main())
