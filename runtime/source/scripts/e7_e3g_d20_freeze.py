"""Freeze/refuse D20 complete two-survivor exact-real mathematical certificates."""
from __future__ import annotations
import argparse,json,hashlib
from pathlib import Path
from fractions import Fraction as Q
from ffbbp.common import Refusal
from ffbbp.e7_e3g_d20_initial_pair_double_survivor import certify_initial_pair_both_survive,SCHEMA
from scripts.e7_e3g_d16_freeze import load
from scripts.e7_e3g_d20_independent_fraction import compute as independent

FOLDER='evidence/e7_e3g_d20_research'
STAGES=(('D20_PAIR_G1_COARSE.json',1,None,False),
        ('D20_PAIR_G2_COARSE.json',2,None,False),
        ('D20_PAIR_G2_MOMENTS.json',2,Q(2,5),False),
        ('D20_PAIR_G1_FULL_MIX.json',1,None,True),
        ('D20_PAIR_G2_FULL_MIX.json',2,None,True),
        ('D20_PAIR_G2_FULL_MIX_MOMENTS.json',2,Q(2,5),True))

def sha(x):return hashlib.sha256(Path(x).read_bytes()).hexdigest()
def load_json(x):return json.loads(Path(x).read_text())
def save(p,z):p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(z,indent=2,sort_keys=True,allow_nan=False)+'\n')

def merge(root):
    root=Path(root);p=root/FOLDER
    docs=[load_json(p/row[0]) for row in STAGES]
    idents={(d.get('model_sha256'),d.get('profile_sha256'),d.get('observations_sha256')) for d in docs}
    if len(idents)!=1:raise Refusal('D20 source/model mismatch')
    for d,(name,grid,radius,exact) in zip(docs,STAGES):
        if (d.get('schema')!=SCHEMA or d.get('claim')!='SOFT_ONLY'
            or d.get('decision')!='ABSTAIN_OTHER_MIXED_BIRTH_HISTORIES_OPEN'
            or d.get('grid')!=grid or d.get('cell_count')!=grid**4
            or d.get('moment_radius_exact')!=(str(radius) if radius else None)
            or d.get('second_group_site_extent_exact_mixture_enclosed') is not exact
            or d.get('exact_Beta_initial_cell_mass')!='1'
            or d.get('full_two_survivor_history_certified') is not True
            or d.get('all_mixed_one_survivor_plus_newborn_histories_certified') is not False
            or d.get('full_continuous_W_quadrature_bias_or_posterior_certified') is not False
            or d.get('physical_source_or_deployment_qualified') is not False
            or d.get('mandatory_abstention') is not True
            or d.get('evaluated_first_discrete_field_group_site_extent_next_field_terms')!=grid**4*128):
                raise Refusal('D20 incomplete / altered stage or unauthorized promotion')
    lower=max(Q(d['continuous_density_lower_exact']) for d in docs)
    upper=min(Q(d['continuous_density_upper_exact']) for d in docs)
    oldfile=root/'evidence/e7_e3g_d19_research/D19_FINAL_MATHEMATICAL_CERTIFICATE.json'
    old=load_json(oldfile)
    digestlock=load_json(root/'evidence/e7_e3g_d19_research/D19_FROZEN_CONTENT_HASHES.json')
    if sha(oldfile)!=digestlock['sha256_by_name'][oldfile.name] or old.get('mandatory_abstention') is not True:
        raise Refusal('D20 predecessor certificate altered')
    ids=next(iter(idents))
    if ids!=tuple(old[k] for k in ('model_sha256','profile_sha256','observations_sha256')):
        raise Refusal('D20 historical evidence/model identity mismatch')
    f=independent(root)
    if (Q(f['two_survivors_lower_exact'])!=lower or Q(f['two_survivors_upper_exact'])!=upper):
        raise Refusal('D20 independent exact Fraction budget mismatch')
    q2=load_json(p/'D20_SOURCE_Q2.json')
    if (tuple(q2.get(k) for k in ('model_sha256','profile_sha256','observations_sha256'))!=ids
        or q2.get('first_pair_q2_states')!=1024 or q2.get('second_epoch_full_pair_paths')!=1048576
        or q2.get('mandatory_abstention') is not True
        or q2.get('not_a_continuous_integral_numerical_error_or_posterior_certificate') is not True):
        raise Refusal('D20 unmodified source q2 diagnostic invalid')
    numeric=Q.from_float(q2['source_q2_likelihood_contribution_binary64'])
    if not lower<numeric<upper:raise Refusal('D20 source q2 result outside continuous enclosure')
    witness=load_json(p/'D20_INDEPENDENT_105DIGIT_WITNESSES.json')
    if (witness.get('all_witnesses_contained') is not True or
         witness.get('not_a_full_posterior_or_quadrature_certificate') is not True or
         len(witness.get('cases',[]))!=4):
        raise Refusal('D20 independent high precision evidence absent')
    prior=Q(old['new_full_observation_evidence_lower_exact'])
    return {'schema':'FFBBP_D20_COMPLETE_DOUBLE_SURVIVOR_EXACT_REAL_EVIDENCE_FLOOR_V1',
        'claim':'SOFT_ONLY','decision':'ABSTAIN_MIXED_BIRTH_HISTORY_AND_GLOBAL_QUADRATURE_BUDGET_OPEN',
        'model_sha256':ids[0],'profile_sha256':ids[1],'observations_sha256':ids[2],
        'inherited_D19_mathematical_certificate_sha256':sha(oldfile),
        'inherited_D19_full_observation_evidence_lower_exact':str(prior),
        'D20_complete_two_initial_birth_both_survivors_lower_exact':str(lower),
        'D20_complete_two_initial_birth_both_survivors_upper_exact':str(upper),
        'new_full_observation_evidence_lower_exact':str(prior+lower),
        'new_full_observation_evidence_lower_display':float(prior+lower),
        'improvement_over_D19_exact':str((prior+lower)/prior),
        'source_q2_diagnostic_only':q2['source_q2_likelihood_contribution_binary64'],
        'all_N0_two_N1_two_survivor_histories_integrated':True,
        'D19_N0_two_N1_one_and_D20_N0_two_N1_two_disjoint':True,
        'mixed_N0_one_N1_two_or_late_replacement_history_still_open':True,
        'full_continuous_W_quadrature_bias_or_posterior_certified':False,
        'physical_source_or_deployment_qualified':False,'mandatory_abstention':True,
        'frozen_stages':[x[0] for x in STAGES]}

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--root',required=True);a.add_argument('--out',required=True)
    a.add_argument('--mode',choices=('stage','merge'),required=True)
    a.add_argument('--grid',type=int);a.add_argument('--moments',action='store_true');a.add_argument('--exact-second',action='store_true')
    z=a.parse_args();root=Path(z.root)
    if z.mode=='stage':
        if (z.grid,Q(2,5) if z.moments else None,z.exact_second) not in [(i,j,k) for _,i,j,k in STAGES]:
            raise Refusal('D20 frozen stage unsupported')
        out=certify_initial_pair_both_survive(*load(root),grid=z.grid,
                  moment_radius=Q(2,5) if z.moments else None,exact_second_mixture=z.exact_second)
    else:out=merge(root)
    save(z.out,out)
    print('PASS D20',z.mode,out.get('continuous_density_lower_display',out.get('new_full_observation_evidence_lower_display')))
