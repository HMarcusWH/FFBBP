#!/usr/bin/env python3
"""Stage-isolated *synthetic* S8-B source custody falsification campaign.

For source integrity/abstention mechanics only; not an external calibrated
sensor, blinded administrator, real-time source authentication or new E3/G
mechanism-detection validation. No parameter selection occurs here.
"""
from __future__ import annotations
import argparse,copy,hashlib,json,tempfile,subprocess,sys
from pathlib import Path
# Support 'python scripts/e7_s8_b_study.py' and 'python -m scripts...'
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from scripts.e7_s8_b_synthetic_generator import build_synthetic_signed,all_unavailable_records
from ffbbp.e7_s8_b_source_admission import compare_s8b
from ffbbp.common import Refusal

ROOT=Path(__file__).resolve().parents[1]
DEP=[
  'ffbbp/e7_s8_b_source_admission.py',
  'ffbbp/e7_s8_independent_calibration.py',
  'ffbbp/e7_s5_reference_integrity.py',
  'ffbbp/e7_mechanism_reference.py',
  'scripts/e7_s8_b_synthetic_generator.py',
  'scripts/e7_s8_b_study.py',
]
REGIMES=('IN_SUPPORT_COMPLETE','WEAK_COMPLETE','OUTCOME_SELECTED_MISSING',
         'RANDOM_MISSING','MEASUREMENT_SIGNATURE_TAMPER','SIGNED_FALSE_PHYSICAL_RECORD')
REPS=4

def encode(x):return (json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def put(p,obj):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    data=encode(obj);p.write_bytes(data)
    return hashlib.sha256(data).hexdigest()
def filehash(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def sha(o):return hashlib.sha256(json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
def source_hashes():return {p:filehash(ROOT/p) for p in DEP}

def require_lock(out):
    protocol=json.loads((out/'FROZEN_PROTOCOL.json').read_text())
    assert protocol['schema']=='FFBBP_E7_S8_B_FROZEN_SYNTHETIC_V1'
    assert protocol['source_hashes']==source_hashes(),'frozen source code was modified'
    assert tuple(protocol['regimes'])==REGIMES
    return protocol

def freeze(out):
    if (out/'FROZEN_PROTOCOL.json').exists():raise RuntimeError('do not overwrite frozen S8B protocol')
    protocol={'schema':'FFBBP_E7_S8_B_FROZEN_SYNTHETIC_V1',
              'study':'SIGNED_CALIBRATION_SOURCE_CUSTODY_NOT_FIELD_DETECTION',
              'source_hashes':source_hashes(),
              'epochs':2,'trials_per_sensor_epoch':4000,
              'cases_per_regime':REPS,'regimes':list(REGIMES),
              'fully_external_physical_source_verified':False,
              'precommit_external_timestamp_verified':False,
              'split':'GENERATE_PUBLIC_AND_SEALED_ORACLE_THEN_INFER_PUBLIC_ONLY_THEN_SCORE',
              'claim':'SOFT_ONLY','no_threshold_tuning':True}
    return put(out/'FROZEN_PROTOCOL.json',protocol)

def generate(out):
    p=require_lock(out)
    if (out/'PUBLIC_DOSSIERS.json').exists():raise RuntimeError('study generation already frozen')
    records=all_unavailable_records(p['epochs']);public=[];oracle=[]
    for reg in REGIMES:
        for j in range(REPS):
            case=reg+f'_{j:02d}'
            weak=reg in ('WEAK_COMPLETE','OUTCOME_SELECTED_MISSING')
            missing='drop_failures' if reg=='OUTCOME_SELECTED_MISSING' else ('drop_every_seventh' if reg=='RANDOM_MISSING' else 'complete')
            correct=4 if weak else 8
            trust,dossier=build_synthetic_signed(records,run_id='S8B_STUDY_TEST_ONLY_'+case,
                            n=p['trials_per_sensor_epoch'], correct_numerator=correct,
                            missing_style=missing)
            if reg=='MEASUREMENT_SIGNATURE_TAMPER':
                # Adversarial post-signature manipulation cannot be accepted.
                b=dossier['measurements']['blocks'][0]
                b['response_b64']='AAAA' + b['response_b64'][4:]
            public.append({'case_id':case,'records':records,'trust':trust,'signed':dossier})
            oracle.append({'case_id':case,'regime':reg,
                           'physical_data_truth_verified_external':False,
                           'synthetic_true_correct_fraction':0.4 if reg=='SIGNED_FALSE_PHYSICAL_RECORD' else correct/10,
                           'physical_truth_source':'CONSTRUCTED_COUNTEREXAMPLE' if reg=='SIGNED_FALSE_PHYSICAL_RECORD' else 'SYNTHETIC_GENERATOR',
                           'source_malicious':reg in ('MEASUREMENT_SIGNATURE_TAMPER','SIGNED_FALSE_PHYSICAL_RECORD')})
    pubsha=put(out/'PUBLIC_DOSSIERS.json',public)
    oraclehash=put(out/'ORACLE_ONLY_FOR_SCORING.json',oracle)
    return put(out/'GENERATION_RECEIPT.json',{'protocol_sha256':filehash(out/'FROZEN_PROTOCOL.json'),
        'public_sha256':pubsha,'oracle_sha256':oraclehash,
        'number_cases':len(public),'source_roles_test_keys_only':True,
        'external_truth_authenticated':False})

def infer(out):
    require_lock(out)
    if (out/'SEALED_OBSERVATION_ONLY_INFERENCE.json').exists():raise RuntimeError('study infer already sealed')
    receipt=json.loads((out/'GENERATION_RECEIPT.json').read_text())
    if filehash(out/'PUBLIC_DOSSIERS.json')!=receipt['public_sha256']:
        raise RuntimeError('public source bytes changed after generating')
    # Strictly does NOT open ORACLE_ONLY_FOR_SCORING.json.
    public=json.loads((out/'PUBLIC_DOSSIERS.json').read_text());results=[]
    for case in public:
        try:
            r=compare_s8b(case['records'],case['signed'],case['trust'])
            status=r['admission']['status'];cal=r.get('calibration') or {}
            results.append({'case_id':case['case_id'],'admission_status':status,
                'conditional_decision':r['s8_conditional_decision'],
                's8a_calibration_status':cal.get('status','NOT_RUN'),
                'physical_source_certified':False})
        except Refusal as e:
            results.append({'case_id':case['case_id'],'admission_status':'REFUSED_SOURCE_INTEGRITY',
                'conditional_decision':'REFUSED_SOURCE_INTEGRITY',
                's8a_calibration_status':'NOT_RUN','physical_source_certified':False,
                'reason':str(e)})
    resultsha=put(out/'SEALED_OBSERVATION_ONLY_INFERENCE.json',results)
    return put(out/'INFERENCE_SEAL.json',{'public_sha256':receipt['public_sha256'],
        'inference_sha256':resultsha,'truth_oracle_opened_during_inference':False,
        'claim':'SOFT_ONLY'})

def score(out):
    require_lock(out)
    if (out/'SEALED_S8_B_SCORE.json').exists():raise RuntimeError('score already sealed')
    seal=json.loads((out/'INFERENCE_SEAL.json').read_text())
    if filehash(out/'PUBLIC_DOSSIERS.json')!=seal['public_sha256'] or \
       filehash(out/'SEALED_OBSERVATION_ONLY_INFERENCE.json')!=seal['inference_sha256']:
        raise RuntimeError('not permitted to open oracle before inference seal')
    inference=json.loads((out/'SEALED_OBSERVATION_ONLY_INFERENCE.json').read_text())
    oracle=json.loads((out/'ORACLE_ONLY_FOR_SCORING.json').read_text())
    m={r['case_id']:r for r in inference};by={}
    for o in oracle:
        row=m[o['case_id']];reg=o['regime']
        x=by.setdefault(reg,{'worlds':0,'signed_complete_admitted':0,
          'provenance_or_missingness_refusals':0,'conditional_below_support_abstentions':0,
          'conditional_s8a_not_rejected':0,'physical_truth_certifications':0})
        x['worlds']+=1
        if row['admission_status']=='CONDITIONALLY_ADMITTED_PINNED_SIGNED_COMPLETE_ROSTER':
            x['signed_complete_admitted']+=1
        else:x['provenance_or_missingness_refusals']+=1
        if row['s8a_calibration_status']=='ABSTAIN_BELOW_SUPPORTED_CALIBRATION':
            x['conditional_below_support_abstentions']+=1
        if row['s8a_calibration_status']=='NOT_REJECTED_CONDITIONAL':
            x['conditional_s8a_not_rejected']+=1
        if row['physical_source_certified']:x['physical_truth_certifications']+=1
    return put(out/'SEALED_S8_B_SCORE.json',{'schema':'FFBBP_E7_S8_B_SYNTHETIC_CUSTODY_V1',
       'claim':'SOFT_ONLY','study_description':'CRYPTOGRAPHIC_ROSTER_AND_SELECTION_FALSIFIER_ONLY',
       'source_authenticity_external':False,'trusted_timestamp_external':False,
       'realworld_selection_assumptions_proved':False,
       'protocol_sha256':filehash(out/'FROZEN_PROTOCOL.json'),
       'public_sha256':seal['public_sha256'],
       'inference_sha256':seal['inference_sha256'],
       'oracle_sha256':filehash(out/'ORACLE_ONLY_FOR_SCORING.json'),
       'results':by,'cases':len(oracle),
       'warning':'COMPLETELY_SIGNED_FALSE_PHYSICAL_RECORD_CAN_PASS; NO SENSOR TRUTH CERTIFICATE'})

def replay(out):
    require_lock(out)
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        for name in ('FROZEN_PROTOCOL.json',):
            (tmp/name).write_bytes((out/name).read_bytes())
        for stage in ('generate','infer','score'):
            subprocess.run([sys.executable,str(Path(__file__).resolve()),'--stage',stage,'--out',str(tmp)],check=True)
        names=['FROZEN_PROTOCOL.json','PUBLIC_DOSSIERS.json','ORACLE_ONLY_FOR_SCORING.json',
            'GENERATION_RECEIPT.json','SEALED_OBSERVATION_ONLY_INFERENCE.json',
            'INFERENCE_SEAL.json','SEALED_S8_B_SCORE.json']
        assert all((tmp/n).read_bytes()==(out/n).read_bytes() for n in names)
        return {n:filehash(out/n) for n in names}

if __name__=='__main__':
    arg=argparse.ArgumentParser()
    arg.add_argument('--stage',required=True,choices=['freeze','generate','infer','score','replay'])
    arg.add_argument('--out',required=True)
    a=arg.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    result=globals()[a.stage](out)
    print('PASS',a.stage,result if a.stage=='replay' else result[:16])
