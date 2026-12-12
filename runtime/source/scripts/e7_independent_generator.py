"""Independent, restricted-access E7 world generator (does not import FFBBP law code).

Truth is written separately by the calling evaluation harness; the detector
accepts only the public observations. This is simulator independence, not
independent research institute or outside-domain evidence.
"""
import math
import random


def _sig(x):return 1/(1+math.exp(-x)) if x>=0 else math.exp(x)/(1+math.exp(x))


def _binary_weighted(choice_rows, rng):
    total=sum(weight for _,weight in choice_rows)
    x=rng.random()*total
    for item,w in choice_rows:
        x-=w
        if x<=0:return item
    return choice_rows[-1][0]


def sample_world(spec, seed, epochs=8, dropout=.10):
    """Different direct probability construction vs inference's matrix DP.

    Each source is an active Bernoulli opportunity or a separately indicated
    unavailable opportunity; no target association is invented.
    """
    rng=random.Random(seed)
    fam=spec['mechanism']
    aliases=fam in ('equiv_field','equiv_sensor')
    with_common=fam not in ('independent','interaction_only')
    u=(1 if rng.getrandbits(1) else -1) if with_common else 0
    xs=(0,0)
    observations=[];oracle=[]
    for t in range(epochs):
        if t>0 and with_common and rng.random()>spec['latent_persistence']:u=-u
        if not aliases:
            previous=(None,None) if t==0 else xs
            field=spec['field_strength']*u if fam in ('physical_field','field_plus_interaction') else 0.
            coupling=spec['interaction_strength'] if fam in ('interaction_only','field_plus_interaction') else 0.
            table=[]
            for a in (0,1):
                for b in (0,1):
                    pair=(a,b);weight=math.exp(coupling*(2*a-1)*(2*b-1))
                    for k,x in enumerate(pair):
                        p=_sig(field+(spec['physical_memory']*(2*previous[k]-1) if previous[k] is not None else 0))
                        weight*=p if x==1 else 1-p
                    table.append((pair,weight))
            xs=_binary_weighted(table,rng)
        measurements=[]
        for k in (0,1):
            if rng.random()<dropout:
                measurements.append(None)
            else:
                z=spec['nuisance_strength']*u if aliases else (
                   spec['observable_strength']*(2*xs[k]-1) +
                   (spec['nuisance_strength']*u if fam=='sensor_nuisance' else 0))
                measurements.append(int(rng.random()<_sig(z)))
        observations.append({'epoch':t,'channels':measurements})
        oracle.append({'epoch':t,'latent_signed_state':u,'hidden_physical_pair':None if aliases else list(xs),
                       'generation_family':fam})
    return observations,oracle
