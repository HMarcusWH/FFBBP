"""E7-S5 frozen synthetic finite study: broaden gain support and audit standards.

Distinct TRAIN/SELECT vs locked CONFIRM vs predeclared OOD partitions. The
inference stage NEVER opens hidden oracle and score refuses unsealed inference.
Hashes provide local process identity only, not third-party prescreening.
"""
from __future__ import annotations
import argparse,hashlib,json,math,pathlib,random,sys
from collections import Counter
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts')]
from ffbbp.e7_mechanism_reference import FAMILIES,default_bank,sha,canonical
from ffbbp.e7_s5_reference_integrity import compare_s5,THRESHOLD,S5_MEASURE
from ffbbp.e7_s4_drifting_calibration import compare_s4

POSITIVE=('physical_field','field_plus_interaction')
SOURCES={
 'bank':ROOT/'ffbbp/e7_mechanism_reference.py',
 's2_emission':ROOT/'ffbbp/e7_s2_probe.py',
 's4_baseline':ROOT/'ffbbp/e7_s4_drifting_calibration.py',
 's5_inference':ROOT/'ffbbp/e7_s5_reference_integrity.py',
 's5_generator':ROOT/'scripts/e7_s5_independent_generator.py',
 's5_reference':ROOT/'ffbbp/e7_s5_history_oracle.py',
 's5_study':pathlib.Path(__file__).resolve(),
 's5_campaign':ROOT/'scripts/verify_e7_s5_likelihood_parity.py',
}

def digest(path):return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()
def put(path,obj):
    if path.exists():raise RuntimeError('S5 immutable file already exists: '+path.name)
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=False,allow_nan=False)+'\n')
def put_rows(path,rows):
    if path.exists():raise RuntimeError('S5 immutable rows already exist: '+path.name)
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w') as f:
        for row in rows:f.write(canonical(row)+'\n')
def read_rows(path):return [json.loads(x) for x in path.read_text().splitlines() if x]

def spec():
    return {
      'schema':'FFBBP_E7_S5_FROZEN_FINITE_FALLIBLE_REFERENCE_PROTOCOL_V1',
      'software':'2.0.0.post2.dev24','date':'2026-10-14',
      'motivation':'S4 missed below-grid sensor gains and reference label errors; jointly model fallible standards and independent reference witnesses, then quantify selective coverage.',
      'reference_measure':S5_MEASURE,
      'bank':[m.to_dict() for m in default_bank()],
      'prior':[1/7]*7,'positive_mechanisms':list(POSITIVE),
      'epochs':16,'holdout_start':10,
      'gains':{'physical':[.15,1.10,2.65],'environment':[.12,.65,1.80],
              'initial_physical':[.25,.40,.35],'initial_environment':[.25,.40,.35],
              'gain_stay':.80,'persistent_reference_integrity_prior':[.90,.10],
              'reference_integrity_transition':[[.96,.04],[.25,.75]],
              'nominal_flip_rate':[0.,.40],
              'witness_fidelity':.94,
              'finite_support_not_arbitrary_continuous_calibration':True},
      'sensor_dropout':.10,'reference_dropout':.13,'witness_dropout':.12,
      'field_threshold':THRESHOLD,
      'guard':{'minimum_reference_marks_each_instrument':8,
               'minimum_witness_marks_each_instrument':8,
               'max_reference_only_last_corrupt_probability':.35,
               'max_reference_only_last_minimum_gain_probability':.94,
               'no_reference_authenticity_claim':True},
      'partitions':{'TRAIN':{'per_family':8},'SELECT':{'per_family':16},
                    'CONFIRM':{'per_family':64},'AUDIT':{'per_family':32}},
      'seed_derivation':'SHA256 E7-S5-NEW + entire frozen protocol canonical digest + partition + model + ordinal',
      'predeclared_gates_NOT_external_qualification':{
          'guarded_sensitivity_wilson_lower_min':.08,
          'guarded_false_positive_wilson_upper_max':.08,
          'decided_coverage_min':.15,
          'decided_error_rate_max':.25,
          'overall_field_brier_max':.20},
      'stress':{'per_family_per_regime':12,
          'regimes':['VERY_WEAK_BELOW_SUPPORT','FAST_DRIFT_OOD','BAD_REFERENCE_LABELS_OOD',
                      'CORRELATED_WITNESS_OOD','LOW_FIDELITY_WITNESS_OOD'],
          'not_merged_with_CONFIRM':True},
      'reporting':{'guarded_and_unguarded_sensitivity_and_false_alarms':True,
         'selective_coverage_and_decided_error':True,
         'abstention_by_positive_and_negative_truth':True,
         'reference_only_alarm_rates':True,'Brier_full_class':True,
         'S4_baseline_on_same_worlds_without_witness':True,
         'blind_observations_only_before_score':True,
         'observational_alias_attribution':'NOT_IDENTIFIABLE',
         'independent_witnesses_synthetic_not_certified':True},
      'S1_S2_S3_S4_CONFIRM_ALREADY_VIEWED':True,
      'AUDIT':'RESERVED_UNEXECUTED',
      'externally_timestamped':False,'external_blinded_operator':False,
      'physical_reference_trust_certified':False,
      'research_claim_ceiling':'SOFT_ONLY','not_E3G_gaussian_multireturn_validation':True,
    }

def seed(part,fam,i,pr):
    return int.from_bytes(hashlib.sha256(f'E7-S5-NEW:{sha(pr)}:{part}:{fam}:{i}'.encode()).digest()[:8],'big')

def generate_cases(part,n,pr,regime='IN_SUPPORT'):
    from e7_s5_independent_generator import sample_world
    public=[];secret=[]
    for model in default_bank():
        for i in range(n):
            s=seed(part,model.mechanism,i,pr)
            obs,oracle=sample_world(model.to_dict(),s,epochs=pr['epochs'],regime=regime,
                 channel_dropout=pr['sensor_dropout'],reference_dropout=pr['reference_dropout'],
                 witness_dropout=pr['witness_dropout'])
            cid=sha({'S5':sha(pr),'partition':part,'family':model.mechanism,'i':i,'observation':sha(obs)})[:32]
            public.append({'case_id':cid,'partition':part,'source_digest':sha(obs),'observations':obs})
            secret.append({'case_id':cid,'source_digest':sha(obs),'oracle':oracle,'seed_oracle_only':s})
    random.Random(seed(part,'public-shuffle',0,pr)).shuffle(public)
    random.Random(seed(part,'secret-shuffle',0,pr)).shuffle(secret)
    return public,secret

def infer_one(obs,pr):return compare_s5(obs,holdout_start=pr['holdout_start'],threshold=pr['field_threshold'])
def baseline(obs):
    rows=[{k:v for k,v in row.items() if k!='reference_audits'} for row in obs]
    return compare_s4(rows)['physical_field_class_probability']

def predict_rows(source,pr,part):
    out=[]
    for case in source:
        if not isinstance(case,dict) or set(case)!={'case_id','partition','source_digest','observations'} or case['partition']!=part or sha(case['observations'])!=case['source_digest']:
            raise RuntimeError('S5 only observation-source records accepted in inference; no oracle')
        res=infer_one(case['observations'],pr)
        out.append({'case_id':case['case_id'],'source_digest':case['source_digest'],
                    'inference':res,'S4_baseline_probability':baseline(case['observations'])})
    return out

def score_rows(public,secret,predictions,pr):
    sp={r['case_id']:r for r in public};so={r['case_id']:r for r in secret}
    if len(sp)!=len(public) or len(so)!=len(secret) or len(sp)!=len(so) or len(predictions)!=len(sp):
        raise RuntimeError('S5 duplicate or incomplete partition')
    scored=[];seen=set()
    for v in predictions:
        key=v['case_id']
        if key in seen or key not in sp or key not in so:raise RuntimeError('S5 unjoined or duplicate inference')
        seen.add(key);pub=sp[key];truth=so[key]
        if v['source_digest']!=pub['source_digest'] or truth['source_digest']!=pub['source_digest'] or v['inference']['observation_digest']!=pub['source_digest']:
            raise RuntimeError('S5 source/oracle/inference hash mismatch')
        res=v['inference']
        if any(abs(q-.5)>1e-12 for q in res['equivalent_alias_conditional']):raise RuntimeError('S5 equivalence alias improperly identified')
        pos=truth['oracle']['true_family'] in POSITIVE
        dec=res['selective_decision']
        definite=dec in ('DETECT_FIELD_WITHIN_S5_FINITE_MODEL','NO_STRONG_FIELD_EVIDENCE')
        call=dec=='DETECT_FIELD_WITHIN_S5_FINITE_MODEL'
        scored.append({'case_id':key,'true_family':truth['oracle']['true_family'],'positive':pos,
            'probability':res['physical_field_class_probability'],'decision':dec,
            'guard':res['reference_guard']['status'],
            'guarded_detect':call,
            'posterior_only_detect':res['physical_field_class_probability']>=pr['field_threshold'],
            'S4_baseline_detect':v['S4_baseline_probability']>=pr['field_threshold'],
            'definite_decision':definite,
            'decided_error':definite and (call!=pos),
            'Brier':(res['physical_field_class_probability']-int(pos))**2,
            'heldout_mixture_log_score':res['heldout_mixture_log_score'],
            'heldout_null_log_score':res['heldout_independent_null_log_score'],
            'oracle_gain_below_support':any(x['true_probe_gain']<.15 or x['true_environment_gain']<.12 for x in truth['oracle']['latent_states_oracle_only']),
            'oracle_ever_corrupt_reference':any(x['true_reference_corruption_state']==1 for x in truth['oracle']['latent_states_oracle_only']),
            'oracle_regime':truth['oracle']['regime']})
    if len(seen)!=len(sp):raise RuntimeError('S5 incomplete scoring')
    return scored

def wilson(k,n,z=1.959963984540054):
    if n==0:return [None,None]
    p=k/n;d=1+z*z/n;c=(p+z*z/(2*n))/d
    w=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return [max(0,c-w),min(1,c+w)]

def summarize(rows,pr):
    n=len(rows);pos=sum(r['positive'] for r in rows);neg=n-pos
    def classrates(flag):
        tp=sum(r['positive'] and r[flag] for r in rows)
        fp=sum(not r['positive'] and r[flag] for r in rows)
        return {'positive_total':pos,'negative_total':neg,'true_positive':tp,'false_positive':fp,
          'sensitivity':tp/pos if pos else None,'false_positive_rate':fp/neg if neg else None,
          'sensitivity_wilson95':wilson(tp,pos),'false_positive_wilson95':wilson(fp,neg)}
    guarded=classrates('guarded_detect');raw=classrates('posterior_only_detect');old=classrates('S4_baseline_detect')
    definite=sum(r['definite_decision'] for r in rows);errors=sum(r['decided_error'] for r in rows)
    abstain=n-definite;guard_abstain=sum(r['guard']!='NOT_REJECTED_FINITE_REFERENCE_MODEL' for r in rows)
    coverage=definite/n;selective_risk=(errors/definite) if definite else None
    avg=lambda k:math.fsum(r[k] for r in rows)/n
    gates=pr['predeclared_gates_NOT_external_qualification']
    tests={'sensitivity_lower':guarded['sensitivity_wilson95'][0]>=gates['guarded_sensitivity_wilson_lower_min'],
      'false_positive_upper':guarded['false_positive_wilson95'][1]<=gates['guarded_false_positive_wilson_upper_max'],
      'decided_coverage':coverage>=gates['decided_coverage_min'],
      'decided_error':selective_risk is not None and selective_risk<=gates['decided_error_rate_max'],
      'full_Brier':avg('Brier')<=gates['overall_field_brier_max']}
    return {'cases':n,'counts_by_family':dict(sorted(Counter(x['true_family'] for x in rows).items())),
      'guarded':guarded,'unguarded':raw,'S4_fixed_old_baseline_same_new_worlds':old,
      'mean_field_class_Brier':avg('Brier'),
      'mean_holdout_mixture_log_score':avg('heldout_mixture_log_score'),
      'mean_holdout_null_log_score':avg('heldout_null_log_score'),
      'selective_coverage':coverage,'decided_worlds':definite,'abstained_worlds':abstain,
      'decided_error_count':errors,'selective_error_rate':selective_risk,
      'reference_integrity_abstentions':guard_abstain,
      'abstained_field_positives':sum(r['positive'] and not r['definite_decision'] for r in rows),
      'abstained_nonfields':sum(not r['positive'] and not r['definite_decision'] for r in rows),
      'decision_counts':dict(Counter(r['decision'] for r in rows)),
      'reference_guard_counts':dict(Counter(r['guard'] for r in rows)),
      'all_declared_gates_pass':all(tests.values()),
      'predeclared_gates':tests,'claim':'SOFT_ONLY',
      'mean_metrics_are_synthetic_in_model_only':True}

def develop(out):
    pr=spec()
    if (out/'SELECT_DEVELOPMENT.json').exists() or (out/'FROZEN_PROTOCOL.json').exists():raise RuntimeError('S5 development cannot be rerun')
    report={'status':'DEVELOPMENT_ONLY','candidate_protocol_sha256':sha(pr),'partitions':{},
      'previous_S1_S2_S3_S4_confirm_seen':True}
    for part in ('TRAIN','SELECT'):
        pub,sec=generate_cases(part,pr['partitions'][part]['per_family'],pr)
        p=predict_rows(pub,pr,part)
        rows=score_rows(pub,sec,p,pr)
        for name,records in [('OBSERVATIONS_ONLY',pub),('ORACLE_RESTRICTED',sec),
                             ('INFERENCE_DEVELOPMENT',p),('SCORING_DEVELOPMENT',rows)]:
            put_rows(out/f'{part}_{name}.jsonl',records)
        report['partitions'][part]=summarize(rows,pr)
    put(out/'SELECT_DEVELOPMENT.json',report)
    return report

def freeze(out):
    pr=spec()
    if (out/'FROZEN_PROTOCOL.json').exists() or (out/'PROTOCOL_LOCK.json').exists():raise RuntimeError('S5 frozen protocol already exists')
    development=json.loads((out/'SELECT_DEVELOPMENT.json').read_text())
    if development['candidate_protocol_sha256']!=sha(pr):raise RuntimeError('S5 development protocol mismatch')
    lock={'schema':'FFBBP_E7_S5_LOCAL_PRECONFIRM_SOURCE_LOCK_V1',
      'protocol_sha256':sha(pr),'development_sha256':digest(out/'SELECT_DEVELOPMENT.json'),
      'source_hashes':{k:digest(path) for k,path in SOURCES.items()},
      'frozen_before_CONFIRM_generation':True,'external_timestamp':False,
      'trusted_external_admin':False,'no_prior_CONFIRM_reuse':True}
    put(out/'FROZEN_PROTOCOL.json',pr);put(out/'PROTOCOL_LOCK.json',lock)
    return lock

def check(out):
    pr=json.loads((out/'FROZEN_PROTOCOL.json').read_text())
    lock=json.loads((out/'PROTOCOL_LOCK.json').read_text())
    if pr!=spec() or lock['protocol_sha256']!=sha(pr) or digest(out/'SELECT_DEVELOPMENT.json')!=lock['development_sha256']:
        raise RuntimeError('S5 frozen protocol identity mismatch')
    if any(digest(file)!=lock['source_hashes'][name] for name,file in SOURCES.items()):
        raise RuntimeError('S5 source changed after pre-confirmation freeze')
    return pr

def generate(out):
    pr=check(out)
    pub,sec=generate_cases('CONFIRM',pr['partitions']['CONFIRM']['per_family'],pr)
    put_rows(out/'CONFIRM_OBSERVATIONS_ONLY.jsonl',pub)
    put_rows(out/'CONFIRM_ORACLE_RESTRICTED.jsonl',sec)
    receipt={'cases':len(pub),'source_sha256':digest(out/'CONFIRM_OBSERVATIONS_ONLY.jsonl'),
      'oracle_sha256':digest(out/'CONFIRM_ORACLE_RESTRICTED.jsonl'),
      'frozen_protocol_digest':sha(pr),'truth_hidden_from_inference':True}
    put(out/'CONFIRM_ACQUISITION_RECEIPT.json',receipt)
    return receipt

def infer(out):
    pr=check(out);rec=json.loads((out/'CONFIRM_ACQUISITION_RECEIPT.json').read_text())
    if digest(out/'CONFIRM_OBSERVATIONS_ONLY.jsonl')!=rec['source_sha256']:raise RuntimeError('S5 source altered')
    public=read_rows(out/'CONFIRM_OBSERVATIONS_ONLY.jsonl')
    if len(public)!=len(FAMILIES)*pr['partitions']['CONFIRM']['per_family']:raise RuntimeError('S5 missing confirm observations')
    # This stage intentionally does NOT open the oracle file.
    preds=predict_rows(public,pr,'CONFIRM')
    put_rows(out/'CONFIRM_INFERENCE_ONLY.jsonl',preds)
    seal={'cases':len(preds),'source_sha256':rec['source_sha256'],
          'inference_sha256':digest(out/'CONFIRM_INFERENCE_ONLY.jsonl'),
          'oracle_file_opened':False,'no_refit':True}
    put(out/'CONFIRM_INFERENCE_SEAL.json',seal)
    return seal

def score(out):
    pr=check(out);acq=json.loads((out/'CONFIRM_ACQUISITION_RECEIPT.json').read_text())
    seal=json.loads((out/'CONFIRM_INFERENCE_SEAL.json').read_text())
    for file,d in [('CONFIRM_OBSERVATIONS_ONLY.jsonl',acq['source_sha256']),
                   ('CONFIRM_ORACLE_RESTRICTED.jsonl',acq['oracle_sha256']),
                   ('CONFIRM_INFERENCE_ONLY.jsonl',seal['inference_sha256'])]:
        if digest(out/file)!=d:raise RuntimeError('S5 seal mismatch '+file)
    rows=score_rows(read_rows(out/'CONFIRM_OBSERVATIONS_ONLY.jsonl'),
        read_rows(out/'CONFIRM_ORACLE_RESTRICTED.jsonl'),read_rows(out/'CONFIRM_INFERENCE_ONLY.jsonl'),pr)
    report=summarize(rows,pr)
    report.update({'status':'S5_NEW_CONFIRMATION_SCORED',
       'protocol_sha256':sha(pr),'source_sha256':acq['source_sha256'],
       'inference_sha256':seal['inference_sha256'],'oracle_sha256':acq['oracle_sha256'],
       'S1_S2_S3_S4_frozen_confirm_unchanged':True,
       'AUDIT_reserved':True,'not_external_calibration_certification':True})
    put_rows(out/'CONFIRM_SCORING_ORACLE_ONLY.jsonl',rows)
    put(out/'CONFIRM_SCIENCE_SUMMARY.json',report)
    return report

def stress_generate(out):
    pr=check(out)
    if not (out/'CONFIRM_SCIENCE_SUMMARY.json').exists():raise RuntimeError('S5 stress only after confirm scoring')
    pub=[];sec=[];n=pr['stress']['per_family_per_regime']
    for regime in pr['stress']['regimes']:
        p,o=generate_cases('STRESS_'+regime,n,pr,regime=regime)
        pub+=p;sec+=o
    put_rows(out/'STRESS_OBSERVATIONS_ONLY.jsonl',pub)
    put_rows(out/'STRESS_ORACLE_RESTRICTED.jsonl',sec)
    receipt={'cases':len(pub),'source_sha256':digest(out/'STRESS_OBSERVATIONS_ONLY.jsonl'),
       'oracle_sha256':digest(out/'STRESS_ORACLE_RESTRICTED.jsonl'),
       'regimes':pr['stress']['regimes'],'not_CONFIRM':True}
    put(out/'STRESS_ACQUISITION_RECEIPT.json',receipt)
    return receipt

def stress_infer(out):
    pr=check(out);receipt=json.loads((out/'STRESS_ACQUISITION_RECEIPT.json').read_text())
    if digest(out/'STRESS_OBSERVATIONS_ONLY.jsonl')!=receipt['source_sha256']:raise RuntimeError('S5 stress altered')
    rows=read_rows(out/'STRESS_OBSERVATIONS_ONLY.jsonl')
    if len(rows)!=7*pr['stress']['per_family_per_regime']*len(pr['stress']['regimes']):raise RuntimeError('S5 stress incomplete')
    predictions=[]
    for item in rows:
        if not item['partition'].startswith('STRESS_'):raise RuntimeError('S5 invalid stress partition')
        predictions+=predict_rows([item],pr,item['partition'])
    put_rows(out/'STRESS_INFERENCE_ONLY.jsonl',predictions)
    rec={'cases':len(predictions),'inference_sha256':digest(out/'STRESS_INFERENCE_ONLY.jsonl'),
         'oracle_file_opened':False}
    put(out/'STRESS_INFERENCE_SEAL.json',rec)
    return rec

def stress_score(out):
    pr=check(out);receipt=json.loads((out/'STRESS_ACQUISITION_RECEIPT.json').read_text())
    seal=json.loads((out/'STRESS_INFERENCE_SEAL.json').read_text())
    for filename,digest_value in [('STRESS_OBSERVATIONS_ONLY.jsonl',receipt['source_sha256']),
      ('STRESS_ORACLE_RESTRICTED.jsonl',receipt['oracle_sha256']),
      ('STRESS_INFERENCE_ONLY.jsonl',seal['inference_sha256'])]:
        if digest(out/filename)!=digest_value:raise RuntimeError('S5 stress stage modified: '+filename)
    public=read_rows(out/'STRESS_OBSERVATIONS_ONLY.jsonl')
    secret={x['case_id']:x for x in read_rows(out/'STRESS_ORACLE_RESTRICTED.jsonl')}
    preds={x['case_id']:x for x in read_rows(out/'STRESS_INFERENCE_ONLY.jsonl')}
    report={}
    for regime in pr['stress']['regimes']:
        part='STRESS_'+regime
        obs=[x for x in public if x['partition']==part]
        scored=score_rows(obs,[secret[x['case_id']] for x in obs],[preds[x['case_id']] for x in obs],pr)
        report[regime]=summarize(scored,pr)
    summary={'status':'S5_OOD_STRESS_NOT_CONFIRM','protocol_sha256':sha(pr),
       'stress_by_regime':report,'not_pooled_with_CONFIRM':True,
       'external_scientific_validation':False}
    put(out/'STRESS_SCIENCE_SUMMARY.json',summary)
    return summary

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',required=True,type=pathlib.Path)
    p.add_argument('--step',required=True,choices=['develop','freeze','generate','infer','score',
                                  'stress-generate','stress-infer','stress-score'])
    args=p.parse_args()
    operations={'develop':develop,'freeze':freeze,'generate':generate,'infer':infer,
        'score':score,'stress-generate':stress_generate,'stress-infer':stress_infer,
        'stress-score':stress_score}
    try:res=operations[args.step](args.out)
    except (ValueError,TypeError,KeyError,RuntimeError,FileNotFoundError) as exc:
        print(canonical({'status':'REFUSED','reason':str(exc)}),file=sys.stderr)
        return 2
    print(canonical(res));return 0
if __name__=='__main__':sys.exit(main())
