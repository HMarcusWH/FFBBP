"""Source-independent stdlib Fraction recomposition; no D18 solver imported."""
import argparse,json,hashlib
from fractions import Fraction as F
from pathlib import Path

def check(root):
    folder=Path(root)/'evidence/e7_e3g_d18_research'
    rows=[json.loads((folder/f'D18_INITIAL_PAIR_EXTINCT_GRID_{i}.json').read_text()) for i in (1,2,3)]
    lo=max(F(z['continuous_density_lower_exact']) for z in rows)
    hi=min(F(z['continuous_density_upper_exact']) for z in rows)
    if not 0<lo<hi or any(F(z['exact_initial_Beta_mass_total'])!=1 for z in rows):raise ValueError('D18 Beta cell mass or intersected bounds invalid')
    parent=Path(root)/'evidence/e7_e3g_d17_research/D17_FINAL_MATHEMATICAL_CERTIFICATE.json'
    ancestor=json.loads(parent.read_text());old=F(ancestor['new_full_observation_evidence_lower_exact'])
    q2lo=F(rows[0]['ideal_q2_lower_exact']);q2hi=F(rows[0]['ideal_q2_upper_exact'])
    if not 0<q2lo<q2hi or not old>0:raise ValueError('D18 prior proof invalid')
    return {'schema':'FFBBP_D18_INDEPENDENT_FRACTION_RECOMPOSITION_V1',
       'claim':'SOFT_ONLY','decision':'ABSTAIN',
       'old_floor_exact':str(old),'initial_pair_extinct_lower_exact':str(lo),
       'initial_pair_extinct_upper_exact':str(hi),
       'new_floor_exact':str(old+lo),'new_floor_display':float(old+lo),
       'one_history_only_q2_bias_upper_exact':str(max(q2hi-lo,hi-q2lo)),
       'disjoint_initial_cardinality_history':True,
       'full_posterior_or_global_quadrature_bias_certified':False}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',required=True);p.add_argument('--out',required=True)
    a=p.parse_args();r=check(Path(a.root))
    Path(a.out).write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
    print('PASS D18 independent exact Fraction',r['new_floor_display'])
