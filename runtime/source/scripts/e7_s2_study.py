"""E7-S2: source-separated developmental diagnosis and NEW frozen finite synthetic confirmation.

Use steps: develop -> freeze -> generate -> infer -> score. The once-sealed
CONFIRM data must not be used to choose thresholds, models or preprocessing.
Source hashes are local tamper guards, not externally trusted preregistration.
"""
from __future__ import annotations
import argparse,hashlib,json,math,pathlib,random,sys
from collections import Counter
BASE=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE));sys.path.insert(0,str(BASE/'scripts'))
from ffbbp.e7_mechanism_reference import FAMILIES,default_bank,canonical,sha
from ffbbp.e7_s2_probe import compare_s2, MEASURE_S2, PROBE_GAIN, ENV_GAIN,check_normalization
from e7_s2_independent_generator import sample_world

SOURCES = {
  's1_law':BASE/'ffbbp'/'e7_mechanism_reference.py',
  's2_law':BASE/'ffbbp'/'e7_s2_probe.py',
  's2_simulator':BASE/'scripts'/'e7_s2_independent_generator.py',
  's2_history_oracle':BASE/'ffbbp'/'e7_s2_history_oracle.py',
  's2_runner':pathlib.Path(__file__).resolve(),
}
S1_SELECT=BASE/'evidence'/'e7_frozen_science'/'SELECT_SCORING_ORACLE_ONLY.jsonl'
POSITIVE=('physical_field','field_plus_interaction')
THRESHOLD=.85


def digest(f):return hashlib.sha256(pathlib.Path(f).read_bytes()).hexdigest()
def put(path,obj):
    if path.exists():raise RuntimeError('immutable file already exists: '+str(path))
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n')
def putrows(path,rows):
    if path.exists():raise RuntimeError('immutable record already exists: '+str(path))
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w') as f:
        for row in rows:f.write(canonical(row)+'\n')
def readrows(path):return [json.loads(s) for s in path.read_text().splitlines() if s]


def spec():
    return {'schema':'FFBBP_E7_S2_FINITE_NOISY_PROBES_FROZEN_V1',
      'software':'2.0.0.post2.dev21','design_date':'2026-10-13',
      'motivation':'S1 SELECT shows model-class posterior near prior and poor separation; S1 CONFIRM 0/128 was known when S2 was designed',
      'base_measure':MEASURE_S2,
      'seven_fixed_models':[m.to_dict() for m in default_bank()],
      'priors':[1/7]*7,'positive_class':list(POSITIVE),'alias_pair':['equiv_field','equiv_sensor'],
      'channels':2,'physical_probes':2,'environment_probe':1,
      'physical_probe_logit_gain':PROBE_GAIN,'environment_probe_logit_gain':ENV_GAIN,
      'epochs':20,'holdout_start':12,
      'dropout':{'channels':.10,'physical_probes':.06,'environment_probe':.08},
      'threshold':THRESHOLD,
      'partitions':{'TRAIN':{'per_family':24},'SELECT':{'per_family':32},
                    'CONFIRM':{'per_family':128},'AUDIT':{'per_family':32}},
      'seed_policy':'SHA256 FFBBP-E7-S2-V1 partition mechanism index + frozen protocol identity; no S1 CONFIRM or AUDIT reuse',
      'predeclared_qa_endpoints':['source/oracle firewall','normalized law','complete-history parity','alias abstention','no-refit heldout','all-case accounting'],
      'predeclared_scientific_endpoints':['class sensitivity and FPR at frozen threshold','Wilson 95% within-simulator intervals','Brier score','heldout predictive log score','per-family rates','calibration bins','sensor ablation vs full profile','alias observational equivalence'],
      'in_model_engineering_gates':{
          'sensitivity_wilson_lower_min':.70,
          'false_alarm_wilson_upper_max':.06,
          'brier_mean_max':.12,
          'alias_conditional_dev_max':1e-12},
      'claims':{'in_model_only':True,'external_blind':False,'real_domain_accuracy':False,'causal_identification':False,'E3_G_continuous_solver_validated':False,'operational':False},
      'audit_status':'RESERVED_NOT_RUN','external_timestamp':'NONE',
      'contrast':'Distinct S2 5-component observations; S1 two-channel CONFIRM remains immutable negative evidence'}


def keyseed(part,fam,i):
    return int.from_bytes(hashlib.sha256(f'E7-S2-20261013-NEW:{sha(spec())}:{part}:{fam}:{i}'.encode()).digest()[:8],'big')


def makecases(part,n,pr):
    bank=default_bank();observed=[];oracle=[]
    for mod in bank:
        for i in range(n):
            seed=keyseed(part,mod.mechanism,i)
            obs,secret=sample_world(mod.to_dict(),seed,epochs=pr['epochs'],
                    channel_dropout=pr['dropout']['channels'],
                    probe_dropout=pr['dropout']['physical_probes'],
                    probe_gain=pr['physical_probe_logit_gain'],
                    environment_gain=pr['environment_probe_logit_gain'],
                    environment_dropout=pr['dropout']['environment_probe'])
            case=sha({'partition':part,'family':mod.mechanism,'seed':seed,'schema':pr['schema']})[:24]
            observed.append({'case_id':case,'partition':part,'source_digest':sha(obs),'observations':obs})
            oracle.append({'case_id':case,'source_digest':sha(obs),'true_family':mod.mechanism,'oracle_history':secret,'seed_oracle_only':seed})
    # Different deterministic ordering for observations and oracle labels.
    random.Random(keyseed(part,'observed_shuffle',0)).shuffle(observed)
    random.Random(keyseed(part,'oracle_shuffle',0)).shuffle(oracle)
    return observed,oracle


def one_result(obs,pr):
    return compare_s2(obs,holdout_start=pr['holdout_start'],
                      probe_gain=pr['physical_probe_logit_gain'],env_gain=pr['environment_probe_logit_gain'])


def ablation(obs,pr,mode):
    new=[]
    for row in obs:
        v=dict(row)
        if mode=='no_environment':v['environment_probe']=None
        elif mode=='no_physical':v['physical_probes']=[None,None]
        elif mode=='original_binary_only':v['physical_probes']=[None,None];v['environment_probe']=None
        else:raise ValueError('bad ablation')
        new.append(v)
    return one_result(new,pr)['physical_field_class_probability']


def rates(rows,threshold):
    npos=sum(r['positive'] for r in rows);nneg=len(rows)-npos
    tp=sum(r['positive'] and r['prob']>=threshold for r in rows)
    fp=sum((not r['positive']) and r['prob']>=threshold for r in rows)
    return {'positive':npos,'negative':nneg,'true_positive':tp,'false_positive':fp,
            'sensitivity':tp/npos,'false_positive_rate':fp/nneg}


def develop(out):
    pr=spec()
    if any((out/x).exists() for x in ('FROZEN_PROTOCOL.json','CONFIRM_OBSERVATIONS_ONLY.jsonl','SELECT_DEVELOPMENT.json')):
        raise RuntimeError('cannot redevelop after freezing or existing development')
    s1=readrows(S1_SELECT)
    s1_summary={'partition':'ORIGINAL_S1_SELECT_UNCHANGED','source_sha256':digest(S1_SELECT),
        'cases':len(s1),'per_family_mean_field_probability':{
            fam:math.fsum(v['p_physical_field'] for v in s1 if v['true_family']==fam)/sum(v['true_family']==fam for v in s1)
            for fam in FAMILIES},
        'S1_CONFIRM_ALREADY_VIEWED_IN_PRIOR_RESEARCH':True,
        'no_S1_CONFIRM_data_used_for_S2_threshold_calibration':True}
    put(out/'S1_SELECT_DIAGNOSIS.json',s1_summary)
    outputs={}
    for part in ('TRAIN','SELECT'):
        obs,oracle=makecases(part,pr['partitions'][part]['per_family'],pr)
        pred=[];byid={z['case_id']:z for z in oracle}
        for row in obs:
            prediction=one_result(row['observations'],pr)
            true=byid[row['case_id']]['true_family']
            rec={'case_id':row['case_id'],'true_family':true,'positive':true in POSITIVE,
               'prob':prediction['physical_field_class_probability'],
               'p_alias_union':prediction['equivalent_alias_union_probability']}
            for variant in ('no_environment','no_physical','original_binary_only'):
                rec[variant]=ablation(row['observations'],pr,variant)
            pred.append(rec)
        # development observations and oracle only, separate files.
        putrows(out/f'{part}_OBSERVATIONS_ONLY.jsonl',obs)
        putrows(out/f'{part}_ORACLE_RESTRICTED.jsonl',oracle)
        putrows(out/f'{part}_SCORING_DEVELOPMENT.jsonl',pred)
        outputs[part]={
            'cases':len(pred), 'rates_at_proposed_threshold':rates(pred,pr['threshold']),
            'mean_brier':math.fsum((r['prob']-int(r['positive']))**2 for r in pred)/len(pred),
            'mean_probability_by_family':{
                fam:math.fsum(r['prob'] for r in pred if r['true_family']==fam)/pr['partitions'][part]['per_family']
                for fam in FAMILIES},
            'ablation_mean_brier':{variant:math.fsum((r[variant]-int(r['positive']))**2 for r in pred)/len(pred)
                                   for variant in ('no_environment','no_physical','original_binary_only')},
            'observations_sha256':digest(out/f'{part}_OBSERVATIONS_ONLY.jsonl'),
            'oracle_sha256':digest(out/f'{part}_ORACLE_RESTRICTED.jsonl'),
            'scoring_sha256':digest(out/f'{part}_SCORING_DEVELOPMENT.jsonl'),
        }
    report={'status':'PRE_CONFIRM_TRAIN_SELECT_DIAGNOSIS_ONLY',
        'selected_configuration':'20 epochs, 2 noisy physical probes and 1 noisy external monitor per epoch',
        'threshold':pr['threshold'],'source_and_profile_status':'MAY_STILL_FAIL_NEW_CONFIRMATION',
        'S1_select_sha256':digest(S1_SELECT),'partitions':outputs,
        'protocol_candidate_sha256':sha(pr),
        'confirmation_generated':False, 'audit_generated':False,
        'not_externally_blinded':True}
    put(out/'SELECT_DEVELOPMENT.json',report)
    return report


def freeze(out):
    pr=spec()
    if any((out/x).exists() for x in ('FROZEN_PROTOCOL.json','PROTOCOL_LOCK.json','CONFIRM_OBSERVATIONS_ONLY.jsonl')):
        raise RuntimeError('freeze cannot overwrite/rehabilitate confirmation')
    development=json.loads((out/'SELECT_DEVELOPMENT.json').read_text())
    if development['protocol_candidate_sha256']!=sha(pr) or development['S1_select_sha256']!=digest(S1_SELECT):
        raise RuntimeError('development-protocol source mismatch')
    locks={'schema':'E7_S2_PRECONFIRM_SOURCE_LOCK_V1',
       'protocol_digest':sha(pr),
       'development_sha256':digest(out/'SELECT_DEVELOPMENT.json'),
       'S1_SELECT_sha256':digest(S1_SELECT),
       'source_sha256':{k:digest(v) for k,v in SOURCES.items()},
       'written_before_CONFIRM_generation_in_this_execution':True,
       'external_trusted_timestamp':False,
       'claims':{'no_new_external_scientific_validation':True,'no_reuse_S1_CONFIRM_as_NEW_CONFIRM':True}}
    put(out/'FROZEN_PROTOCOL.json',pr)
    put(out/'PROTOCOL_LOCK.json',locks)
    return locks


def check(out):
    p=json.loads((out/'FROZEN_PROTOCOL.json').read_text())
    lock=json.loads((out/'PROTOCOL_LOCK.json').read_text())
    if p!=spec() or sha(p)!=lock['protocol_digest']:raise RuntimeError('S2 frozen protocol mutated')
    if digest(out/'SELECT_DEVELOPMENT.json')!=lock['development_sha256'] or digest(S1_SELECT)!=lock['S1_SELECT_sha256']:
        raise RuntimeError('S2 development source changed')
    for k,v in SOURCES.items():
        if digest(v)!=lock['source_sha256'][k]:raise RuntimeError('S2 frozen code changed: '+k)
    return p


def generate(out,part):
    pr=check(out)
    if part!='CONFIRM':raise RuntimeError('CONFIRM is the only new study partition; AUDIT reserved')
    a,b=makecases(part,pr['partitions'][part]['per_family'],pr)
    path=out/'CONFIRM_OBSERVATIONS_ONLY.jsonl';ora=out/'CONFIRM_ORACLE_RESTRICTED.jsonl'
    if path.exists() or ora.exists():raise RuntimeError('cannot regenerate sealed confirmation')
    putrows(path,a);putrows(ora,b)
    result={'cases':len(a),'observations_sha256':digest(path),'oracle_sha256':digest(ora),
       'no_generator_truth_in_observation_schema':all(set(v)=={'case_id','partition','source_digest','observations'} for v in a),
       'unique_source_cases':len(set(q['case_id'] for q in a)),'source_lock_digest':sha(json.loads((out/'PROTOCOL_LOCK.json').read_text()))}
    put(out/'CONFIRM_ACQUISITION_RECEIPT.json',result)
    return result


def infer(out,part):
    pr=check(out)
    if part!='CONFIRM':raise RuntimeError('only CONFIRM inference here')
    target=out/'CONFIRM_INFERENCE_ONLY.jsonl'
    if target.exists():raise RuntimeError('cannot refit confirmation')
    source=out/'CONFIRM_OBSERVATIONS_ONLY.jsonl'
    acq=json.loads((out/'CONFIRM_ACQUISITION_RECEIPT.json').read_text())
    if acq['observations_sha256']!=digest(source):raise RuntimeError('confirm observations changed')
    records=readrows(source);outrows=[]
    for record in records:
        if set(record)!={'case_id','partition','source_digest','observations'} or record['partition']!='CONFIRM' or sha(record['observations'])!=record['source_digest']:
            raise RuntimeError('oracle leakage, bad partition or changed source')
        outrows.append({'case_id':record['case_id'],'source_digest':record['source_digest'],
                        'inference':one_result(record['observations'],pr),
                        'ablation_probabilities':{x:ablation(record['observations'],pr,x) for x in
                          ('no_environment','no_physical','original_binary_only')}})
    putrows(target,outrows)
    seal={'cases':len(outrows),'observations_sha256':digest(source),
          'inference_sha256':digest(target),'oracle_not_read_by_inference':True,
          'no_training_or_refit_on_confirmation':True}
    put(out/'CONFIRM_INFERENCE_SEAL.json',seal)
    return seal


def wilson(k,n,z=1.959963984540054):
    mean=k/n;den=1+z*z/n
    mid=(mean+z*z/(2*n))/den
    w=z*math.sqrt(mean*(1-mean)/n+z*z/(4*n*n))/den
    return [max(0,mid-w),min(1,mid+w)]


def score(out,part):
    pr=check(out)
    if part!='CONFIRM':raise RuntimeError('only CONFIRM score')
    score_path=out/'CONFIRM_SCIENCE_SUMMARY.json'
    if score_path.exists():raise RuntimeError('cannot rescore or reinterpret sealed confirmation')
    acq=json.loads((out/'CONFIRM_ACQUISITION_RECEIPT.json').read_text())
    seal=json.loads((out/'CONFIRM_INFERENCE_SEAL.json').read_text())
    if seal['inference_sha256']!=digest(out/'CONFIRM_INFERENCE_ONLY.jsonl') or acq['oracle_sha256']!=digest(out/'CONFIRM_ORACLE_RESTRICTED.jsonl'):
        raise RuntimeError('confirmation or oracle changed')
    byid={r['case_id']:r for r in readrows(out/'CONFIRM_ORACLE_RESTRICTED.jsonl')}
    results=readrows(out/'CONFIRM_INFERENCE_ONLY.jsonl')
    if len(results)!=len(byid) or len(results)!=pr['partitions']['CONFIRM']['per_family']*7:
        raise RuntimeError('incomplete frozen confirmation')
    records=[];cnt=Counter()
    for row in results:
        source=row['case_id'];truth=byid.pop(source)
        if truth['source_digest']!=row['source_digest']:raise RuntimeError('oracle source binding failed')
        fam=truth['true_family'];positive=fam in POSITIVE;cnt[fam]+=1
        f=row['inference'];p=f['physical_field_class_probability']
        alias=f['alias_conditional_probabilities']
        if max(abs(x-.5) for x in alias)>1e-12:raise RuntimeError('equivalent mechanisms wrongly distinguished')
        rec={'case_id':source,'true_family':fam,'positive':positive,'prob':p,
          'threshold_crossed':p>=pr['threshold'],'brier':(p-int(positive))**2,
          'heldout_mixture_log_score':f['heldout_mixture_log_score'],
          'heldout_null_log_score':f['heldout_independent_null_log_score'],
          'alias_attribution':'NOT_IDENTIFIABLE'}
        rec.update(row['ablation_probabilities']);records.append(rec)
    if byid:raise RuntimeError('unscored oracle sources')
    r=rates(records,pr['threshold']);r['sensitivity_wilson95']=wilson(r['true_positive'],r['positive']);r['false_positive_wilson95']=wilson(r['false_positive'],r['negative'])
    brier=math.fsum(x['brier'] for x in records)/len(records)
    gates=pr['in_model_engineering_gates']
    passes={
      'sensitivity_lower':r['sensitivity_wilson95'][0]>=gates['sensitivity_wilson_lower_min'],
      'false_alarm_upper':r['false_positive_wilson95'][1]<=gates['false_alarm_wilson_upper_max'],
      'brier':brier<=gates['brier_mean_max'],
      'alias_refusal':all(q['alias_attribution']=='NOT_IDENTIFIABLE' for q in records),
    }
    def avg(k):return math.fsum(q[k] for q in records)/len(records)
    summary={
       'status':'E7_S2_NEW_SYNTHETIC_CONFIRMATION_COMPLETED',
       'software':'2.0.0.post2.dev21',
       'cases':len(records),'per_family':dict(sorted(cnt.items())),
       'protocol_digest':sha(pr),'source_sha256':seal['observations_sha256'],
       'oracle_sha256':acq['oracle_sha256'],'inference_sha256':seal['inference_sha256'],
       'threshold':pr['threshold'],'rates':r,'mean_brier':brier,
       'heldout_mixture_mean_log_score':avg('heldout_mixture_log_score'),
       'heldout_independent_null_mean_log_score':avg('heldout_null_log_score'),
       'ablation_mean_brier':{k:math.fsum((q[k]-int(q['positive']))**2 for q in records)/len(records) for k in ('no_environment','no_physical','original_binary_only')},
       'ablation_threshold_rates':{k:rates([dict(z,prob=z[k]) for z in records],pr['threshold']) for k in ('no_environment','no_physical','original_binary_only')},
       'calibration_bins':[],'gates':passes,
       'in_model_engineering_gates_passed':all(passes.values()),
       'claim':'SOFT_ONLY_NEW_FINITE_IN_MODEL_INFORMATION_DESIGN',
       'E7_external_scientific_qualification':False,
       'S1_negative_result_immutable':True,
       'selection_on_confirmation':False,'audit_not_run':True,
       'nonclaims':['instrumented finite observation law is NOT the original S1 law',
        'no full E3/G multi-return real-domain sensitivity established',
        'no independent external blinded administrator or trusted timestamp',
        'calibrated noisy physical/environment monitors were assumed by simulator',
        'no causal identification of observationally equivalent alias mechanisms'],
    }
    for i in range(5):
        vals=[q for q in records if i/5<=q['prob']< ((i+1)/5 if i<4 else 1.00000000001)]
        summary['calibration_bins'].append({'range':[i/5,(i+1)/5], 'n':len(vals),
          'p_mean':math.fsum(q['prob'] for q in vals)/len(vals) if vals else None,
          'empirical_positive_fraction':sum(q['positive'] for q in vals)/len(vals) if vals else None})
    putrows(out/'CONFIRM_SCORING_ORACLE_ONLY.jsonl',records)
    put(score_path,summary)
    return summary


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',required=True,type=pathlib.Path)
    p.add_argument('--step',choices=['develop','freeze','generate','infer','score'],required=True)
    p.add_argument('--partition',choices=['CONFIRM','AUDIT'],default='CONFIRM')
    a=p.parse_args()
    try:
        if a.step=='develop':result=develop(a.out)
        elif a.step=='freeze':result=freeze(a.out)
        elif a.step=='generate':result=generate(a.out,a.partition)
        elif a.step=='infer':result=infer(a.out,a.partition)
        else:result=score(a.out,a.partition)
    except (RuntimeError,ValueError,KeyError,FileNotFoundError) as exc:
        print(json.dumps({'status':'REFUSED','reason':str(exc)},sort_keys=True),file=sys.stderr)
        return 2
    print(json.dumps(result,sort_keys=True,allow_nan=False))
    return 0

if __name__=='__main__':sys.exit(main())
