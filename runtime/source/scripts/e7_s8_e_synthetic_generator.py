#!/usr/bin/env python3
"""E7-S8-E finite in-model synthetic source, never authentic external data.

Only a synthetic physical generator: shares pinned model parameter objects and
transition matrices with the existing E7 family. It does not import the new
S8-E likelihood module or consume inference outputs. The source-specific
correlated pair sampler uses a latent common uniform random variable.
"""
from __future__ import annotations
import math,random
from ffbbp.e7_mechanism_reference import default_bank,hidden_states,initial_distribution,transition_matrix,emit_prob,sigmoid
from ffbbp.e7_s5_reference_integrity import GRID,PRIOR,gain_integrity_transition,FLIP_PROB,WITNESS_ACCURACY

FAMILIES=default_bank()
PROFILES={
 'NO_CORRELATION_COMPLETE':{'rho':0.,'reference_report_if_correct':1.,'reference_report_if_wrong':1.,
            'witness_report_if_correct':1.,'witness_report_if_wrong':1.},
 'CORRELATED_COMPLETE':{'rho':.8,'reference_report_if_correct':1.,'reference_report_if_wrong':1.,
            'witness_report_if_correct':1.,'witness_report_if_wrong':1.},
 'INDEPENDENT_MNAR':{'rho':0.,'reference_report_if_correct':.92,'reference_report_if_wrong':.3,
            'witness_report_if_correct':.94,'witness_report_if_wrong':.6},
 'CORRELATED_MNAR':{'rho':.8,'reference_report_if_correct':.92,'reference_report_if_wrong':.3,
            'witness_report_if_correct':.94,'witness_report_if_wrong':.6},
}
ASSUMED_PROFILE={'rho':.4,'reference_report_if_correct':.92,'reference_report_if_wrong':.3,
            'witness_report_if_correct':.94,'witness_report_if_wrong':.6}

def sample_weighted(rng,weights):
    u=rng.random();c=0.0
    for idx,p in enumerate(weights):
        c+=float(p)
        if u<c:return idx
    return len(weights)-1

def mark(rng,p):return int(rng.random()<p)

def make_world(seed,mechanism_id,regime,epochs=4):
    rng=random.Random(seed)
    model=FAMILIES[mechanism_id]
    profile=PROFILES[regime]
    states=hidden_states(model)
    ix=sample_weighted(rng,initial_distribution(model))
    calidx=sample_weighted(rng,PRIOR)
    phy=transition_matrix(model)
    ct=gain_integrity_transition()
    records=[]
    for t in range(epochs):
        if t:
            ix=sample_weighted(rng,phy[ix]);calidx=sample_weighted(rng,ct[calidx])
        state=states[ix];pg,eg,z=GRID[calidx]
        channels=[mark(rng,emit_prob(model,state,(1,None))) if i==0 else
                  mark(rng,emit_prob(model,state,(None,1))) for i in (0,1)]
        probes=[mark(rng,.5 if state[i] is None else sigmoid(pg*(2*state[i]-1))) for i in (0,1)]
        env=mark(rng,sigmoid(eg*state[2]) if state[2]!=0 else .5)
        ref={};witness={}
        for sensor,gain in (('physical_probe',pg),('environment_probe',eg)):
            rv=[];wv=[]
            for nominal in (0,1):
                actual=nominal if rng.random()>FLIP_PROB[z] else 1-nominal
                pref=sigmoid(gain)
                # Comonotone pair with probability rho; independent otherwise.
                if rng.random()<profile['rho']:
                    u=rng.random();cr=(u<pref);cw=(u<WITNESS_ACCURACY)
                else:
                    cr=(rng.random()<pref);cw=(rng.random()<WITNESS_ACCURACY)
                yr=actual if cr else 1-actual
                yw=actual if cw else 1-actual
                ref_r=(profile['reference_report_if_correct'] if cr else profile['reference_report_if_wrong'])
                wit_r=(profile['witness_report_if_correct'] if cw else profile['witness_report_if_wrong'])
                rv.append(yr if rng.random()<ref_r else 'M')
                wv.append(yw if rng.random()<wit_r else 'M')
            ref[sensor]=rv;witness[sensor]=wv
        records.append({'epoch':t,'channels':channels,'physical_probes':probes,'environment_probe':env,
            'calibration_checks':ref,'reference_audits':witness})
    return records,{'mechanism':model.mechanism,'regime':regime,'mechanism_id':mechanism_id,
                    'field_positive':model.mechanism in ('physical_field','field_plus_interaction'),
                    'generator_uses_model_bank_parameters':True,
                    'sensor_profile_hidden_from_inference':True,
                    'physical_source_authenticated':False}
