"""D24U: exact-real likelihood-ratio transport for preregistered C07 B1 empty.

This is *not* a new continuous-Beta quadrature nor a source binary64-q2 error
bound. It transfers D24Q's 10 positive complete-history evidence enclosures to
exactly one new observation by a global positive likelihood-ratio bound.
No historical source is altered; full joint and operational claims abstain.
"""
from __future__ import annotations
from fractions import Fraction as Q
from itertools import product
from hashlib import sha256
import json
from pathlib import Path

from .common import Refusal, digest
from .gaussian_group_bridge import GaussianGroupBridgeModel
from .e7_e3g_selected_gaussian import SelectedGaussianEpoch, SelectedGaussianProfile
from .e7_e3g_d_gaussian_interval import _rat, gaussian_density, _exp_real_bounds

SCHEMA='FFBBP_D24U_C07_EXACT_REAL_MARK_TO_EMPTY_LIKELIHOOD_TRANSPORT_V1'
PROTO_SCHEMA='FFBBP_D24R_PREREGISTERED_SYNTHETIC_CONDITIONAL_ORACLE_V1'
PARENT_SCHEMA='FFBBP_D24Q_SINGLE_SURVIVOR_TERMINAL_CARDINALITY_V1'
FROZEN_D24R_PROTOCOL_SHA='5a2058d33630e36eaf334c17d44f4e7b08eff5ac3f0f1fe48c2c316829a53dd8'
FROZEN_D24Q_CERT_CANONICAL_SHA='87ecf0f6bbf412da659e4a803043eac9fbfd08c40fe28d411f2130682b36c4b7'
FROZEN_NEW_OBSERVATION_SHA='646b0635e4e2f410594112b2a823abb2ddefc4a75e2ca69c977cddb5e50f2b30'
PRIMARY='C07_B1_empty'
_CONTROL='C00_frozen_control'
COUNT={'0_births_0_late':0,'0_births_1_late':1,'0_births_2_late':2,
       '1_births_extinct_1_late':1,'1_births_extinct_no_late':0,
       '1_births_survive_1_late':2,'1_births_survive_no_late':1,
       '2_births_extinct_no_late':0,'2_births_one_survive_no_late':1,
       '2_births_two_survive_no_late':2}

def _json_sha(o):
    return sha256(json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()

def _check_case_locked(protocol,parent):
    if protocol.get('schema')!=PROTO_SCHEMA or protocol.get('mandatory_abstention') is not True:
        raise Refusal('D24U frozen preregistration not identified')
    if protocol.get('pre_execution_digest')!=FROZEN_D24R_PROTOCOL_SHA or _json_sha({k:v for k,v in protocol.items() if k!='pre_execution_digest'})!=FROZEN_D24R_PROTOCOL_SHA:
        raise Refusal('D24U preregistration digest mismatch')
    cases={c['id']:c for c in protocol['cases']}
    if len(cases)!=len(protocol['cases']) or set(cases)!={
        'C00_frozen_control','C01_A0_active_empty','C02_A0_unavailable_unscheduled',
        'C03_B0_scheduled_missing','C04_A1_scheduled_missing','C05_B1_scheduled_missing',
        'C06_B1_unavailable_unscheduled','C07_B1_empty','C08_B1_shift_minus025',
        'C09_B1_shift_plus125','C10_nuisance_rho0','C11_nuisance_rho1',
        'C12_count_nuisance_gains0','C13_return_field_gain0','C14_motion_field_gain0',
        'C15_population_coupling0','C16_group_spatial_coupling0'}:
        raise Refusal('D24U preregistration case set changed')
    control,new=cases[_CONTROL],cases[PRIMARY]
    if parent.get('schema')!=PARENT_SCHEMA or parent.get('claim')!='SOFT_ONLY' or parent.get('mandatory_abstention') is not True:
        raise Refusal('D24U inherited D24Q certificate authority mismatch')
    if _json_sha(parent)!=FROZEN_D24Q_CERT_CANONICAL_SHA:
        raise Refusal('D24U canonical D24Q parent certificate altered')
    if not isinstance(parent.get('all_histories'),dict) or set(parent['all_histories'])!=set(COUNT):
        raise Refusal('D24U inherited history partition not exact')
    for k,v in parent['all_histories'].items():
        if v['count']!=COUNT[k] or Q(v['lower_exact'])<=0 or Q(v['lower_exact'])>Q(v['upper_exact']):
            raise Refusal('D24U old history interval invalid')
    if new.get('observation_digest')!=FROZEN_NEW_OBSERVATION_SHA:
        raise Refusal('D24U frozen C07 target observation digest mismatch')
    for case in (control,new):
        if type(case['model_digest']) is not str or len(case['model_digest'])!=64:
            raise Refusal('D24U unbound source model')
        if _json_sha(case['profile'])!=case['profile_digest'] or _json_sha(case['epochs'])!=case['observation_digest']:
            raise Refusal('D24U source observation/profile identity changed')
    for k,j in [('model_sha256','model_digest'),('profile_sha256','profile_digest'),('observations_sha256','observation_digest')]:
        if parent[k]!=control[j]: raise Refusal('D24U inherited source mismatch')
    if new['model']!=control['model'] or new['profile']!=control['profile'] or new['model_digest']!=control['model_digest']:
        raise Refusal('D24U changed model or nuisance, not mask-only')
    if new.get('change')!='mask' or new.get('change_value')!=[1,'B','active_empty']:
        raise Refusal('D24U changed preregistration case meaning')
    if len(control['epochs'])!=2 or len(new['epochs'])!=2 or new['epochs'][0]!=control['epochs'][0]:
        raise Refusal('D24U earlier sensor/epoch altered')
    a,b=control['epochs'][1],new['epochs'][1]
    if a['scheduled_missing_sensors']!=b['scheduled_missing_sensors'] or len(a['epoch']['opportunities'])!=2:
        raise Refusal('D24U opportunity schedule altered')
    aops={op['sensor_id']:op for op in a['epoch']['opportunities']}
    bops={op['sensor_id']:op for op in b['epoch']['opportunities']}
    if aops['A']!=bops['A'] or set(aops)!=set(bops)=={'A','B'}:
        raise Refusal('D24U other sensor changed')
    if aops['B']['status']!='ACTIVE' or aops['B']['marks']!=[[0.25]] or bops['B']['status']!='ACTIVE' or bops['B']['marks']!=[]:
        raise Refusal('D24U only B1 marked-to-empty source alteration supported')
    provenance={'source_sha256','raw_origin_sha256','calibration_id','marks'}
    if {k:v for k,v in aops['B'].items() if k not in provenance}!={k:v for k,v in bops['B'].items() if k not in provenance}:
        raise Refusal('D24U unmodeled B1 sensor changes')
    m=GaussianGroupBridgeModel.from_dict(control['model'])
    p=SelectedGaussianProfile.from_dict(control['profile'])
    if m.model_digest!=control['model_digest'] or digest(p.to_dict())!=control['profile_digest']:
        raise Refusal('D24U model/profile constructors do not agree with source')
    for c in (control,new):
        eps=tuple(SelectedGaussianEpoch.from_dict(e) for e in c['epochs'])
        if eps[0].status('A')!='SCHEDULED_MISSING' or eps[0].status('B')!='ACTIVE' or eps[1].status('A')!='ACTIVE' or eps[1].status('B')!='ACTIVE':
            raise Refusal('D24U not declared mask sequence')
    return m,p,control,new


def _bounds_by_terminal_count(model,profile,control):
    prm=profile.sensors['B'];s=model.observation.sensors['B']
    y=_rat(control['epochs'][1]['epoch']['opportunities'][1]['marks'][0][0]);
    rp=_rat(prm.report_nonempty);r0=_rat(prm.report_empty)
    if not 0<rp<=1 or not 0<r0<=1 or not 0<_rat(s['clutter_rate']):
        raise Refusal('D24U strictly positive source report and clutter required')
    if model.group.base.max_live!=2 or model.group.base.site_count!=2 or model.observation.E!=2 or model.observation.M!=1:
        raise Refusal('D24U source dimensions are not the pinned two-entity scalar catalog')
    count_bounds={};details={}
    nuisance=((0,Q(1)-_rat(profile.shared_state_probability)),(-1,_rat(profile.shared_state_probability)/2),(1,_rat(profile.shared_state_probability)/2))
    if sum((q for sg,q in nuisance),Q())!=1:raise Refusal('D24U nuisance sign weights not normalized as stored')
    signs=[sg for sg,q in nuisance if q>0]
    for count in (0,1,2):
        signs_entries=[]
        for f,sgn in product((0,1),signs):
            field=tuple(_rat(v) for v in model.group.base.field_values[f]);
            minresponse=sum((min(Q(0),v) for v in field),Q());maxresponse=sum((max(Q(0),v) for v in field),Q())
            gain=_rat(model.field_return_gain)
            if gain<0:raise Refusal('D24U nonnegative frozen return gain required')
            loexp=_exp_real_bounds(gain*minresponse)[0];hiexp=_exp_real_bounds(gain*maxresponse)[1]
            g=1+sgn*_rat(prm.relative_count_gain)
            if g<=0:raise Refusal('D24U nuisance violates positive rate modulation')
            clut=_rat(s['clutter_rate'])
            cga=gaussian_density(y,_rat(s['clutter_mean'][0])+sgn*_rat(prm.mark_bias[0]),_rat(s['clutter_covariance'][0][0]))
            target_bounds=[]
            for z in range(model.group.base.site_count*model.observation.E):
                base=_rat(s['rates'][z]);
                if base<=0:raise Refusal('D24U model target rate must be positive')
                gd=gaussian_density(y,_rat(s['means'][z][0])+sgn*_rat(prm.mark_bias[0]),_rat(s['covariances'][z][0][0]))
                target_bounds.append((base*loexp,base*hiexp,base*loexp*gd[0],base*hiexp*gd[1]))
            lam_l=g*(clut+count*min(v[0] for v in target_bounds))
            lam_u=g*(clut+count*max(v[1] for v in target_bounds))
            ml=g*(clut*cga[0]+count*min(v[2] for v in target_bounds))
            mu=g*(clut*cga[1]+count*max(v[3] for v in target_bounds))
            if not 0<ml<=mu or not 0<lam_l<=lam_u or lam_u>=24:
                raise Refusal('D24U source-wide mark/intensity bound invalid')
            # J_empty(s)/J_mark(s) = r_empty / [r_nonempty*M_s]; Poisson factors cancel exactly.
            ratio_lo=r0/(rp*mu);ratio_hi=r0/(rp*ml)
            signs_entries.append({'field':f,'nuisance_sign':sgn,
              'intensity_lower_exact':str(lam_l),'intensity_upper_exact':str(lam_u),
              'mark_intensity_lower_exact':str(ml),'mark_intensity_upper_exact':str(mu),
              'empty_over_mark_lower_exact':str(ratio_lo),
              'empty_over_mark_upper_exact':str(ratio_hi)})
        low=min(Q(v['empty_over_mark_lower_exact']) for v in signs_entries)
        hi=max(Q(v['empty_over_mark_upper_exact']) for v in signs_entries)
        assert 0<low<=hi
        count_bounds[count]=(low,hi);details[str(count)]=signs_entries
    return count_bounds,details


def certify(protocol,parent):
    model,profile,control,new=_check_case_locked(protocol,parent)
    ranges,proof=_bounds_by_terminal_count(model,profile,control)
    histories={};masses={k:[Q(0),Q(0)] for k in (0,1,2)}
    for h in sorted(COUNT):
        v=parent['all_histories'][h];k=COUNT[h]; old=(Q(v['lower_exact']),Q(v['upper_exact']))
        l=old[0]*ranges[k][0];u=old[1]*ranges[k][1]
        if not 0<l<=u:raise Refusal('D24U nonpositive transported history mass')
        histories[h]={'count':k,'lower_exact':str(l),'upper_exact':str(u),
              'method':'POSITIVE_MARK_TO_EMPTY_LIKELIHOOD_RATIO_TRANSPORT_FROM_D24Q',
              'fresh_numerical_integral':False}
        masses[k][0]+=l;masses[k][1]+=u
    evidence_l=sum((x[0] for x in masses.values()),Q(0))
    evidence_u=sum((x[1] for x in masses.values()),Q(0))
    if not 0<evidence_l<=evidence_u:raise Refusal('D24U evidence denominator cannot be certified')
    posterior={}
    for k in (0,1,2):
        L,U=masses[k];other=[j for j in (0,1,2) if j!=k]
        lo=L/(L+sum((masses[j][1] for j in other),Q()))
        hi=U/(U+sum((masses[j][0] for j in other),Q()))
        if not Q(0)<lo<=hi<=Q(1):raise Refusal('D24U invalid posterior enclosure')
        posterior[str(k)]={'lower_exact':str(lo),'upper_exact':str(hi),'lower_display':float(lo),'upper_display':float(hi),
          'unnormalized_lower_exact':str(L),'unnormalized_upper_exact':str(U)}
    return {'schema':SCHEMA,'claim':'SOFT_ONLY','mandatory_abstention':True,
      'decision':'ABSTAIN_FULL_JOINT_AND_OPERATIONAL','primary_case_id':PRIMARY,
      'comparison_case_id':'C05_B1_scheduled_missing','comparison_complete_posterior_computed':False,
      'source_preregistration_digest':protocol['pre_execution_digest'],
      'source_model_sha256':control['model_digest'],'source_profile_sha256':control['profile_digest'],
      'old_observation_sha256':control['observation_digest'],'new_observation_sha256':new['observation_digest'],
      'inherited_D24Q_history_source_sha256':parent['observations_sha256'],
      'conditional_exact_real_rational_exp_and_gaussian_interval':True,
      'all_nuisance_signs_and_both_fields_checked':True,'history_count_to_ratio_intervals':{
        str(k):{'lower_exact':str(v[0]),'upper_exact':str(v[1]),'lower_display':float(v[0]),'upper_display':float(v[1])}
        for k,v in ranges.items()},
      'source_factor_proof_ledger':proof,'complete_disjoint_ten_history_evidence_enclosures':histories,
      'terminal_posterior_count_enclosures':posterior,'total_evidence_lower_exact':str(evidence_l),
      'total_evidence_upper_exact':str(evidence_u),'total_evidence_display':[float(evidence_l),float(evidence_u)],
      'full_bayesian_model_not_refitted':True,'source_positive_ratio_measure_transport':True,
      'new_source_specific_continuous_beta_numerical_quadrature_run':False,
      'new_finite_q2_reference_executed':False,'new_source_finite_q2_binary64_allowance_derived':False,
      'new_TV_vs_q2_error_certified':False,
      'new_complete_field_group_site_trajectory_posterior_certified':False,
      'real_world_detection_or_actor_identity_authorized':False,
      'D24Q_tv_not_transferred':True,'historical_D9_archive_bytes_restored':False}
