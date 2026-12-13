"""S5 independent synthetic simulator. Does NOT import ffbbp inference/oracle.

Generates the latent physical model, drifting sensor gains, nominal reference
standard integrity, and a synthetic independent witness. Mechanism, true
gains, integrity, and flips are supplied ONLY to the restricted oracle output.
"""
from __future__ import annotations
import math,random

PG=(.15,1.10,2.65);EG=(.12,.65,1.80)
PPR=(.25,.40,.35);EPR=(.25,.40,.35)
TRUST_PRIOR=(.90,.10);TT=((.96,.04),(.25,.75))

def logistic(x):return 1/(1+math.exp(-x)) if x>=0 else math.exp(x)/(1+math.exp(x))
def sample(values,weights,rng):
    t=rng.random()*sum(weights)
    for x,p in zip(values,weights):
        t-=p
        if t<=0:return x
    return values[-1]

def sample_world(spec,seed,*,epochs=16,regime='IN_SUPPORT',
                 channel_dropout=.1,reference_dropout=.13,witness_dropout=.12):
    r=random.Random(seed)
    fam=spec['mechanism'];alias=fam in ('equiv_field','equiv_sensor')
    latent=fam not in ('independent','interaction_only')
    u=r.choice((-1,1)) if latent else 0
    last=None;gp=sample([0,1,2],PPR,r);ge=sample([0,1,2],EPR,r)
    trust=sample([0,1],TRUST_PRIOR,r)
    observations=[];truth=[]
    for t in range(epochs):
        if t:
            if latent and r.random()>spec['latent_persistence']:u=-u
            gain_stay=.12 if regime=='FAST_DRIFT_OOD' else .80
            if r.random()>gain_stay:gp=r.choice([x for x in range(3) if x!=gp])
            if r.random()>gain_stay:ge=r.choice([x for x in range(3) if x!=ge])
            trust=sample([0,1],TT[trust],r)
        pg=PG[gp];eg=EG[ge]
        if regime=='VERY_WEAK_BELOW_SUPPORT':pg=.015;eg=.012
        if not alias:
            outcomes=[]
            for a in (0,1):
                for b in (0,1):
                    w=1.
                    for k,x in enumerate((a,b)):
                        v=0 if last is None else spec['physical_memory']*(2*last[k]-1)
                        if fam in ('physical_field','field_plus_interaction'):v+=spec['field_strength']*u
                        p=logistic(v);w*=p if x else 1-p
                    if fam in ('interaction_only','field_plus_interaction'):
                        w*=math.exp(spec['interaction_strength']*(2*a-1)*(2*b-1))
                    outcomes.append(((a,b),w))
            last=sample([x for x,_ in outcomes],[w for _,w in outcomes],r)
        else:last=None
        channels=[];probes=[]
        for k in (0,1):
            if r.random()<channel_dropout:channels.append(None)
            else:
                logit=(spec['nuisance_strength']*u if alias else spec['observable_strength']*(2*last[k]-1)+
                       (spec['nuisance_strength']*u if fam=='sensor_nuisance' else 0))
                channels.append(int(r.random()<logistic(logit)))
            probes.append(None if r.random()<channel_dropout else int(r.random()<(.5 if alias else logistic(pg*(2*last[k]-1)))))
        env=None if r.random()<channel_dropout else int(r.random()<(logistic(eg*u) if latent else .5))
        ref={};audit={};actual_status={};corrupt=trust
        if regime=='BAD_REFERENCE_LABELS_OOD':corrupt=1
        for name,g in (('physical_probe',pg),('environment_probe',eg)):
            marks=[];wmarks=[];actuals=[]
            for nominal in (0,1):
                flip_rate=(.85 if regime=='BAD_REFERENCE_LABELS_OOD' else (.40 if corrupt else 0.))
                actual=1-nominal if r.random()<flip_rate else nominal
                actuals.append(actual)
                marks.append(None if r.random()<reference_dropout else int(r.random()<logistic(g*(2*actual-1))))
                if r.random()<witness_dropout:wmarks.append(None)
                else:
                    if regime=='CORRELATED_WITNESS_OOD' and marks[-1] is not None and r.random()<.72:
                        # Deviates from independent witness assumption; oracle-only contamination.
                        wmarks.append(marks[-1])
                    else:
                        fidelity=.74 if regime=='LOW_FIDELITY_WITNESS_OOD' else .94
                        wmarks.append(int(r.random()<(fidelity if actual else 1-fidelity)))
            ref[name]=marks;audit[name]=wmarks;actual_status[name]=actuals
        observations.append({'epoch':t,'channels':channels,'physical_probes':probes,
          'environment_probe':env,'calibration_checks':ref,'reference_audits':audit})
        truth.append({'epoch':t,'physical_state':list(last) if last is not None else None,
          'field_state':u,'true_probe_gain':pg,'true_environment_gain':eg,
          'true_reference_corruption_state':corrupt,'true_stimuli':actual_status,
          'true_grid_indices':([gp,ge] if regime!='VERY_WEAK_BELOW_SUPPORT' else None)})
    return observations,{'true_family':fam,'regime':regime,
        'latent_states_oracle_only':truth,'synthetic_witness_not_external_certification':True}
