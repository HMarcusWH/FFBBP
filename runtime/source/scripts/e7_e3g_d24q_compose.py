"""D24Q independently composable source-bound terminal-count certificate.

Inputs: immutable D24P ten-history evidence intervals + true source-derived
D24Q initial-two-birth/one-survivor interval. All arithmetic is Fraction.
A strict decrease in TV is a numerical result, not a causal detector claim.
"""
from fractions import Fraction as Q
from pathlib import Path
import json, argparse

SCHEMA='FFBBP_D24Q_SINGLE_SURVIVOR_TERMINAL_CARDINALITY_V1'
KEY='2_births_one_survive_no_late'
COUNT={'0_births_0_late':0,'0_births_1_late':1,'0_births_2_late':2,
       '1_births_extinct_1_late':1,'1_births_extinct_no_late':0,
       '1_births_survive_1_late':2,'1_births_survive_no_late':1,
       '2_births_extinct_no_late':0,'2_births_one_survive_no_late':1,
       '2_births_two_survive_no_late':2}

def compose(parent,stage):
    if parent.get('schema')!='FFBBP_D24P_FROZEN_MIXED_BETA_ADAPTIVE_TERMINAL_CERTIFICATE_V1':raise ValueError('D24Q predecessor not D24P')
    if stage.get('schema')!='FFBBP_D24Q_TWO_INITIAL_BIRTH_ONE_SURVIVOR_EXACT_BETA_TAYLOR_V1':raise ValueError('D24Q stage schema invalid')
    if parent.get('claim')!='SOFT_ONLY' or parent.get('mandatory_abstention') is not True or stage.get('mandatory_abstention') is not True or stage.get('claim')!='SOFT_ONLY':raise ValueError('D24Q claim escalation forbidden')
    for k in ('model_sha256','profile_sha256','observations_sha256'):
        if parent.get(k)!=stage.get(k) or len(str(parent.get(k,'')))!=64:raise ValueError('D24Q source digest mismatch')
    if stage.get('history_key')!=KEY or (stage.get('grid'),stage.get('curvature_slices'))!=(4,4):raise ValueError('D24Q history/parameter mismatch')
    if stage.get('parent_cell_count')!=256 or stage.get('first_epoch_terms')!=256*256 or stage.get('parent_beta_probability_mass_exact')!='1':raise ValueError('D24Q missing source quadrature cells')
    required=('conditional_beta_moments_and_variance','source_C2_Taylor_Hessian',
        'normalized_pair_Gibbs_survival_selection','original_first_group_site_extent_and_two_survivor_id_paths',
        'original_second_field_site_extent_shared_nuisance_Janossy',
        'sensor_A_t0_scheduled_missing_t1_empty_B_t0_empty_t1_mark025','source_integrand_not_replaced')
    if any(stage.get(k) is not True for k in required) or stage.get('full_joint_posterior_certified') is not False or stage.get('real_world_detection_qualified') is not False:raise ValueError('D24Q source or claim gate failure')
    if parent.get('full_joint_posterior_or_real_world_detection_qualified') is not False or parent.get('historical_original_D9_archive_recovered') is not False:raise ValueError('D24Q parent scope rejected')
    if set(parent.get('all_histories',{}))!=set(COUNT):raise ValueError('D24Q missing or extra history')
    old={k:(Q(v['lower_exact']),Q(v['upper_exact'])) for k,v in parent['all_histories'].items()}
    for key,iv in old.items():
        if not 0<iv[0]<=iv[1] or parent['all_histories'][key]['count']!=COUNT[key]:raise ValueError('D24Q invalid source history')
    candidate=Q(stage['continuous_density_lower_exact']),Q(stage['continuous_density_upper_exact'])
    if not 0<candidate[0]<=candidate[1]:raise ValueError('D24Q invalid source interval')
    new=max(old[KEY][0],candidate[0]),min(old[KEY][1],candidate[1])
    if not 0<new[0]<=new[1] or new==old[KEY]:raise ValueError('D24Q no tightening or contradictory evidence')
    iv=dict(old);iv[KEY]=new
    masses={k:(sum((a for h,(a,b) in iv.items() if COUNT[h]==k),Q()),
               sum((b for h,(a,b) in iv.items() if COUNT[h]==k),Q())) for k in range(3)}
    posterior={};err=Q()
    for k in range(3):
        a,b=masses[k];o=[j for j in range(3) if j!=k]
        if not a>0:raise ValueError('D24Q zero evidence denominator')
        l=a/(a+sum((masses[j][1] for j in o),Q()))
        u=b/(b+sum((masses[j][0] for j in o),Q()))
        prev=parent['terminal_probabilities'][str(k)]
        if not Q(prev['posterior_lower_exact'])<=l<=u<=Q(prev['posterior_upper_exact']):raise ValueError('D24Q posterior inclusion failed')
        q=Q(prev['q2_exact']);d=Q(prev['D12_allowance_exact'])
        ee=max(abs(l-q-d),abs(l-q+d),abs(u-q-d),abs(u-q+d))
        if ee>Q(prev['absolute_error_upper_exact']):raise ValueError('D24Q error exceeds parent')
        err=max(err,ee)
        posterior[str(k)]={'posterior_lower_exact':str(l),'posterior_upper_exact':str(u),
            'posterior_display':[float(l),float(u)],'evidence_lower_exact':str(a),
            'evidence_upper_exact':str(b),'q2_exact':str(q),'D12_allowance_exact':str(d),
            'absolute_error_upper_exact':str(ee)}
    oldtv=Q(parent['D24P_tv_upper_exact'])
    if err>=oldtv:raise ValueError('D24Q TV not strictly improved')
    return {'schema':SCHEMA,'claim':'SOFT_ONLY','mandatory_abstention':True,
        'decision':'ABSTAIN_FULL_JOINT_AND_OPERATIONAL','historical_original_D9_archive_recovered':False,
        'full_joint_posterior_or_real_world_detection_qualified':False,
        **{k:parent[k] for k in ('model_sha256','profile_sha256','observations_sha256')},
        'D24P_parent_tv_upper_exact':str(oldtv),'D24Q_tv_upper_exact':str(err),
        'D24Q_tv_upper_display':float(err),'TV_le_0_10':err<=Q(1,10),
        'strict_TV_improvement':True,'source_history_key':KEY,
        'source_history_lower_exact':str(new[0]),'source_history_upper_exact':str(new[1]),
        'stage_grid':stage['grid'],'stage_curvature_slices':stage['curvature_slices'],
        'history_intersection_only':True,'other_nine_histories_unchanged':True,
        'positive_evidence_denominator':True,'all_histories':{k:{'count':COUNT[k],
           'lower_exact':str(x[0]),'upper_exact':str(x[1]),'improved':k==KEY} for k,x in sorted(iv.items())},
        'terminal_probabilities':posterior,
        'full_evidence_lower_exact':str(sum((m[0] for m in masses.values()),Q())),
        'full_evidence_upper_exact':str(sum((m[1] for m in masses.values()),Q()))}

def main():
    p=argparse.ArgumentParser()
    for x in ('parent','stage','out'):p.add_argument('--'+x,required=True)
    a=p.parse_args();dest=Path(a.out)
    if dest.exists():raise ValueError('D24Q refuses to overwrite any output')
    value=compose(json.loads(Path(a.parent).read_text()),json.loads(Path(a.stage).read_text()))
    dest.write_text(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n')
    print('D24Q improved bound',value['D24Q_tv_upper_display'])
if __name__=='__main__':main()
