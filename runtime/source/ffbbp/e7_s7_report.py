"""Read-only phase A exact rational S7 report suitable for source or wheel."""
from fractions import Fraction as F
from .e7_s7_observable_law import check_source_specific_alias_identity, frozen_contract
from .e7_s7_causal_counterexample import construct_worlds, physical_history_facts
from .e7_s7_automaton import (equivalence_exact,probability_forward, exact_one_epoch_tv,
shared_latent_coupling_tv_upper,rational_string)
from .e7_s7_history_reference import complete_history_probability
from .e7_s7_identifiability import finite_event_tv_lower

def run_phase_a():
    alias=check_source_specific_alias_identity()
    yy=construct_worlds(False)
    yz=construct_worlds(True)
    eq=equivalence_exact(*yy,max_symbol_products=1000)
    distinct=equivalence_exact(*yz,max_symbol_products=1000)
    lower=finite_event_tv_lower(*yz,((None,None,1,1),))
    one_epoch_tv=exact_one_epoch_tv(*yz,(True,True,True,True))
    by_horizon=[]
    for h in (1,2,4,8,16):
        y=((1,0),)*h
        ap=probability_forward(yy[0],y)
        bp=probability_forward(yy[1],y)
        by_horizon.append({'horizon':h,'conditional_Y_word_probability_A':rational_string(ap),
                           'conditional_Y_word_probability_B':rational_string(bp),
                           'exact_rational_match':ap==bp,
                           'claimed_all_horizon_from_this_word_only':False})
    independent=[]
    for model in (*yy,*yz):
        y=(1,0,1,0) if len(model.symbols[0])==4 else (1,0)
        for t in (1,2,4):
            word=(y,)*t
            independent.append({'model':model.name,'epochs':t,
                                'forward_A':rational_string(probability_forward(model,word)),
                                'independent_history_B':rational_string(complete_history_probability(model,word)),
                                'equal':probability_forward(model,word)==complete_history_probability(model,word)})
    upper_y8=shared_latent_coupling_tv_upper(*yy,((True,True),)*8)
    upper_yz8=shared_latent_coupling_tv_upper(*yz,((True,True,True,True),)*8)
    report={
        'schema':'FFBBP_E7_S7_EXACT_RATIONAL_SUBPROFILE_PHASE_A_V1',
        'claim':'SOFT_ONLY',
        'source_parent_sha256':frozen_contract().parent_zip_sha256,
        'new_scientific_confirmation':'NOT_RUN',
        'new_real_sensor_evidence':'NOT_RUN',
        's5_general_nonalias_observable_law_equivalence':'NOT_PROVED',
        'alias_pinned':alias,
        'toy_counterexample_physical_distinction':physical_history_facts(),
        'restricted_Y_all_horizon_observational_equality':eq,
        'enriched_YZ_exact_distinct':distinct,
        'truthful_Z11_tv_event_lower':lower,
        'enriched_full_one_epoch_tv_exact':rational_string(one_epoch_tv),
        'same_Y_law_8_epoch_tv_upper':upper_y8,
        'enriched_YZ_8_epoch_tv_upper':upper_yz8,
        'rational_horizon_word_diagnostics':by_horizon,
        'independent_history_checks':independent,
        'S5_to_E3G_transfer_qualified':False,
        'unexecuted_external_benchmark':'NOT_RUN',
    }
    assert eq['status']=='EXACT_EQUALITY' and distinct['status']=='PROVED_DISTINCT_BY_OBSERVABLE_WITNESS'
    assert lower['TV_lower']=='1/16' and all(r['equal'] for r in independent)
    assert all(r['exact_rational_match'] for r in by_horizon)
    assert F(upper_y8['total_variation_upper'])==0
    return report

