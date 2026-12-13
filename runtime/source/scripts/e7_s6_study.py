"""E7-S6 finite selective-risk study with separate observation/oracle custody.

A fixed policy family and selection method are locked before SELECT.
SELECT chooses a candidate (or abstain-all), then a second source seal is made
before independent CONFIRM generation. Stress is always reported separately.
Neither hash lock is a trusted external timestamp or independent blind admin.
"""
from __future__ import annotations
import argparse,hashlib,json,math,pathlib,random,sys
from collections import Counter
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts')]
from ffbbp.common import Refusal
from ffbbp.e7_mechanism_reference import canonical,sha,default_bank,FAMILIES
from ffbbp.e7_s6_selective_risk import (CANDIDATES,ALPHA,TARGET_ERROR,MIN_SELECT_COVERAGE,MIN_SELECTED,
    POSITIVE,features,metrics,select_policy,audit_features)

SOURCES={
 'e7_bank':ROOT/'ffbbp/e7_mechanism_reference.py',
 'e7_s2_emission':ROOT/'ffbbp/e7_s2_probe.py',
 'e7_s4_calibration':ROOT/'ffbbp/e7_s4_drifting_calibration.py',
 'e7_s5_model':ROOT/'ffbbp/e7_s5_reference_integrity.py',
 'e7_s5_generator':ROOT/'scripts/e7_s5_independent_generator.py',
 'e7_s6_policy':ROOT/'ffbbp/e7_s6_selective_risk.py',
 'e7_s6_study':pathlib.Path(__file__).resolve(),
}

def digest(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def put(p,obj):
    if p.exists():raise RuntimeError('S6 immutable output exists: '+p.name)
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')
def putrows(p,rows):
    if p.exists():raise RuntimeError('S6 immutable output exists: '+p.name)
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('w',encoding='utf-8') as f:
        for row in rows:f.write(canonical(row)+'\n')
def readrows(p):return [json.loads(x) for x in p.read_text(encoding='utf-8').splitlines() if x]

def design():
    return {'schema':'FFBBP_E7_S6_PRESELECTIVE_AUDIT_DESIGN_V2',
        'software':'ffbbp-runtime 2.0.0.post2.dev25', 'date':'2026-10-14',
        'source':'E7-S5 independently simulated finite HMM, source/oracle split',
        'candidate_family':list(CANDIDATES), 'risk_upper':'ONE_SIDED_EXACT_CLOPPER_PEARSON',
        'familywise_confidence':1-ALPHA,'bonferroni_alpha_per_candidate':ALPHA/len(CANDIDATES),
        'target_selective_error_upper':TARGET_ERROR,
        'minimum_SELECT_coverage':MIN_SELECT_COVERAGE,'minimum_SELECT_selected_count':MIN_SELECTED,
        'selection':'max coverage among eligible, then lower bound, then ID; otherwise abstain all',
        'positive_mechanisms':sorted(POSITIVE),
        'sensor_model':'S5_DYNAMICS_AND_FALLIBLE_REFERENCE_FIXED_UNCHANGED',
        'epochs':16,'dropout':{'channels':.10,'reference':.13,'witness':.12},
        'sampling':'IID_UNIFORM_MODEL_MIXTURE_FOR_SELECT_AND_CONFIRM; FIXED_STRATA_ONLY_FOR_SEPARATE_OOD',
        'partitions':{'SELECT_per_family':24,'CONFIRM_per_family':24,'AUDIT_per_family_reserved':24,
                      'STRESS_per_family_per_regime':4},
        'stress_regimes':['VERY_WEAK_BELOW_SUPPORT','BAD_REFERENCE_LABELS_OOD','LOW_FIDELITY_WITNESS_OOD'],
        'seed':'SHA256 of complete design/frozen protocol digest, stage, ordinal, mechanism draw and regime; deterministic simulation only',
        'claim':'SOFT_ONLY','IID_same_source_design_required_for_SELECT_bound':True,
        'out_of_support_shift_NOT_covered_by_SELECT_bound':True,
        'no_sensitivity_or_causal_guarantee_from_selective_risk_bound':True,
        'S5_confirm_already_seen_and_NOT_reused_as_new_confirm':True,
        'external_timestamp_or_blinded_administrator':False,
        'AUDIT':'RESERVED_UNEXECUTED',
        'not_general_E3G_or_realworld_mechanism_validation':True}

def seed(stage,fam,i,key,regime):
    return int.from_bytes(hashlib.sha256(f'S6-V2-NEW:{key}:{stage}:{fam}:{i}:{regime}'.encode()).digest()[:8],'big')

def generate_cases(stage,per_family,key,pr,regime='IN_SUPPORT'):
    # Imports generator only during acquisition, never in inference function.
    from e7_s5_independent_generator import sample_world
    public=[];secret=[]
    bank=default_bank()
    if stage in ('SELECT','CONFIRM'):
        # One independent model-family draw per world from the declared 1/7 prior.
        # The SELECT exact binomial bound needs IID examples from this mixture;
        # a fixed quota of cases per family would violate that assumption.
        jobs=[(i,random.Random(seed(stage,'FAMILY_DRAW',i,key,regime)).choice(bank))
              for i in range(len(bank)*per_family)]
    else:
        # OOD is intentionally stratified to expose each mechanism separately.
        # Never transfer the IID SELECT risk statement to this regime.
        jobs=[(j*per_family+i,m) for j,m in enumerate(bank) for i in range(per_family)]
    for i,m in jobs:
        s=seed(stage,m.mechanism,i,key,regime)
        obs,oracle=sample_world(m.to_dict(),s,epochs=pr['epochs'],regime=regime,
            channel_dropout=pr['dropout']['channels'],
            reference_dropout=pr['dropout']['reference'],
            witness_dropout=pr['dropout']['witness'])
        cid=sha({'stage':stage,'key':key,'regime':regime,'mechanism':m.mechanism,'i':i,'source':sha(obs)})[:32]
        public.append({'case_id':cid,'partition':stage,'source_digest':sha(obs),'observations':obs})
        secret.append({'case_id':cid,'source_digest':sha(obs), 'truth':oracle})
    random.Random(seed(stage,'PUBLIC',0,key,regime)).shuffle(public)
    random.Random(seed(stage,'ORACLE',0,key,regime)).shuffle(secret)
    return public,secret

def predict(public,part):
    out=[];seen=set()
    for row in public:
        if not isinstance(row,dict) or set(row)!={'case_id','partition','source_digest','observations'} or row['partition']!=part:
            raise Refusal('S6 strict observation-only input: oracle or missing fields')
        if row['case_id'] in seen:raise Refusal('S6 duplicate case id')
        seen.add(row['case_id'])
        if sha(row['observations'])!=row['source_digest']:raise Refusal('S6 source digest mismatch')
        out.append({'case_id':row['case_id'],'source_digest':row['source_digest'],
                    'features':features(row['observations'])})
    return out

def score(public,secret,preds):
    src={x['case_id']:x for x in public};oracle={x['case_id']:x for x in secret};p={x['case_id']:x for x in preds}
    if len(src)!=len(public) or len(oracle)!=len(secret) or len(p)!=len(preds) or set(src)!=set(oracle) or set(src)!=set(p):
        raise Refusal('S6 source/oracle/prediction partition cardinality mismatch')
    out=[]
    for key in sorted(src):
        a,b,c=src[key],oracle[key],p[key]
        if a['source_digest']!=b['source_digest'] or a['source_digest']!=c['source_digest'] or a['source_digest']!=c['features']['observation_digest']:
            raise Refusal('S6 evidence digest mismatch')
        if c['features']['model_alias_attribution']!='NOT_IDENTIFIABLE':raise Refusal('S6 alias incorrectly identified')
        out.append({'case_id':key,'positive':b['truth']['true_family'] in POSITIVE,
            'true_family':b['truth']['true_family'], 'regime':b['truth']['regime'],
            'physical_field_probability':c['features']['physical_field_probability'],
            'reference_guard':c['features']['reference_guard']})
    return out

def init(out):
    pr=design();put(out/'DESIGN_PROTOCOL.json',pr)
    lock={'schema':'FFBBP_E7_S6_PRESELECT_DESIGN_LOCK_V1', 'design_sha256':sha(pr),
          'source_hashes':{name:digest(p) for name,p in SOURCES.items()},
          'created_before_SELECT':True,'trusted_external_timestamp':False}
    put(out/'DESIGN_LOCK.json',lock);return lock

def check_design(out):
    pr=json.loads((out/'DESIGN_PROTOCOL.json').read_text())
    lock=json.loads((out/'DESIGN_LOCK.json').read_text())
    if pr!=design() or sha(pr)!=lock['design_sha256']:raise Refusal('S6 design changed')
    if any(digest(p)!=lock['source_hashes'][name] for name,p in SOURCES.items()):
        raise Refusal('S6 source mutated after design lock')
    return pr

def develop(out):
    pr=check_design(out)
    public,secret=generate_cases('SELECT',pr['partitions']['SELECT_per_family'],sha(pr),pr)
    results=predict(public,'SELECT');truth=score(public,secret,results)
    plan=select_policy(truth)
    putrows(out/'SELECT_OBSERVATIONS_ONLY.jsonl',public)
    putrows(out/'SELECT_ORACLE_RESTRICTED.jsonl',secret)
    putrows(out/'SELECT_INFERENCE_ONLY.jsonl',results)
    putrows(out/'SELECT_SCORING_ORACLE_ONLY.jsonl',truth)
    put(out/'SELECT_CANDIDATE_ASSESSMENT.json',plan)
    return {'select_status':plan['status'],'selected':plan['selected'],
            'cases':len(public),'eligible':sum(x['admissible'] for x in plan['candidate_results'])}

def freeze(out):
    pr=check_design(out)
    old=json.loads((out/'SELECT_CANDIDATE_ASSESSMENT.json').read_text())
    truth=readrows(out/'SELECT_SCORING_ORACLE_ONLY.jsonl')
    if old!=select_policy(truth):raise Refusal('S6 SELECT policy changed')
    frozen={**pr,'selected':old['selected'],'SELECT_evidence_hash':digest(out/'SELECT_SCORING_ORACLE_ONLY.jsonl'),
            'SELECT_candidate_hash':digest(out/'SELECT_CANDIDATE_ASSESSMENT.json'),
            'frozen_before_new_confirm_generation':True}
    lock={'schema':'FFBBP_E7_S6_PRECONFIRM_SOURCE_LOCK_V1',
        'frozen_sha256':sha(frozen),'design_sha256':sha(pr),
        'source_hashes':{name:digest(p) for name,p in SOURCES.items()},
        'externally_timestamped':False,'blind_external_admin':False,
        'confirm_not_available_when_selected':True}
    put(out/'FROZEN_PROTOCOL.json',frozen);put(out/'PRECONFIRM_LOCK.json',lock)
    return {'frozen_sha256':sha(frozen),'selected':old['selected'],'no_external_timestamp':True}

def check_frozen(out):
    pr=check_design(out)
    frozen=json.loads((out/'FROZEN_PROTOCOL.json').read_text());lock=json.loads((out/'PRECONFIRM_LOCK.json').read_text())
    if sha(frozen)!=lock['frozen_sha256'] or pr['schema']!=frozen['schema'] or frozen['SELECT_evidence_hash']!=digest(out/'SELECT_SCORING_ORACLE_ONLY.jsonl') or frozen['SELECT_candidate_hash']!=digest(out/'SELECT_CANDIDATE_ASSESSMENT.json'):
        raise Refusal('S6 frozen identity mismatch')
    if any(digest(p)!=lock['source_hashes'][name] for name,p in SOURCES.items()):raise Refusal('S6 source changed after freeze')
    candidate=json.loads((out/'SELECT_CANDIDATE_ASSESSMENT.json').read_text())['selected']
    if candidate!=frozen['selected']:raise Refusal('S6 frozen selection changed')
    return frozen

def generate(out,part,regimes=None):
    fr=check_frozen(out);key=sha(fr)
    if part=='CONFIRM':
        public,secret=generate_cases(part,fr['partitions']['CONFIRM_per_family'],key,fr)
    elif part=='STRESS':
        public=[];secret=[]
        for r in fr['stress_regimes']:
            a,b=generate_cases('STRESS_'+r,fr['partitions']['STRESS_per_family_per_regime'],key,fr,regime=r)
            public+=a;secret+=b
    else:raise Refusal('S6 unknown acquisition partition')
    putrows(out/(part+'_OBSERVATIONS_ONLY.jsonl'),public)
    putrows(out/(part+'_ORACLE_RESTRICTED.jsonl'),secret)
    receipt={'partition':part,'cases':len(public),'source_sha256':digest(out/(part+'_OBSERVATIONS_ONLY.jsonl')),
             'oracle_sha256':digest(out/(part+'_ORACLE_RESTRICTED.jsonl')),
             'frozen_sha256':key,'no_oracle_in_inference':True,
             'OOD_not_pooled' if part=='STRESS' else 'not_SELECT':True}
    put(out/(part+'_ACQUISITION_RECEIPT.json'),receipt)
    return receipt

def infer(out,part):
    fr=check_frozen(out)
    receipt=json.loads((out/(part+'_ACQUISITION_RECEIPT.json')).read_text())
    if digest(out/(part+'_OBSERVATIONS_ONLY.jsonl'))!=receipt['source_sha256']:raise Refusal('S6 acquisition source mutated')
    public=readrows(out/(part+'_OBSERVATIONS_ONLY.jsonl'))
    predictions=[]
    if part=='CONFIRM':predictions=predict(public,part)
    elif part=='STRESS':
        for item in public:predictions.extend(predict([item],item['partition']))
    else:raise Refusal('S6 inference partition')
    if len(predictions)!=receipt['cases']:raise Refusal('S6 incomplete inference')
    # No call to *_ORACLE_RESTRICTED in this function.
    putrows(out/(part+'_INFERENCE_ONLY.jsonl'),predictions)
    seal={'partition':part,'source_sha256':receipt['source_sha256'],
          'inference_sha256':digest(out/(part+'_INFERENCE_ONLY.jsonl')),
          'selected_policy_id':fr['selected']['id'] if fr['selected'] else None,
          'oracle_opened_by_inference':False,'no_refit':True}
    put(out/(part+'_INFERENCE_SEAL.json'),seal)
    return seal

def score_partition(out,part):
    fr=check_frozen(out)
    rec=json.loads((out/(part+'_ACQUISITION_RECEIPT.json')).read_text())
    seal=json.loads((out/(part+'_INFERENCE_SEAL.json')).read_text())
    for name,h in [(part+'_OBSERVATIONS_ONLY.jsonl',rec['source_sha256']),
                   (part+'_ORACLE_RESTRICTED.jsonl',rec['oracle_sha256']),
                   (part+'_INFERENCE_ONLY.jsonl',seal['inference_sha256'])]:
        if digest(out/name)!=h:raise Refusal('S6 acquired/sealed evidence modified '+name)
    public=readrows(out/(part+'_OBSERVATIONS_ONLY.jsonl'))
    oracle=readrows(out/(part+'_ORACLE_RESTRICTED.jsonl'))
    p=readrows(out/(part+'_INFERENCE_ONLY.jsonl'))
    joined=score(public,oracle,p)
    if part=='CONFIRM':
        report=audit_features(joined,fr['selected'])
        report['in_model_SELECT_simultaneous_risk_bound_not_a_CONFIRM_guarantee']=True
        report['frozen_sha256']=sha(fr)
        report['all_source_rows_scored']=len(joined)
    elif part=='STRESS':
        report={'status':'OOD_NOT_POOLED_WITH_CONFIRM','by_regime':{},'frozen_sha256':sha(fr)}
        for regime in fr['stress_regimes']:
            subset=[x for x in joined if x['regime']==regime]
            report['by_regime'][regime]=audit_features(subset,fr['selected'])
        report['all_source_rows_scored']=len(joined)
    else:raise Refusal('S6 score partition')
    putrows(out/(part+'_SCORING_ORACLE_ONLY.jsonl'),joined)
    put(out/(part+'_SCIENCE_SUMMARY.json'),report)
    return report

OPERATIONS={'design':init,'develop':develop,'freeze':freeze,
            'generate':lambda out:generate(out,'CONFIRM'),
            'infer':lambda out:infer(out,'CONFIRM'),
            'score':lambda out:score_partition(out,'CONFIRM'),
            'stress-generate':lambda out:generate(out,'STRESS'),
            'stress-infer':lambda out:infer(out,'STRESS'),
            'stress-score':lambda out:score_partition(out,'STRESS')}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--step',choices=list(OPERATIONS),required=True)
    ap.add_argument('--out',type=pathlib.Path,required=True)
    args=ap.parse_args()
    try:r=OPERATIONS[args.step](args.out)
    except (Refusal,RuntimeError,KeyError,ValueError,FileNotFoundError,TypeError) as e:
        print(canonical({'status':'REFUSED','reason':str(e)}),file=sys.stderr);return 2
    print(canonical(r));return 0
if __name__=='__main__':raise SystemExit(main())
