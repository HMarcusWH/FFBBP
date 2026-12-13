"""Standalone, observation-only physical-probe synthetic generator for E7-S2.

Does not import ffbbp inference functions. Output excludes oracle state by design;
caller must place returned truth into a separate restricted file.
"""
import math
import random


def _sig(v):return 1/(1+math.exp(-v)) if v>=0 else math.exp(v)/(1+math.exp(v))

def _choose(table,rng):
    total=math.fsum(x[1] for x in table)
    q=rng.random()*total
    for x,w in table:
        q-=w
        if q<=0:return x
    return table[-1][0]


def sample_world(spec,seed,*,epochs,channel_dropout,probe_dropout,probe_gain,environment_gain=1.8,environment_dropout=.08):
    rng=random.Random(seed)
    fam=spec['mechanism']
    alias=fam in ('equiv_field','equiv_sensor')
    latent=fam not in ('independent','interaction_only')
    hidden=(1 if rng.getrandbits(1) else -1) if latent else 0
    last=None
    rows=[];secret=[]
    for t in range(epochs):
        if t and latent and rng.random()>spec['latent_persistence']:hidden=-hidden
        if not alias:
            weights=[]
            for a in (0,1):
                for b in (0,1):
                    score=1.
                    for k,new in enumerate((a,b)):
                        tendency=(spec['physical_memory']*(2*last[k]-1) if last is not None else 0)
                        field=(spec['field_strength']*hidden if fam in ('physical_field','field_plus_interaction') else 0)
                        rate=_sig(tendency+field)
                        score*=rate if new else 1-rate
                    if fam in ('interaction_only','field_plus_interaction'):
                        score*=math.exp(spec['interaction_strength']*(2*a-1)*(2*b-1))
                    weights.append(((a,b),score))
            last=_choose(weights,rng)
        else:
            last=None
        channel=[];probe=[]
        for k in (0,1):
            if rng.random()<channel_dropout:channel.append(None)
            else:
                logodds=(spec['nuisance_strength']*hidden if alias else (
                    spec['observable_strength']*(2*last[k]-1)
                    + (spec['nuisance_strength']*hidden if fam=='sensor_nuisance' else 0)))
                channel.append(int(rng.random()<_sig(logodds)))
            if rng.random()<probe_dropout:probe.append(None)
            else:
                rate=.5 if alias else _sig(probe_gain*(2*last[k]-1))
                probe.append(int(rng.random()<rate))
        env=None if rng.random()<environment_dropout else int(rng.random()<_sig(environment_gain*hidden)) if latent else int(rng.random()<.5)
        rows.append({'epoch':t,'channels':channel,'physical_probes':probe,'environment_probe':env})
        secret.append({'epoch':t,'physical_state':list(last) if last is not None else None,
                       'latent_state':hidden,'true_family':fam})
    return rows,secret
