#!/usr/bin/env python3
"""Different Gauss-Jacobi orders on the SAME independent two-entity temporal law.
Convergence diagnostic only; NOT an interval or a second independent method.
"""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ffbbp.common import write_json
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.gaussian_multisensor_reference import GaussianPhysicalEpoch
from ffbbp.gaussian_group_bridge_two_entity_temporal_reference import two_entity_two_epoch_reference

if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('usage: python scripts/verify_e3g_joint_quadrature_convergence.py OUTPUT_JSON')
    model=GaussianGroupBridgeModel.from_dict(json.loads((ROOT/'examples/e3_g_joint_history/model.json').read_text()))
    epochs=[GaussianPhysicalEpoch.from_dict(x) for x in json.loads((ROOT/'examples/e3_g_joint_history/epochs.json').read_text())]
    lo=two_entity_two_epoch_reference(model,epochs,order=2,max_terms=200000)
    hi=two_entity_two_epoch_reference(model,epochs,order=3,max_terms=3000000)
    errors={
      'log_evidence':abs(lo['log_evidence']-hi['log_evidence']),
      'first_cardinality':max(abs(lo['cardinality_epoch0'][k]-hi['cardinality_epoch0'][k]) for k in lo['cardinality_epoch0']),
      'second_cardinality':max(abs(lo['cardinality_epoch1'][k]-hi['cardinality_epoch1'][k]) for k in lo['cardinality_epoch1']),
      'joint_cogroup_epoch0':abs(lo['p_cogroup_epoch0']-hi['p_cogroup_epoch0']),
      'first_epoch_field':max(abs(lo['field_epoch0'][k]-hi['field_epoch0'][k]) for k in lo['field_epoch0']),
    }
    bounds={k:0.0001 for k in errors}
    ok=all(errors[k]<=bounds[k] for k in errors)
    record={'scope':'one-two-epoch two-entity synthetic fixture numerical quadrature order comparison',
            'status':'PASS' if ok else 'FAIL','not_interval_certified':True,
            'not_independently_derived_second_method':True,
            'quadrature_order_low':2,'quadrature_order_high':3,
            'low_terms':lo['evaluated_complete_histories'],'high_terms':hi['evaluated_complete_histories'],
            'errors':errors,'engineering_thresholds':bounds,'claim':'SOFT_ONLY'}
    write_json(sys.argv[1],record)
    print(json.dumps(record,indent=2))
    raise SystemExit(0 if ok else 1)
