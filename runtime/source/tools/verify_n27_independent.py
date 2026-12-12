"""Standalone, separately structured N27 science/math reviewer.

No import of ffbbp.n27_mechanism_bank, no import of the physical generator;
reconstruct HMM likelihoods via complete 2^6 hidden-history enumeration.
Verifies source split/evidence/case locks and evaluates the precise no-go pair.
"""
from __future__ import annotations
import argparse,hashlib,itertools,json,math
from collections import defaultdict
from fractions import Fraction as F
from pathlib import Path

KINDS=('FIELD_PHYSICAL','SENSOR_COMMON_EQUIV','GROUP_INTERACTION','MISSINGNESS_ONLY','INDEPENDENT_NULL')

def compact(o):return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)
def digest(o):return hashlib.sha256(compact(o).encode()).hexdigest()

def exact_pair_proof():
    # Structural FIELD: real physical response has P(R=z)=9/10, then a
    # physical sensor reads that R correctly with probability 17/20.
    # Structural SENSOR: actual physical R is independent uniform; both
    # observed H readings instead couple to shared sensor-side z with 39/50.
    p=F(9,10)*F(17,20)+F(1,10)*F(3,20)
    physical_field_match=F(9,10)**2+F(1,10)**2
    physical_sensor_match=F(1,2)
    probe_field_matches_H=F(9,10)*F(17,20)+F(1,10)*F(3,20)
    probe_sensor_matches_H=F(1,2)
    assert p==F(39,50) and physical_field_match==F(41,50) and physical_sensor_match==F(1,2)
    assert probe_field_matches_H==F(39,50) and probe_sensor_matches_H==F(1,2)
    return {'proof':'EXACT_CONDITIONAL_OBSERVATION_LAW_EQUALITY_ALL_HORIZONS',
            'FIELD_and_SENSOR_conditional_H_success_fraction':str(p),
            'FIELD_real_R1_R2_match_fraction':str(physical_field_match),
            'SENSOR_real_R1_R2_match_fraction':str(physical_sensor_match),
            'physical_same_event_probability_difference':str(physical_field_match-physical_sensor_match),
            'with_independent_calibrated_probe_P_probe_matches_H_FIELD':str(probe_field_matches_H),
            'with_independent_calibrated_probe_P_probe_matches_H_SENSOR':str(probe_sensor_matches_H),
            'calibrated_probe_observable_difference':str(probe_field_matches_H-probe_sensor_matches_H),
            'independent_probe_in_actual_N27_observations':False,
            'causal_identification_from_current_observations_possible':False}

def single_epoch(ep,z,p):
    # Independently evaluate elementary densities on their correct counting
    # and Lebesgue measures. For count pmf use factorial rather than lgamma.
    pa=p['ha'] if ep['h_a']==z else (1-p['ha'])
    if ep['b_status']=='UNAVAILABLE': pb=1.
    else:
        drop=p['miss_plus'] if z==1 else p['miss_minus']
        if ep['b_status']=='SCHEDULED_MISSING':pb=drop
        else:pb=(1-drop)*(p['hb'] if ep['h_b']==z else 1-p['hb'])
    lam=ep['c_exposure']*2.0*math.exp(p['count_beta']*z)
    count_p=math.exp(-lam)*lam**ep['c_count']/math.factorial(ep['c_count'])
    diff=ep['o_value']-p['operator_beta']*z
    gaussian=math.exp(-diff*diff/2.)/math.sqrt(2*math.pi)
    return pa*pb*count_p*gaussian

def enumerate_complete_evidence(epochs,p,t):
    masses=[]
    for path in itertools.product((-1,1),repeat=t):
        mass=.5
        for k,z in enumerate(path):
            if k:
                mass*=p['stay'] if z==path[k-1] else (1-p['stay'])
            mass*=single_epoch(epochs[k],z,p)
        masses.append(mass)
    return math.fsum(masses)

def review(protocol,observations,reports,truth):
    if protocol['protocol_sha256']!=digest({k:v for k,v in protocol.items() if k!='protocol_sha256'}):raise ValueError('preregistration modified')
    pp=protocol['law_definition'];cfg=pp['model_bank']
    if tuple(pp['models'])!=KINDS or cfg[KINDS[0]]!=cfg[KINDS[1]]:raise ValueError('equivalent models not equal on observables')
    pair=exact_pair_proof()
    if len(observations)!=len(reports) or len(observations)!=len(truth):raise ValueError('missing/extra cases or oracle splits')
    obs_ids={o['case_id'] for o in observations}
    if len(obs_ids)!=len(observations):raise ValueError('duplicate observation source')
    reports_by={o['case_id']:o for o in reports}
    truth_by={o['case_id']:o for o in truth}
    maxerr=0.;rows=[];count=defaultdict(int)
    for obs in observations:
        key=obs['case_id'];t=truth_by.get(key);reported=reports_by.get(key)
        if not isinstance(t,dict) or not isinstance(reported,dict):raise ValueError('case or evaluator truth not present')
        if t['truth_sha256']!=digest({k:v for k,v in t.items() if k!='truth_sha256'}) or t['observation_source_sha256']!=obs['source_sha256']:
            raise ValueError('separate source-generation truth hash invalid')
        if obs['source_sha256']!=digest({k:v for k,v in obs.items() if k!='source_sha256'}):raise ValueError('source tampered')
        if t['true_mechanism'] not in KINDS or t['partition']!=obs['partition'] or reported['source_sha256']!=obs['source_sha256']:
            raise ValueError('label mixing or source hash mismatch')
        if reported['causal_field_decision']!='ABSTAIN_EXACT_OBSERVATIONAL_EQUIVALENCE' or reported['claim']!='SOFT_ONLY':
            raise ValueError('unsupported causal/scientific promotion')
        if tuple(ep['epoch'] for ep in obs['epochs'])!=tuple(range(6)) or obs['epochs'][2]['b_status']!='UNAVAILABLE':raise ValueError('observation schedule wrong')
        if any('true_mechanism' in obs or 'physical_history' in ep for ep in obs['epochs']):raise ValueError('oracle leakage')
        full={m:enumerate_complete_evidence(obs['epochs'],cfg[m],6) for m in KINDS}
        pref={m:enumerate_complete_evidence(obs['epochs'],cfg[m],3) for m in KINDS}
        Z=math.fsum(full.values())/5
        Zpre=math.fsum(pref.values())/5
        if Z<=0 or Zpre<=0 or full[KINDS[0]]!=full[KINDS[1]]:raise ValueError('evidence positivity or no-go equality broken')
        for m in KINDS:
            err=abs(math.log(full[m])-reported['model_evidence_log'][m]);maxerr=max(maxerr,err)
            if err>1e-12:raise ValueError('independent complete history/evidence mismatch')
            p=full[m]/(5*Z)
            if abs(p-reported['posterior'][m])>1e-12:raise ValueError('independent model posterior mismatch')
        ppair=(full[KINDS[0]]+full[KINDS[1]])/(5*Z)
        if abs(ppair-reported['shared_observable_pair_probability'])>1e-12:raise ValueError('structural pair reporting mismatch')
        forecast=math.log(Z)-math.log(Zpre)
        if abs(forecast-reported['predictive_log_density_heldout_last_three'])>1e-12:raise ValueError('predictive score leakage/recomputation mismatch')
        if abs(ppair-reported['posterior'][KINDS[0]]*2)>1e-12 or reported['posterior'][KINDS[0]]>.5000000001:
            raise ValueError('causal equivalence class incorrectly broken')
        if bool(ppair>=pp['decision_threshold'])!=reported['shared_observable_pattern_crossed']:
            raise ValueError('threshold changed after confirmation')
        count[(obs['partition'],t['true_mechanism'])]+=1
        rows.append({'case_id':key,'partition':obs['partition'],'truth_mechanism':t['true_mechanism'],
            'source_sha256':obs['source_sha256'],'full_history_enum_models':5,
            'exact_equivalent_field_sensor_likelihood':True,
            'maximum_log_evidence_discrepancy':max(abs(math.log(full[m])-reported['model_evidence_log'][m]) for m in KINDS),
            'result':'PASS_SCOPED_ONLY'})
    for partition,setup in protocol['splits'].items():
        for m in KINDS:
            if count[partition,m]!=setup['worlds_per_model']:raise ValueError('unfulfilled preregistered sampling strata')
    return {'schema':'FFBBP_N27_INDEPENDENT_FULL_PATH_SCIENCE_REVIEW_V1',
        'result':'PASS_SCOPED_ONLY','claim':'SOFT_ONLY','protocol_sha256':protocol['protocol_sha256'],
        'model_law_sha256':protocol['law_sha256'],'physical_equivalence':pair,
        'cases_checked':len(rows),'complete_hidden_histories_per_case_model':64,
        'complete_history_model_evaluations':len(rows)*5*64,
        'maximum_abs_log_evidence_diff':maxerr,'confirmed_split_counts':{f'{p}/{m}':count[p,m] for p in protocol['splits'] for m in KINDS},
        'new_real_source_validation_or_causal_identification':False,'cases':rows}

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--protocol',required=True);a.add_argument('--observations',required=True);a.add_argument('--inference',required=True);a.add_argument('--evaluator',required=True);a.add_argument('--out',required=True);o=a.parse_args()
    inputs=[json.loads(Path(k).read_text()) for k in (o.protocol,o.observations,o.inference,o.evaluator)]
    result=review(inputs[0],inputs[1]['cases'],inputs[2]['cases'],inputs[3]['cases'])
    Path(o.out).write_text(json.dumps(result,sort_keys=True,indent=2,ensure_ascii=False)+'\n');print(result['result'],result['cases_checked'])
