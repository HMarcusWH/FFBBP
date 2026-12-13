"""Source-free exact-Fraction check of D24U's posterior-level q2 allowance.

No imports of FFBBP solver/integrator code. Reconstructs reported binary64
coordinates and their exact rational transport evidence intervals from immutable
D12/D24Q parent, independent C07 likelihood transport and fresh q2 report.
"""
from pathlib import Path
from hashlib import sha256
from fractions import Fraction as Q
import argparse,json
ROOT=Path(__file__).resolve().parents[1]
OLD_CANONICAL='87ecf0f6bbf412da659e4a803043eac9fbfd08c40fe28d411f2130682b36c4b7'
Q2_SHA='4448d91ac68f40fdc0dfec37aeb597190f87f3b480e14c0f519eff5738fd285d'
C07_CERT_CANONICAL='08a76e5765500da9d6fb16e4b64611fada068eb01cdbf4688f637e825ed5044f'

def normalized_sha(v):return sha256(json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def independently_verify(old,new,q2,record):
    if normalized_sha(old)!=OLD_CANONICAL:raise ValueError('inherited D24Q authority altered')
    if new['schema']!='FFBBP_D24U_C07_EXACT_REAL_MARK_TO_EMPTY_LIKELIHOOD_TRANSPORT_V1' or new['primary_case_id']!='C07_B1_empty':raise ValueError('altered scenario changed')
    if normalized_sha(new)!=C07_CERT_CANONICAL or new['new_TV_vs_q2_error_certified'] is not False or new['new_source_finite_q2_binary64_allowance_derived'] is not False:
        raise ValueError('transported source certificate changed or promoted')
    if new['D24Q_tv_not_transferred'] is not True or record['D24Q_original_TV_bound_not_transferred'] is not True:
        raise ValueError('unqualified claim promotion')
    if record['new_case_direct_source_operation_roundoff_budget_derived'] is not False or record['real_world_detection_or_actor_id'] is not False:
        raise ValueError('unqualified numeric/operational claim')
    if q2['diagnostic_case_id']!='C07_B1_empty' or q2['q']!=2 or q2['full_transition_arcs']!=1153156 or q2['no_path_pruning_or_partial_result'] is not True:
        raise ValueError('source q2 incomplete or changed')
    if any(q2.get(k)!=new.get(v) for k,v in (('model_sha256','source_model_sha256'),('profile_sha256','source_profile_sha256'),('observations_sha256','new_observation_sha256'))):
        raise ValueError('source q2 model/observation mismatch')
    alive=Q.from_float(q2['posterior_live_binary64']);two=Q.from_float(q2['posterior_two_binary64'])
    emitted={'0':1-alive,'1':alive-two,'2':two}
    if sum(emitted.values(),Q())!=1 or not all(0<=v<=1 for v in emitted.values()):raise ValueError('invalid source q2 three-category convention')
    if record['reported_binary64_categorical_rationals']!={k:str(v) for k,v in emitted.items()}:
        raise ValueError('source q2 report altered')
    imass={}
    for k in ('0','1','2'):
        p=old['terminal_probabilities'][k];a=Q(p['q2_exact'])-Q(p['D12_allowance_exact']);b=Q(p['q2_exact'])+Q(p['D12_allowance_exact'])
        a=max(Q(0),a);b=min(Q(1),b)
        ratio=new['history_count_to_ratio_intervals'][k]
        imass[k]=(a*Q(ratio['lower_exact']),b*Q(ratio['upper_exact']))
        if not 0<imass[k][0]<=imass[k][1]:raise ValueError('no positive ideal finite q2 mass')
    err_q2={};err_true={};err_bias={}
    for k in ('0','1','2'):
        others=[j for j in ('0','1','2') if j!=k]
        l=imass[k][0]/(imass[k][0]+sum((imass[j][1] for j in others),Q()))
        u=imass[k][1]/(imass[k][1]+sum((imass[j][0] for j in others),Q()))
        v=record['new_ideal_q2_count_bounds'][k]
        if (l,u)!=(Q(v['lower_exact']),Q(v['upper_exact'])):raise ValueError('ideal C07 q2 interval not reproducible')
        tr=new['terminal_posterior_count_enclosures'][k]
        tl,tu=Q(tr['lower_exact']),Q(tr['upper_exact'])
        err_q2[k]=max(abs(emitted[k]-l),abs(emitted[k]-u))
        err_true[k]=max(abs(emitted[k]-tl),abs(emitted[k]-tu))
        err_bias[k]=max(abs(tl-u),abs(tu-l))
    for key,kmap in (('new_case_source_binary64_to_ideal_q2_a_posteriori_TV_upper_exact',err_q2),
                     ('new_case_continuous_vs_reported_source_q2_TV_upper_exact',err_true),
                     ('new_case_continuous_vs_ideal_q2_TV_upper_exact',err_bias)):
        if Q(record[key])!=max(kmap.values()):raise ValueError('certified upper not reproduced '+key)
    return {'schema':'FFBBP_D24U_INDEPENDENT_SOURCE_FREE_Q2_A_POSTERIORI_AUDIT_V1',
            'claim':'SOFT_ONLY','decision':'ABSTAIN_FULL_JOINT_AND_GENERALIZATION','mandatory_abstention':True,
            'fresh_q2_reported_coordinates_checked':3,'complete_source_q2_arcs':1153156,
            'new_ideal_q2_posterior_coordinates_checked':3,
            'source_to_ideal_a_posteriori_finite_q2_error_upper_exact':record['new_case_source_binary64_to_ideal_q2_a_posteriori_TV_upper_exact'],
            'continuous_vs_reported_source_q2_tv_upper_exact':record['new_case_continuous_vs_reported_source_q2_TV_upper_exact'],
            'certification_inherits_D12_and_D24Q_global_enclosure_assumptions':True,
            'not_direct_operation_roundoff_proof':True,'no_operational_or_full_joint_use':True}

if __name__=='__main__':
    arg=argparse.ArgumentParser();arg.add_argument('--out',type=Path,default=ROOT/'evidence/e7_e3g_d24u_research/D24U_INDEPENDENT_Q2_AUDIT.json');a=arg.parse_args()
    if a.out.exists():raise ValueError('D24U independent q2 audit refuses overwrite')
    ev=ROOT/'evidence';paths=[ev/'e7_e3g_d24q_research/D24Q_TERMINAL_CERTIFICATE.json',ev/'e7_e3g_d24u_research/D24U_C07_HISTORY_AND_POSTERIOR_CERTIFICATE.json',ev/'e7_e3g_d24u_research/D24U_C07_Q2_NUMERIC_DIAGNOSTIC.json',ev/'e7_e3g_d24u_research/D24U_C07_Q2_A_POSTERIORI_ERROR_CERTIFICATE.json']
    if sha256(paths[2].read_bytes()).hexdigest()!=Q2_SHA:raise ValueError('new source q2 diagnostic SHA mismatch')
    values=[json.loads(p.read_text()) for p in paths]
    out=independently_verify(*values)
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(out,sort_keys=True,indent=2)+'\n')
    print('D24U independent q2 a posteriori audit PASS',out['complete_source_q2_arcs'],sha256(a.out.read_bytes()).hexdigest())
