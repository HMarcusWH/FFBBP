"""D24AD-1 W3 selected-case pilot, limited to original preregistration."""
import argparse,hashlib,json
from pathlib import Path
from ffbbp.common import Refusal
from ffbbp.w2w3_selected_case_pilot import conditional_probe,CASE_VALUES
R=Path(__file__).resolve().parents[1]
FROZEN_SHA='fe98a55b5e6b3603d033b03ff2fc39235ad05010c4e95b901a9567f626f782a0'

def run():
    path=R/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json'
    if hashlib.sha256(path.read_bytes()).hexdigest()!=FROZEN_SHA:raise Refusal('D24R protocol changed')
    proto=json.loads(path.read_text())
    convert=lambda x: tuple(convert(y) for y in x) if isinstance(x,list) else x
    worlds=tuple(convert(x) for x in proto['reference_worlds'][:2])
    found={c['id']:c for c in proto['cases'] if c['id'] in CASE_VALUES}
    if set(found)!=set(CASE_VALUES):raise Refusal('D24R C05/C06/C07 cases missing')
    results={key:conditional_probe(found[key],worlds) for key in sorted(found)}
    for name in ('C05_B1_scheduled_missing','C06_B1_unavailable_unscheduled','C07_B1_empty'):
        assert results[name]['physical_transition_count']==1
    # All cases have the same original source t0. Difference arises at t1.
    shared=[results[k]['conditional_world_epoch_checks'][0:2] for k in results]
    if not all(row==shared[0] for row in shared):
        raise Refusal('W2W3 original first-epoch A/B input changed')
    d5=results['C05_B1_scheduled_missing']['conditional_world_epoch_checks'][2:]
    d6=results['C06_B1_unavailable_unscheduled']['conditional_world_epoch_checks'][2:]
    d7=results['C07_B1_empty']['conditional_world_epoch_checks'][2:]
    if not all(a['source_algorithm_A']!=b['source_algorithm_A'] and b['source_algorithm_A']!=c['source_algorithm_A'] for a,b,c in zip(d5,d6,d7)):
        raise Refusal('W2W3 C05/C06/C07 status likelihood unexpectedly aliased')
    return {'schema':'FFBBP_W2W3_C05_C06_C07_FROZEN_CONDITIONAL_PILOT_V1',
            'source_protocol_sha256':FROZEN_SHA,'claim':'SOFT_ONLY',
            'decision':'ABSTAIN_FULL_JOINT_AND_OPERATIONAL',
            'selected_cases':results,'source_A_B_checks':12,
            'original_first_epoch_unchanged':True,
            'scheduled_missing_vs_unscheduled_vs_active_empty_distinct':True,
            'full_history_TV_or_real_world_mechanism_qualification':False,
            'no_general_H_G_joint_integration_claim':True}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    if a.out.exists():p.error('refuse overwrite')
    data=run();a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+'\n')
    print('W2W3 source frozen conditional comparisons',data['source_A_B_checks'],'cases',len(data['selected_cases']))
