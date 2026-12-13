"""Source-independent Python Fraction combination; never imports D20 mathematics."""
from __future__ import annotations
import json,hashlib,argparse
from fractions import Fraction as Q
from pathlib import Path

def compute(root):
    root=Path(root);p=root/'evidence/e7_e3g_d20_research'
    parent=root/'evidence/e7_e3g_d19_research/D19_FINAL_MATHEMATICAL_CERTIFICATE.json'
    lock=json.loads((root/'evidence/e7_e3g_d19_research/D19_FROZEN_CONTENT_HASHES.json').read_text())
    if hashlib.sha256(parent.read_bytes()).hexdigest()!=lock['sha256_by_name'][parent.name]:
        raise ValueError('D20 predecessor mathematical certificate digest mismatch')
    old=json.loads(parent.read_text())
    if old.get('mandatory_abstention') is not True or old.get('all_two_initial_birth_two_survivor_histories_certified') is not False:
        raise ValueError('D20 predecessor claim downgrade not present')
    names=('D20_PAIR_G1_COARSE.json','D20_PAIR_G2_COARSE.json','D20_PAIR_G2_MOMENTS.json',
        'D20_PAIR_G1_FULL_MIX.json','D20_PAIR_G2_FULL_MIX.json','D20_PAIR_G2_FULL_MIX_MOMENTS.json')
    rows=[json.loads((p/n).read_text()) for n in names]
    for row in rows:
        if (row['decision']!='ABSTAIN_OTHER_MIXED_BIRTH_HISTORIES_OPEN' or row['mandatory_abstention'] is not True
            or row['full_two_survivor_history_certified'] is not True
            or row['all_mixed_one_survivor_plus_newborn_histories_certified'] is not False
            or row['full_continuous_W_quadrature_bias_or_posterior_certified'] is not False
            or row['exact_Beta_initial_cell_mass']!='1'):
            raise ValueError('D20 stage does not certify correct restricted claim')
    ident={(r['model_sha256'],r['profile_sha256'],r['observations_sha256']) for r in rows}
    if len(ident)!=1 or tuple(old[k] for k in ('model_sha256','profile_sha256','observations_sha256'))!=next(iter(ident)):
        raise ValueError('D20 source/model/observation identity mismatch')
    lower=max(Q(r['continuous_density_lower_exact']) for r in rows)
    upper=min(Q(r['continuous_density_upper_exact']) for r in rows)
    floor=Q(old['new_full_observation_evidence_lower_exact'])
    if not (0<lower<upper and floor>0):raise ValueError('D20 invalid interval intersection')
    return {'schema':'FFBBP_D20_SOURCE_FREE_FRACTION_DISJOINT_MERGE_V1',
       'independent_of_D20_proof_implementation':True,'prior_floor_exact':str(floor),
       'two_survivors_lower_exact':str(lower),'two_survivors_upper_exact':str(upper),
       'new_full_evidence_lower_exact':str(floor+lower),
       'new_full_evidence_lower_display':float(floor+lower),
       'improvement_factor_exact':str((floor+lower)/floor),
       'two_survivors_disjoint_from_D19_at_most_one_survivor':True,
       'mixed_first_one_survivor_plus_second_newborn_history_still_open':True,
       'continuous_posterior_certified':False,'mandatory_abstention':True}
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--root',required=True);a.add_argument('--out',required=True);z=a.parse_args()
    r=compute(z.root);Path(z.out).write_text(json.dumps(r,indent=2,sort_keys=True)+'\n')
    print('PASS D20 independent Fraction',r['new_full_evidence_lower_display'])
