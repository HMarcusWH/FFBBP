"""Previously declared E7-S3 out-of-grid stress (separate from CONFIRM).
Three stages: generate -> infer -> score. Never change the frozen S3 protocol.
This does NOT validate arbitrary real-world calibration distributions.
"""
from __future__ import annotations
import argparse,json,pathlib,sys
from collections import Counter
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts'))
import e7_s3_study as frozen
from ffbbp.e7_mechanism_reference import sha
from ffbbp.e7_s2_probe import compare_s2


def generate(out):
    pr=frozen.check(out)
    rec,oracle=frozen.makecases('OOD_CALIBRATION_STRESS',pr['stress_partition']['per_family'],pr,ood=True)
    frozen.rows_put(out/'OOD_OBSERVATIONS_ONLY.jsonl',rec)
    frozen.rows_put(out/'OOD_ORACLE_RESTRICTED.jsonl',oracle)
    r={'cases':len(rec),'observations_sha256':frozen.digest(out/'OOD_OBSERVATIONS_ONLY.jsonl'),
       'oracle_sha256':frozen.digest(out/'OOD_ORACLE_RESTRICTED.jsonl'),
       'stress_not_part_of_confirm':True,'frozen_protocol_digest':sha(pr)}
    frozen.put(out/'OOD_ACQUISITION_RECEIPT.json',r)
    return r


def infer(out):
    pr=frozen.check(out)
    acq=json.loads((out/'OOD_ACQUISITION_RECEIPT.json').read_text())
    source=out/'OOD_OBSERVATIONS_ONLY.jsonl'
    if frozen.digest(source)!=acq['observations_sha256']:raise RuntimeError('OOD observed source changed')
    prediction=[]
    for row in frozen.rows_read(source):
        if set(row)!={'case_id','partition','source_digest','observations'} or row['partition']!='OOD_CALIBRATION_STRESS' or sha(row['observations'])!=row['source_digest']:
            raise RuntimeError('source roles/identity invalid')
        p=frozen.prediction(row['observations'],pr)
        prediction.append({'case_id':row['case_id'],'source_digest':row['source_digest'],
          'inference':p,'fixed_S2_baseline':compare_s2(row['observations'])['physical_field_class_probability']})
    frozen.rows_put(out/'OOD_INFERENCE_ONLY.jsonl',prediction)
    rec={'cases':len(prediction),'inference_sha256':frozen.digest(out/'OOD_INFERENCE_ONLY.jsonl'),
         'oracle_not_opened':True}
    frozen.put(out/'OOD_INFERENCE_SEAL.json',rec)
    return rec


def score(out):
    pr=frozen.check(out)
    acq=json.loads((out/'OOD_ACQUISITION_RECEIPT.json').read_text())
    seal=json.loads((out/'OOD_INFERENCE_SEAL.json').read_text())
    if frozen.digest(out/'OOD_ORACLE_RESTRICTED.jsonl')!=acq['oracle_sha256'] or frozen.digest(out/'OOD_INFERENCE_ONLY.jsonl')!=seal['inference_sha256']:
        raise RuntimeError('OOD source seal changed')
    truth={r['case_id']:r for r in frozen.rows_read(out/'OOD_ORACLE_RESTRICTED.jsonl')}
    records=[]
    for row in frozen.rows_read(out/'OOD_INFERENCE_ONLY.jsonl'):
        o=truth.pop(row['case_id'])['oracle'];f=row['inference'];p=f['physical_field_class_probability'];pos=o['true_family'] in frozen.POSITIVE
        records.append({'case_id':row['case_id'],'true_family':o['true_family'],
            'true_probe_gain_oracle_only':o['true_probe_gain'],
            'true_environment_gain_oracle_only':o['true_environment_gain'],
            'true_gain_grid_cell_posterior_mass':None,
            'prob':p,'positive':pos,'fixed_gain_S2_prob':row['fixed_S2_baseline'],
            'detect_guarded':f['selective_decision']=='DETECT_FIELD_WITHIN_FINITE_MODEL',
            'detect_posterior_only':p>=pr['threshold'],'decision':f['selective_decision'],
            'conditional_min':f['calibration_conditional_class_probability_range'][0],
            'brier':(p-int(pos))**2,
            'heldout_mixture_log_score':f['heldout_mixture_log_score'],
            'heldout_null_log_score':f['heldout_null_log_score']})
    if truth:raise RuntimeError('OOD oracle mismatch')
    outsum=frozen.aggregate(records,pr)
    outsum.update({'status':'E7_S3_OOD_CALIBRATION_STRESS_NOT_CONFIRM',
      'true_sensor_gains_not_in_admitted_grid':True,
      'stress_run_after_CONFIRM_scorable':True,
      'cannot_pooled_with_confirm':True,
      'predeclared_stress_regime':pr['stress_partition'],
      'no_external_calibration_coverage_claim':True})
    frozen.rows_put(out/'OOD_SCORING_ORACLE_ONLY.jsonl',records)
    frozen.put(out/'OOD_STRESS_SCIENCE_SUMMARY.json',outsum)
    return outsum

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True,type=pathlib.Path)
    p.add_argument('--step',choices=['generate','infer','score'],required=True)
    a=p.parse_args()
    try:
        r={'generate':generate,'infer':infer,'score':score}[a.step](a.out)
    except (ValueError,RuntimeError,KeyError,FileNotFoundError) as e:
        print(json.dumps({'status':'REFUSED','reason':str(e)}),file=sys.stderr)
        sys.exit(2)
    print(json.dumps(r,sort_keys=True))
