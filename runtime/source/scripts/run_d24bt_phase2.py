"""Generate a source-bound analytic D24BT Phase2 certificate (no native full guarantee)."""
import argparse,json
from ffbbp.d24bt_phase2_beta_shape_transport import CASES_PINNED, emit
p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--case',choices=CASES_PINNED,required=True);p.add_argument('--out',required=True)
a=p.parse_args();x=emit(a.source,a.case,a.out)
print(json.dumps({'case':a.case,'native_gate':x['original_native_history_numeric_gate'],
 'shape_only_hybrid_posterior_TV_upper_decimal':x['shape_only_hybrid_normalized_posterior_TV_upper_decimal'],
 'proof_scope':x['scope']}))
