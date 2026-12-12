"""D24J independent-history posterior interval recomposition (exact Fraction).

Parent is certified frozen D24I terminal count, not source-neutral D24E/F/G.
Only two new source histories (plus replacement) may enter and are intersected
with D24I. The inherited D12 q2 source-arithmetic allowance is unchanged.
"""
from __future__ import annotations
from fractions import Fraction as F
from pathlib import Path
import json, argparse, hashlib

H={'0_births_0_late':0,'0_births_1_late':1,'0_births_2_late':2,
'1_births_extinct_1_late':1,'1_births_extinct_no_late':0,
'1_births_survive_1_late':2,'1_births_survive_no_late':1,
'2_births_extinct_no_late':0,'2_births_one_survive_no_late':1,
'2_births_two_survive_no_late':2}
IDs=('cdc86bdf9b1bf449050088790c6f054f8a7be5d5113a3a8049f6eaf3952bddb6',
'4058cc1eff6195b4766744fb9af5c590b21250f9a18cedfecee9d798dafeba32',
'23fdc4240640fc8d626ee1533a9d7e0bf42d5c809f5993f80586e00ed66365e6')

def load(path):return json.loads(Path(path).read_text())
def interval(row,a,b):
    z=F(row[a]),F(row[b])
    if not 0<z[0]<=z[1]:raise ValueError('invalid positive D24J history enclosure')
    return z

def compose(parent,pair,mixed):
    if parent.get('schema')!='FFBBP_D24I_SOURCE_BOUND_CONTINUOUS_BETA_TERMINAL_CARDINALITY_V1':raise ValueError('D24I parent schema invalid')
    if any((x.get('model_sha256'),x.get('profile_sha256'),x.get('observations_sha256'))!=IDs for x in (parent,pair,mixed)):
        raise ValueError('D24J frozen-source digest mismatch')
    if (pair.get('schema')!='FFBBP_D24J_DEPENDENCY_AWARE_TWO_SURVIVOR_BETA_ENCLOSURE_V1'
        or pair.get('grid')!=4 or pair.get('cell_count')!=256 or pair.get('moment_radius_exact')!='2/5'
        or pair.get('second_group_site_extent_exact_mixture_enclosed') is not True
        or pair.get('exact_Beta_initial_cell_mass')!='1'
        or pair.get('full_two_survivor_history_certified') is not True):
        raise ValueError('D24J pair support/coverage refused')
    if (mixed.get('schema')!='FFBBP_D24J_DEPENDENCY_AWARE_MIXED_BIRTH_CLASSES_V1'
        or mixed.get('initial_parent_Beta_cells')!=25 or mixed.get('initial_newborn_Beta_cells')!=25
        or mixed.get('conditional_moment_radius_exact')!='2/5'
        or mixed.get('correct_gibbs_normalized_joint_population') is not True
        or mixed.get('source_group_motion_birth_extent_and_shared_nuisance_preserved') is not True
        or mixed.get('replacement_complete') is not True or mixed.get('survive_plus_newborn_complete') is not True
        or mixed.get('exact_Beta_parent_mass')!='1' or mixed.get('exact_Beta_newborn_mass')!='1'):
        raise ValueError('D24J mixed support/coverage refused')
    if any(x.get('mandatory_abstention') is not True for x in (parent,pair,mixed)) or parent.get('claim')!='SOFT_ONLY':
        raise ValueError('D24J mandatory abstention missing')
    prev=parent['all_histories']
    if set(prev)!=set(H):raise ValueError('D24J history partition invalid')
    historical={k:interval(row,'lower_exact','upper_exact') for k,row in prev.items()}
    if any(prev[k]['count']!=H[k] for k in H):raise ValueError('D24J mislabeled history')
    proposals={
      '2_births_two_survive_no_late':interval(pair,'continuous_density_lower_exact','continuous_density_upper_exact'),
      '1_births_survive_1_late':interval(mixed,'survive_plus_newborn_density_lower_exact','survive_plus_newborn_density_upper_exact'),
      '1_births_extinct_1_late':interval(mixed,'replacement_density_lower_exact','replacement_density_upper_exact')}
    new=dict(historical)
    for key,(lo,hi) in proposals.items():
        pa,pb=historical[key]
        lo=max(lo,pa);hi=min(hi,pb)
        if lo>hi:raise ValueError('D24J incompatible likelihood intervals')
        new[key]=(lo,hi)
    by={k:(sum((a for n,(a,b) in new.items() if H[n]==k),F()),
           sum((b for n,(a,b) in new.items() if H[n]==k),F())) for k in (0,1,2)}
    if any(a<=0 or b<a for a,b in by.values()):raise ValueError('D24J posterior denominator not positive')
    result={};errs=[]
    for k in (0,1,2):
        a,b=by[k]
        oth_lo=sum((by[j][0] for j in (0,1,2) if j!=k),F())
        oth_hi=sum((by[j][1] for j in (0,1,2) if j!=k),F())
        low=a/(a+oth_hi);up=b/(b+oth_lo)
        p=parent['terminal_probabilities'][str(k)]
        q=F(p['q2_exact']);budget=F(p['D12_allowance_exact'])
        err=max(abs(low-q-budget),abs(up-q+budget))
        if not (F(p['posterior_lower_exact'])<=low<=up<=F(p['posterior_upper_exact'])):
            raise ValueError('D24J posterior nonnesting')
        if err>F(p['absolute_error_upper_exact']):raise ValueError('D24J q2 bound nonnesting')
        result[str(k)]={'evidence_lower_exact':str(a),'evidence_upper_exact':str(b),
          'posterior_lower_exact':str(low),'posterior_upper_exact':str(up),
          'posterior_display':[float(low),float(up)],'q2_exact':str(q),
          'D12_allowance_exact':str(budget),'absolute_error_upper_exact':str(err),
          'error_display':float(err)}
        errs.append(err)
    tv=max(errs);oldtv=F(parent['D24I_tv_upper_exact'])
    if tv>oldtv:raise ValueError('D24J TV widened')
    return {'schema':'FFBBP_D24J_SOURCE_BOUND_DEPENDENCY_AWARE_TERMINAL_CARDINALITY_V1',
      'claim':'SOFT_ONLY','mandatory_abstention':True,
      'decision':'ABSTAIN_OUTSIDE_FROZEN_SYNTHETIC_TERMINAL_CARDINALITY',
      'model_sha256':IDs[0],'profile_sha256':IDs[1],'observations_sha256':IDs[2],
      'source_term_factors_unchanged':True,'source_neutral_D24E_F_G_not_promoted':True,
      'retains_parent_survivor_Beta_shared_nuisance_and_group_site_extent':True,
      'parent_D24I_tv_upper_exact':str(oldtv), 'D24J_tv_upper_exact':str(tv),
      'D24J_tv_upper_display':float(tv),'strict_improvement':tv<oldtv,
      'improvement_exact':str(oldtv-tv),'ten_histories':{
        k:{'count':H[k],'lower_exact':str(new[k][0]),'upper_exact':str(new[k][1]),
          'D24I_lower_exact':str(historical[k][0]),'D24I_upper_exact':str(historical[k][1]),
          'improved':new[k]!=historical[k]} for k in sorted(H)},
      'terminal_probabilities':result,
      'evidence_lower_exact':str(sum((x[0] for x in by.values()),F())),
      'evidence_upper_exact':str(sum((x[1] for x in by.values()),F())),
      'positive_evidence_denominator':True,
      'full_field_group_site_extent_trajectory_posterior_certified':False,
      'strong_coupling_identifiability_certified':False,
      'real_world_detection_or_operational_authority':False,
      'historical_d9_archive_recovered':False,'dev39_unchanged':True}

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--parent',required=True)
    p.add_argument('--pair',required=True)
    p.add_argument('--mixed',required=True)
    p.add_argument('--out',required=True)
    a=p.parse_args()
    o=Path(a.out)
    if o.exists():raise ValueError('D24J overwrite refused')
    r=compose(load(a.parent),load(a.pair),load(a.mixed))
    o.write_text(json.dumps(r,sort_keys=True,indent=2,allow_nan=False)+'\n')
    print('D24J TV upper',r['D24J_tv_upper_display'],'improved',r['strict_improvement'])
