#!/usr/bin/env python3
"""Frozen SOURCE-SEPARATED S8C software fault injection (NOT physical experiment)."""
from __future__ import annotations
import argparse,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from scripts.e7_s8_c_synthetic_generator import REGIMES,synthetic_case
from ffbbp.e7_s8_c_dependency_drift import audit_s8c
from ffbbp.common import Refusal

REPS=4
SOURCE_DEP=('ffbbp/e7_s8_c_dependency_drift.py','ffbbp/e7_s8_b_source_admission.py',
            'ffbbp/e7_s8_independent_calibration.py','ffbbp/e7_s5_reference_integrity.py',
            'scripts/e7_s8_c_synthetic_generator.py','scripts/e7_s8_c_study.py')
ENC=lambda d:(json.dumps(d,indent=2,sort_keys=True,ensure_ascii=False,allow_nan=False)+'\n').encode()
def filehash(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,obj):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(ENC(obj));return filehash(p)
def hash_sources():return {p:filehash(ROOT/p) for p in SOURCE_DEP}
def lock(out):
    p=json.loads((out/'FROZEN_PROTOCOL.json').read_text())
    if p['schema']!='FFBBP_E7_S8_C_FROZEN_FAULT_TEST_V1' or p['source_hashes']!=hash_sources():
        raise RuntimeError('source/protocol mutated after freeze')
    return p

def freeze(out):
    if (out/'FROZEN_PROTOCOL.json').exists():raise RuntimeError('cannot refreeze existing study')
    return save(out/'FROZEN_PROTOCOL.json',{
       'schema':'FFBBP_E7_S8_C_FROZEN_FAULT_TEST_V1','claim':'SOFT_ONLY',
       'source_hashes':hash_sources(),'regimes':list(REGIMES),'replicates':REPS,
       'epochs':2,'trials_per_sensor_epoch':4000,'familywise_alpha':0.05,
       'model':'PAIRED_CALIBRATION_WITNESS_AND_HALF_EPOCH_STABILITY_FALSIFIERS',
       'generator_roots':'DETERMINISTIC_PUBLIC_TEST_ONLY_NO_EXTERNAL_PHYSICAL_TRUTH',
       'protocol_frozen_locally_before_generated_cases':True,
       'independent_physical_authentication':False,'prospective_third_party_admin':False,
       'study_not_IID_FIELD_DETECTION_OR_REAL_SENSOR_BENCHMARK':True,
       'order':'freeze->generate(public+oracle)->infer(public only)->seal->score(oracle only)'})

def generate(out):
    p=lock(out)
    if (out/'PUBLIC_CASES.json').exists():raise RuntimeError('already generated')
    pub=[];oracle=[]
    for reg in p['regimes']:
        for j in range(p['replicates']):
            cid=reg+'_'+str(j).zfill(2)
            source,hidden=synthetic_case(cid,reg,trials=p['trials_per_sensor_epoch'],epochs=p['epochs'])
            pub.append(source);oracle.append(hidden)
    public_sha=save(out/'PUBLIC_CASES.json',pub)
    oracle_sha=save(out/'ORACLE_ONLY.json',oracle)
    return save(out/'GENERATION_RECEIPT.json',{'schema':'FFBBP_E7_S8_C_GENERATION_V1',
      'cases':len(pub),'public_sha256':public_sha,'sealed_oracle_sha256':oracle_sha,
      'generator_has_not_consulted_inference':True,'external_physical_truth':False})

def infer(out):
    lock(out)
    if (out/'SEALED_INFERENCE.json').exists():raise RuntimeError('inference already sealed')
    cases=json.loads((out/'PUBLIC_CASES.json').read_text())
    summary=[]
    for c in cases:
        try:
            a=audit_s8c(c['records'],c['signed_source'],c['source_trust'],c['signed_witness'],c['witness_trust'])
            status=a['status']
            diag={'status':status,'tests':a.get('tests',0),'correlation_flags':a.get('correlation_flags',0),
                  'drift_flags':a.get('drift_flags',0),'physical_truth_certified':a['physical_truth_certified']}
        except Refusal as exc:
            diag={'status':'REFUSED_INVALID_SIGNED_EVIDENCE','refusal_reason':str(exc),'tests':0,
                  'correlation_flags':0,'drift_flags':0,'physical_truth_certified':False}
        summary.append({'case_id':c['case_id'],**diag})
    inference_sha=save(out/'SEALED_INFERENCE.json',summary)
    return save(out/'INFERENCE_SEAL.json',{'schema':'FFBBP_E7_S8_C_INFERENCE_SEAL_V1',
       'public_sha256':filehash(out/'PUBLIC_CASES.json'),'inference_sha256':inference_sha,
       'oracle_not_read_before_inference_seal':True})

def score(out):
    lock(out)
    if (out/'SEALED_FAULT_SCORE.json').exists():raise RuntimeError('score already sealed')
    seal=json.loads((out/'INFERENCE_SEAL.json').read_text())
    if seal['public_sha256']!=filehash(out/'PUBLIC_CASES.json') or seal['inference_sha256']!=filehash(out/'SEALED_INFERENCE.json'):
        raise RuntimeError('stage hash mismatch, scoring forbidden')
    inf=json.loads((out/'SEALED_INFERENCE.json').read_text())
    oracle=json.loads((out/'ORACLE_ONLY.json').read_text())
    assert len(inf)==len(oracle)==REPS*len(REGIMES)
    expected={
       'INDEPENDENT_COMPLETE':'NOT_REJECTED_CONDITIONAL',
       'CORRELATED_WITNESS':'ABSTAIN_CORRELATED_',
       'WITHIN_EPOCH_DRIFT':'ABSTAIN_WITHIN_EPOCH_DRIFT_',
       'MISSING_WITNESS':'ABSTAIN_UNSUPPORTED_PAIRED_COVERAGE',
       'TAMPERED_WITNESS_SIGNATURE':'REFUSED_INVALID_SIGNED_EVIDENCE',
       'SIGNED_COLLUDING_FALSE':'NOT_REJECTED_CONDITIONAL',
       'SELECTED_OUTCOME_MISSING':'ABSTAIN_S8B_SOURCE_NOT_ADMITTED'}
    agg={}
    for i,o in zip(inf,oracle):
        assert i['case_id']==o['case_id']
        k=o['regime'];x=agg.setdefault(k,{'cases':0,'passes_expected_fault_fixture':0,
                                      'not_rejected':0,'refusals_or_abstentions':0,
                                      'correlation_flags':0,'drift_flags':0,'realworld_truth_certificates':0})
        x['cases']+=1
        matched=i['status'].startswith(expected[k])
        if matched:x['passes_expected_fault_fixture']+=1
        if i['status']=='NOT_REJECTED_CONDITIONAL':x['not_rejected']+=1
        else:x['refusals_or_abstentions']+=1
        x['correlation_flags']+=i['correlation_flags'];x['drift_flags']+=i['drift_flags']
        x['realworld_truth_certificates']+=int(i['physical_truth_certified'])
    return save(out/'SEALED_FAULT_SCORE.json',{'schema':'FFBBP_E7_S8_C_SYNTHETIC_FAULT_SCORE_V1',
       'claim':'SOFT_ONLY','protocol_sha256':filehash(out/'FROZEN_PROTOCOL.json'),
       'source_sha256':seal['public_sha256'],'inference_sha256':seal['inference_sha256'],
       'oracle_sha256':filehash(out/'ORACLE_ONLY.json'),
       'cases':len(inf),'results':agg,
       'independent_physical_source_authenticity':False,
       'real_world_signatures_key_roots':'NOT_ESTABLISHED',
       'statistical_scope':'FINITE_FIXED_ROSTER_SYNTHETIC_FISHER_NULLS_CONDITIONAL_ONLY',
       'negative':'SIGNED_COLLUDING_FALSE_PHYSICAL_DATA_IS_NOT_DETECTED_BY_INDEPENDENCE_OR_STABILITY_CHECK',
       'no_field_power_or_E3G_qualification':True})

def replay(out):
    lock(out)
    with tempfile.TemporaryDirectory() as d:
        tmp=Path(d);(tmp/'FROZEN_PROTOCOL.json').write_bytes((out/'FROZEN_PROTOCOL.json').read_bytes())
        for stage in ('generate','infer','score'):
            subprocess.run([sys.executable,str(Path(__file__).resolve()),'--stage',stage,'--out',str(tmp)],check=True,capture_output=True)
        files=('FROZEN_PROTOCOL.json','PUBLIC_CASES.json','ORACLE_ONLY.json',
               'GENERATION_RECEIPT.json','SEALED_INFERENCE.json','INFERENCE_SEAL.json','SEALED_FAULT_SCORE.json')
        assert all((out/f).read_bytes()==(tmp/f).read_bytes() for f in files)
        return {name:filehash(out/name) for name in files}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--stage',required=True,choices=('freeze','generate','infer','score','replay'))
    p.add_argument('--out',required=True);args=p.parse_args()
    dest=Path(args.out);dest.mkdir(parents=True,exist_ok=True)
    result=globals()[args.stage](dest)
    print('PASS',args.stage,result if args.stage=='replay' else result[:20])
