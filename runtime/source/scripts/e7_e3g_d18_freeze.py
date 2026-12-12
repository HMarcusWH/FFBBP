"""D18 sealed rational stages and strict additive first-pair-extinction ledger."""
from __future__ import annotations
import argparse,json,hashlib
from pathlib import Path
from fractions import Fraction as Q
from ffbbp.common import Refusal
from ffbbp.e7_e3g_d18_initial_pair_extinct import certify_initial_pair_extinct,SCHEMA
from scripts.e7_e3g_d16_freeze import load

FOLDER='evidence/e7_e3g_d18_research'
STAGES=(('D18_INITIAL_PAIR_EXTINCT_GRID_1.json',1,True),
        ('D18_INITIAL_PAIR_EXTINCT_GRID_2.json',2,False),
        ('D18_INITIAL_PAIR_EXTINCT_GRID_3.json',3,False))

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text())
def save(path,data):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+'\n')

def merge(root):
    root=Path(root);folder=root/FOLDER
    stages=[read(folder/name) for name,_,_ in STAGES]
    ident={(r.get('model_sha256'),r.get('profile_sha256'),r.get('observations_sha256')) for r in stages}
    if len(ident)!=1:raise Refusal('D18 source identity mismatch among integral certificates')
    for row,(name,grid,q2) in zip(stages,STAGES):
        if (row.get('schema')!=SCHEMA or row.get('claim')!='SOFT_ONLY'
          or row.get('decision')!='ABSTAIN_INCOMPLETE_HISTORY_BUDGET'
          or row.get('mandatory_abstention') is not True
          or row.get('all_two_first_birth_field_group_site_extent_configs_certified_for_extinction') is not True
          or row.get('second_epoch_survivors_present') is not False
          or row.get('two_survivors_or_mixed_survivor_newborn_histories_certified') is not False
          or row.get('complete_continuous_W_q2_bias_or_posterior_certified') is not False
          or row.get('physical_sensors_or_production_qualification_allowed') is not False
          or row.get('grid')!=grid or row.get('beta_cell_count')!=grid**4
          or row.get('exact_initial_Beta_mass_total')!='1'
          or ('ideal_q2_lower_exact' in row)!=q2):
            raise Refusal('D18 missing/altered grid stage or forged scientific claim')
    lo=max(Q(r['continuous_density_lower_exact']) for r in stages)
    hi=min(Q(r['continuous_density_upper_exact']) for r in stages)
    if not Q(0)<lo<hi:raise Refusal('D18 intersected interval contradictory')
    q2=(Q(stages[0]['ideal_q2_lower_exact']),Q(stages[0]['ideal_q2_upper_exact']))
    if not Q(0)<q2[0]<q2[1]:raise Refusal('D18 invalid ideal q2 reference')
    # Separate exact-rational mathematical ancestry; no duplicate history:
    # D17 classes all have N(t0) = 0 or 1, D18 history has N(t0) = 2.
    prevroot=root/'evidence/e7_e3g_d17_research';parent=prevroot/'D17_FINAL_MATHEMATICAL_CERTIFICATE.json'
    hashes=read(prevroot/'D17_FROZEN_CONTENT_HASHES.json')
    if sha(parent)!=hashes['sha256_by_name'][parent.name]:raise Refusal('D18 D17 ancestor proof hash mismatch')
    ancestor=read(parent);ids=next(iter(ident))
    if ((ancestor.get('model_sha256'),ancestor.get('profile_sha256'),ancestor.get('observations_sha256'))!=ids
      or ancestor.get('mandatory_abstention') is not True
      or ancestor.get('complete_continuous_W_model_posterior_or_q2_bias_certified') is not False
      or ancestor.get('all_two_survivor_or_mixed_birth_and_survival_histories_certified') is not False):
        raise Refusal('D18 inherited D17 claims incompatible')
    old=Q(ancestor['new_full_observation_evidence_lower_exact'])
    # Source/independent computations are required as NON-PROOF numerical checks.
    source=read(folder/'D18_SOURCE_Q2_DIAGNOSTIC.json')
    numeric=read(folder/'D18_INDEPENDENT_GAUSS_JACOBI.json')
    witnesses=read(folder/'D18_INDEPENDENT_105DIGIT_WITNESSES.json')
    if ((source.get('model_sha256'),source.get('profile_sha256'),source.get('observations_sha256'))!=ids
       or source.get('unchanged_source_used') is not True
       or source.get('no_source_program_or_quadrature_error_certification') is not True
       or source.get('first_pair_grid_worlds')!=1024
       or source.get('implied_first_pair_second_empty_arcs')!=2048
       or len(source.get('t1_full_row_witnesses',[]))!=8):
        raise Refusal('D18 unmodified-source diagnostic missing/forged')
    sq2=Q.from_float(source['two_epoch_initial_two_both_extinct_source_q2_numeric'])
    if not q2[0]-Q(1,10**14)<=sq2<=q2[1]+Q(1,10**14):
        raise Refusal('D18 source q2 far from rational bracket')
    if (numeric.get('independent_of_D18_integral_module') is not True
       or numeric.get('not_a_continuous_W_error_certificate') is not True
       or set(numeric.get('quadrature_order_results',{}))!={'2','3','4'}):
        raise Refusal('D18 independent Gauss-Jacobi evidence missing')
    if any(not lo<Q.from_float(q)<hi for q in numeric['quadrature_order_results'].values()):
        raise Refusal('D18 independent Gauss-Jacobi outside rational interval')
    if (witnesses.get('all_witnesses_contained') is not True
        or witnesses.get('not_an_end_to_end_posterior_or_quadrature_certificate') is not True
        or len(witnesses.get('cases',[]))!=4
        or any(not (c.get('spatial_contained') and c.get('extinction_probability_contained') and c.get('t0_selected_likelihood_contained')) for c in witnesses['cases'])):
        raise Refusal('D18 105-digit independent witnesses incomplete')
    new=old+lo
    return {'schema':'FFBBP_D18_COMPLETE_INITIAL_PAIR_EXTINCT_DISJOINT_EVIDENCE_FLOOR_V1',
      'claim':'SOFT_ONLY','decision':'ABSTAIN_INCOMPLETE_HISTORY_BUDGET',
      'model_sha256':ids[0],'profile_sha256':ids[1],'observations_sha256':ids[2],
      'inherited_D17_certificate_sha256':sha(parent),
      'inherited_D17_full_evidence_floor_exact':str(old),
      'complete_initial_pair_then_extinct_density_lower_exact':str(lo),
      'complete_initial_pair_then_extinct_density_upper_exact':str(hi),
      'ideal_q2_initial_pair_then_extinct_density_lower_exact':str(q2[0]),
      'ideal_q2_initial_pair_then_extinct_density_upper_exact':str(q2[1]),
      'initial_pair_extinct_continuous_vs_ideal_q2_error_upper_exact':str(max(q2[1]-lo,hi-q2[0])),
      'new_full_observation_evidence_lower_exact':str(new),
      'new_full_observation_evidence_lower_display':float(new),
      'improvement_over_D17_exact':str(new/old),
      'source_q2_diagnostic_only':source['two_epoch_initial_two_both_extinct_source_q2_numeric'],
      'independent_Gauss_Jacobi_diagnostic_only':numeric['quadrature_order_results'],
      'independent_105digit_witness_count':4,
      'strict_N_first_epoch_disjointness_no_double_counting':True,
      'full_two_initial_birth_then_both_extinct_group_field_site_extent_support':True,
      'two_initial_birth_survivor_histories_certified':False,
      'all_model_histories_certified':False,
      'full_continuous_W_posterior_or_global_q2_bias_certified':False,
      'source_qualified_for_real_world_or_production':False,
      'mandatory_abstention':True,
      'frozen_stage_files':[name for name,_,_ in STAGES]}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',required=True);p.add_argument('--out',required=True)
    p.add_argument('--mode',required=True,choices=('stage','merge'));p.add_argument('--grid',type=int)
    a=p.parse_args();root=Path(a.root)
    if a.mode=='stage':
        if a.grid not in (1,2,3):raise Refusal('D18 frozen stage grid must be 1,2,3')
        row=certify_initial_pair_extinct(*load(root),grid=a.grid,include_ideal_q2=(a.grid==1))
    else:row=merge(root)
    save(a.out,row)
    print('PASS D18',a.mode,a.grid,row.get('continuous_density_lower_display',row.get('new_full_observation_evidence_lower_display')))
