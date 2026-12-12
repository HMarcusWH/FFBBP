"""Source-A/B conditional Janossy parity and transported-ratio spot checks.
Diagnostic only; pointwise checks do not establish global supremum or TV.
"""
from pathlib import Path
import json,argparse,hashlib,sys
from fractions import Fraction as F
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ffbbp.gaussian_group_bridge import GaussianGroupBridgeModel
from ffbbp.e7_e3g_selected_gaussian import SelectedGaussianProfile,SelectedGaussianEpoch,selected_epoch_likelihood
from ffbbp.e7_e3g_population_quadrature import transition_row
ROOT=Path(__file__).resolve().parents[1]

def run(out):
    if out.exists():raise ValueError('D24U refuses to overwrite point diagnostic')
    p=json.loads((ROOT/'evidence/e7_e3g_d24r_research/D24R_PREREGISTERED_PROTOCOL.json').read_text())
    cert=json.loads((ROOT/'evidence/e7_e3g_d24u_research/D24U_C07_HISTORY_AND_POSTERIOR_CERTIFICATE.json').read_text())
    cc={c['id']:c for c in p['cases']}
    m=GaussianGroupBridgeModel.from_dict(cc['C00_frozen_control']['model']);pr=SelectedGaussianProfile.from_dict(cc['C00_frozen_control']['profile'])
    eps={name:SelectedGaussianEpoch.from_dict(cc[name]['epochs'][1]) for name in ('C00_frozen_control','C07_B1_empty','C05_B1_scheduled_missing')}
    first=transition_row(m,None,1)
    groups={i:[w for w,q in first if len(w[0][2])==i] for i in (0,1,2)}
    counts={};rows=[]
    for n,worlds in groups.items():
        if not worlds:raise ValueError('missing cardinality in source q1 reference')
        chosen=[worlds[(len(worlds)-1)*i//min(15,len(worlds)-1) if len(worlds)>1 else 0] for i in range(min(15,len(worlds)))]
        for w in chosen:
            oldA=selected_epoch_likelihood(m,w,eps['C00_frozen_control'],pr,'A')
            emptyA=selected_epoch_likelihood(m,w,eps['C07_B1_empty'],pr,'A')
            missingA=selected_epoch_likelihood(m,w,eps['C05_B1_scheduled_missing'],pr,'A')
            oldB=selected_epoch_likelihood(m,w,eps['C00_frozen_control'],pr,'B')
            emptyB=selected_epoch_likelihood(m,w,eps['C07_B1_empty'],pr,'B')
            missingB=selected_epoch_likelihood(m,w,eps['C05_B1_scheduled_missing'],pr,'B')
            assert all(z>0 for z in (oldA,emptyA,missingA,oldB,emptyB,missingB))
            for x,y in ((oldA,oldB),(emptyA,emptyB),(missingA,missingB)):
                assert abs(x-y)<=max(1e-13*max(x,y),1e-18)
            ratio=emptyA/oldA
            lo=F(cert['history_count_to_ratio_intervals'][str(n)]['lower_exact']);hi=F(cert['history_count_to_ratio_intervals'][str(n)]['upper_exact'])
            assert float(lo)*(1-1e-12)<=ratio<=float(hi)*(1+1e-12)
            rows.append({'count':n,'ratio_empty_over_mark':ratio,'ratio_missing_over_mark':missingA/oldA,
                         'A_B_rel_error_max':max(abs(oldA-oldB)/max(oldA,oldB),abs(emptyA-emptyB)/max(emptyA,emptyB),abs(missingA-missingB)/max(missingA,missingB))})
        counts[str(n)]=len(chosen)
    assert sum(counts.values())>=24
    data={'schema':'FFBBP_D24U_C07_SOURCE_POINT_ORACLE_DIAGNOSTIC_V1',
        'claim':'SOFT_ONLY','mandatory_abstention':True,'source_conditional_worlds_checked':sum(counts.values()),
        'per_cardinality_world_samples':counts,
        'three_source_status_likelihood_A_B_reference_parity':True,
        'C05_scheduled_missing_not_confused_with_C07_observed_empty':all(abs(v['ratio_empty_over_mark']-v['ratio_missing_over_mark'])>1e-7 for v in rows),
        'all_C07_mark_to_empty_ratios_inside_certified_global_envelopes':True,
        'max_A_B_relative_difference':max(x['A_B_rel_error_max'] for x in rows),
        'global_proof_from_point_checks':False,'source_q2_numeric_error_certified':False,
        'new_TV_error_certified':False,'decision':'ABSTAIN_OPERATIONAL_AND_JOINT'}
    assert data['C05_scheduled_missing_not_confused_with_C07_observed_empty']
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(data,indent=2,sort_keys=True)+'\n')
    print('D24U conditional parity',data['source_conditional_worlds_checked'],'worlds',data['max_A_B_relative_difference'])
    print('sha',hashlib.sha256(out.read_bytes()).hexdigest())
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--out',type=Path,default=ROOT/'evidence/e7_e3g_d24u_research/D24U_SOURCE_POINT_PARITY.json');run(a.parse_args().out)
