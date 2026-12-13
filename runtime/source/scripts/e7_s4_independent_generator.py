"""E7-S4 independently sampled synthetic world, drifting gains, and standard checks.
Absolutely no import of ffbbp inference/oracle modules. Hidden mechanism,
physical states and true drifting calibration path remain oracle-only.
"""
from __future__ import annotations
import math,random

PG=(1.10,1.80,2.65)
EG=(0.65,1.20,1.80)
PPR=(.30,.35,.35)
EPR=(.30,.35,.35)

def _sig(v):return 1/(1+math.exp(-v)) if v>=0 else math.exp(v)/(1+math.exp(v))
def _choice(values,weights,rng):
    q=rng.random()*sum(weights)
    for v,w in zip(values,weights):
        q-=w
        if q<=0:return v
    return values[-1]

def sample_world(spec,seed,*,epochs=16,dropout=None,reference_dropout=.14,
                 regime='IN_GRID_DRIFT',lower_gain_override=(.10,.08),
                 reference_mislabel_rate=0.):
    if dropout is None:dropout={'channels':.1,'physical_probes':.1,'environment_probe':.12}
    rng=random.Random(seed)
    fam=spec['mechanism'];alias=fam.startswith('equiv_');latent=fam not in ('independent','interaction_only')
    u=rng.choice((-1,1)) if latent else 0;last=None
    gp=_choice((0,1,2),PPR,rng);ge=_choice((0,1,2),EPR,rng)
    obs=[];hidden=[]
    for t in range(epochs):
        if t:
            if latent and rng.random()>spec['latent_persistence']:u=-u
            if regime in ('IN_GRID_DRIFT','FAST_DRIFT','REFERENCE_MISLABELED'):
                stay=.20 if regime=='FAST_DRIFT' else .82
                if rng.random()>stay:gp=rng.choice([i for i in (0,1,2) if i!=gp])
                if rng.random()>stay:ge=rng.choice([i for i in (0,1,2) if i!=ge])
        pg=PG[gp] if regime!='LOW_GAIN_OUT_OF_GRID' else lower_gain_override[0]
        eg=EG[ge] if regime!='LOW_GAIN_OUT_OF_GRID' else lower_gain_override[1]
        if not alias:
            vals=[]
            for a in (0,1):
                for b in (0,1):
                    w=1.
                    for k,x in enumerate((a,b)):
                        z=(0. if last is None else spec['physical_memory']*(2*last[k]-1))
                        if fam in ('physical_field','field_plus_interaction'):z+=spec['field_strength']*u
                        p=_sig(z);w*=p if x else 1-p
                    if fam in ('interaction_only','field_plus_interaction'):
                        w*=math.exp(spec['interaction_strength']*(2*a-1)*(2*b-1))
                    vals.append(((a,b),w))
            last=_choice([x for x,_ in vals],[w for _,w in vals],rng)
        else:last=None
        channels=[];probes=[]
        for k in (0,1):
            if rng.random()<dropout['channels']:channels.append(None)
            else:
                z=(spec['nuisance_strength']*u if alias else
                   spec['observable_strength']*(2*last[k]-1)+(spec['nuisance_strength']*u if fam=='sensor_nuisance' else 0))
                channels.append(int(rng.random()<_sig(z)))
            if rng.random()<dropout['physical_probes']:probes.append(None)
            else:probes.append(int(rng.random()<(0.5 if alias else _sig(pg*(2*last[k]-1)))))
        env=None if rng.random()<dropout['environment_probe'] else int(rng.random()<(_sig(eg*u) if latent else .5))
        checks={}
        for name,g in (('physical_probe',pg),('environment_probe',eg)):
            marks=[]
            for standard in (0,1):
                if rng.random()<reference_dropout:marks.append(None);continue
                # The nominal standard is known; stress can covertly corrupt the reference stimulus identity.
                actual=1-standard if rng.random()<reference_mislabel_rate else standard
                marks.append(int(rng.random()<_sig(g*(2*actual-1))))
            checks[name]=marks
        obs.append({'epoch':t,'channels':channels,'physical_probes':probes,
                    'environment_probe':env,'calibration_checks':checks})
        hidden.append({'epoch':t,'physical_state':list(last) if last is not None else None,
                    'latent_state':u,'true_probe_gain':pg,'true_environment_gain':eg,
                    'calibration_grid_indices':[gp,ge] if regime!='LOW_GAIN_OUT_OF_GRID' else None})
    oracle={'true_family':fam,'true_gain_trajectory':hidden,
            'drift_regime':regime,'reference_standards_exogenous':True,
            'reference_standards_certification_external':False,
            'reference_mislabel_rate_oracle_only':reference_mislabel_rate}
    return obs,oracle
