"""E7-S7-D deterministic temporal source-specific identifiability reference.

No new CONFIRM, no observation of real instruments and no detector retuning.
Source binary64 consistency is a *diagnostic* separate from exact real
arithmetic enclosures. All failed comparison/refusals are loud.
"""
from __future__ import annotations
import math
import hashlib
import json
from fractions import Fraction as Q
from pathlib import Path
from .e7_s7_real_interval import CertificateRefusal
from .e7_s7_d_temporal import (
 FAMILIES, SCALE, ZERO, check_nominal_parameters, check_model_normalization,
 probability,record,validate,ever_joint_probe_environment,positive_gap,outside,
 tv_one_epoch,tv_two_epochs,total_variation_coupling_upper,_reference_pair,
 plus,times,mark,GRID,masked_symbols,q_interval,
)

HORIZONS=(1,2,4,8,16)
PAIRS=(('physical_field','independent'),('physical_field','sensor_nuisance'),
       ('physical_field','interaction_only'),('physical_field','field_plus_interaction'))
MASK_TWO=(False,False,True,False,True)+(False,)*8
MASK_FIVE=(True,True,True,True,True)


def fixtures(n,mode):
    if n not in HORIZONS or mode not in ('TWO_MARKS','JOINT_REFERENCE_WITNESS','FIVE_SIGNALS','ALL_UNAVAILABLE'):
        raise CertificateRefusal('S7-D only four predeclared deterministic fixture types')
    rows=[]
    for t in range(n):
        y=[None]*13
        if mode in ('TWO_MARKS','FIVE_SIGNALS'):
            y[2]=t%2;y[4]=(t//2)%2
            if mode=='FIVE_SIGNALS':y[0]=t%2;y[1]=(t+1)%2;y[3]=(t//2)%2
        if mode=='JOINT_REFERENCE_WITNESS':
            y[2]=t%2;y[4]=(t//2)%2
            # One fallible standard is observed jointly by its instrument
            # and a separate synthetic witness; others are unavailable.
            y[5]=t%2;y[9]=(t+1)%2
            y[8]=(t+1)%2;y[12]=t%2
        rows.append(record(t,y))
    return rows


def verify_binary64_diagnostic():
    # Source law can be used for a *diagnostic* comparison, but not as an
    # independent derivation of real-math enclosure validity.
    from .e7_s5_reference_integrity import likelihoods
    from .e7_mechanism_reference import default_bank
    from .e7_s5_history_oracle import reference_evidence
    comparisons=0;maxabs=0.;oracle=0;maxlogdiff=0.
    for n in HORIZONS:
        for mode in ('TWO_MARKS','JOINT_REFERENCE_WITNESS','FIVE_SIGNALS','ALL_UNAVAILABLE'):
            records=fixtures(n,mode)
            logs=likelihoods(records)[0]
            for j,model in enumerate(FAMILIES):
                cert=probability(model,records)
                actual=math.exp(logs[j])
                lo=cert[0]/SCALE;hi=cert[1]/SCALE
                delta=max(lo-actual,actual-hi,0.)
                maxabs=max(maxabs,delta)
                if delta>max(1e-12,abs(actual)*2e-12):
                    raise CertificateRefusal('S7-D source binary64 law differs from reconstructed ideal-real law')
                comparisons+=1
                if n in (1,2):
                    check=reference_evidence(default_bank()[j],records)
                    maxlogdiff=max(maxlogdiff,abs(check-logs[j]))
                    if abs(check-logs[j])>2e-10:
                        raise CertificateRefusal('S7-D independent two-epoch history oracle mismatch')
                    oracle+=1
    return {'binary64_source_comparisons':comparisons,'max_float_to_real_enclosure_excess':maxabs,
            'independent_complete_history_checks':oracle,
            'max_independent_history_log_discrepancy':maxlogdiff,
            'binary64_ideal_real_equivalence_is_not_formally_proved':True}


def joint_reference_vs_naive_independence():
    # Demonstrate the required standard marginalization. With an integrity
    # flip possibility, witness+instrument outcomes are NOT independent after
    # the actual standard is integrated away.
    true_joint=_reference_pair(1,1,0,'1.10',1)
    pa=_reference_pair(1,None,0,'1.10',1)
    pb=_reference_pair(None,1,0,'1.10',1)
    wrong=times(pa,pb)
    diff=positive_gap(true_joint,wrong)
    if diff[0]<=0:raise CertificateRefusal('reference+witness dependence witness not established')
    return {'joint_nominal_zero_instrument_one_witness_one':outside(true_joint),
            'invalid_product_of_marginals':outside(wrong),
            'strict_gap':outside(diff),
            'proof':'single actual-standard sum; wrong product double-marginalizes stimulus',
            'not_real_sensor_authenticity':True}


def run_s7_d():
    pins=check_nominal_parameters();normal=check_model_normalization()
    comparisons=verify_binary64_diagnostic()
    two_epoch={}
    for a,b in PAIRS:
        key=f'{a}_VS_{b}'
        t1=tv_one_epoch(a,b,MASK_TWO)
        t2=tv_two_epochs(a,b,MASK_TWO)
        if t2[0]+10**34<t1[1]:
            raise CertificateRefusal('TV projection monotonicity violated for two epochs')
        two_epoch[key]={'T1_two_signal_tv':outside(t1),
                        'T2_two_signal_sequence_tv':outside(t2),
                        'full_T2_alphabet':16,'exact_tv_interval_not_just_witness':True,
                        'stronger_T2_than_T1':t2[0]>t1[1]}
    temporal=[]
    for n in HORIZONS:
        p={name:ever_joint_probe_environment(name,n) for name in ('physical_field','independent','sensor_nuisance','interaction_only','field_plus_interaction')}
        gaps={}
        for a,b in PAIRS:
            gaps[b]={'event_tv_lower':outside(positive_gap(p[a],p[b])),
                     'direction':'LOWER', 'full_horizon_TV_lower_by_event':True}
        upper_two=total_variation_coupling_upper('physical_field','independent',n,MASK_TWO[0:5])
        upper_five=total_variation_coupling_upper('physical_field','independent',n,MASK_FIVE)
        # The 2-epoch exact-TV lower should never exceed the valid upper.
        if n==2 and Q(two_epoch['physical_field_VS_independent']['T2_two_signal_sequence_tv']['low_fraction'])>Q(upper_two['tv_upper']['high_fraction']):
            raise CertificateRefusal('coupling bound excludes exact two-epoch TV')
        temporal.append({'epochs':n,'event':'AT_LEAST_ONE_PHYSICAL_PROBE_1_AND_ENVIRONMENT_BOTH_ONE',
                        'event_availability':'TWO_DECLARED_SIGNAL_OPPORTUNITIES_ACTIVE_EACH_EPOCH; OTHERS_MARGINALIZED',
                        'probabilities':{m:outside(v) for m,v in p.items()},
                        'lower_tv_by_event':gaps,
                        'upper_tv_field_vs_independent_two_signal':upper_two,
                        'upper_tv_field_vs_independent_full_five_signal':upper_five,
                        'full_reference_and_witness_marks_can_be_COUPLED_identically_only_under_same_calibration_law':True})
    true_joint=joint_reference_vs_naive_independence()
    return {'schema':'FFBBP_E7_S7_D_IDEAL_REAL_TEMPORAL_FIXED_MASK_V1',
            'claim':'SOFT_ONLY','parent_sha256':'7b3805835fef1432f8b7f798766648016ad51fc5e2fd424c29b7a8ce61afdd76',
            'physical_models':'FROZEN_DEFAULT_S5_FINITE_HIDDEN_STATES_PLUS_18_MARKOV_CALIBRATION_INTEGRITY',
            'source_pinned':pins,'all_unavailable_temporal_normalization':normal,
            'reference_witness_dependence':true_joint,
            'source_binary64_and_separate_history_diagnostic':comparisons,
            'two_epoch_tv_complete_two_signal_law':two_epoch,
            'horizons':temporal,
            'mathematical_guarantee':'NONALIAS_FINITE_HORIZON_TV_LOWER_FROM_WITNESS; TV_UPPER_FROM_EXPLICIT_HIDDEN_COUPLING; TWO_EPOCH_EXACT_OUTCOME_SUM',
            'exact_arithmetic_kind':'EXACT_RATIONAL_FIXED_POINT_OUTWARD_INTERVAL_WITH_CERTIFIED_TAYLOR_REM',
            'no_unjustified_iid_temporal_factorization':True,
            'reference_and_witness_integrated_jointly_once':True,
            'availability_mask_exogenous_and_FROZEN':True,
            'missingness_distribution_unmodeled':True,
            'no_full_13_mark_TV_exactness':True,
            'no_s5_binary64_rounding_certification':True,
            'no_new_confirm_or_external_sensor_calibration':True,
            'no_general_causal_identification':True,
            'no_E3G_PMBM_qualification':True,
            'no_high_stakes_action_authority':True,
            'table_values_are_ideal_real_mathematical_not_empirical_rates':True}
