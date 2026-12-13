"""Alternative complete hidden-history sum for tiny E7-S2 cases.

Uses independent explicit finite Gibbs weights, signal emission rules, and
history enumeration; does not call forward filter or production emission.
"""
import math
from itertools import product
from .common import Refusal
from .e7_mechanism_reference import FAMILIES


def sig(v):return 1/(1+math.exp(-v))

def histories(spec,observations,probe_gain,environment_gain=1.8):
    tmax=len(observations)
    if not 1<=tmax<=3:raise Refusal('S2 independent oracle limited to three epochs')
    fam=spec.mechanism
    alias=fam.startswith('equiv_')
    latent=fam not in ('independent','interaction_only')
    states=[(a,b,u) for a in (0,1) for b in (0,1) for u in ((-1,1) if latent else (0,))] if not alias else [(None,None,u) for u in (-1,1)]
    def motion(prev,next_,u,first):
        if alias:return 1.
        values=[]
        for x,y in product((0,1),repeat=2):
            v=1.
            for k,z in enumerate((x,y)):
                old=0 if first else spec.physical_memory*(2*prev[k]-1)
                fld=spec.field_strength*u if fam in ('physical_field','field_plus_interaction') else 0.
                pr=sig(old+fld)
                v*=pr if z else (1-pr)
            if fam in ('interaction_only','field_plus_interaction'):
                v*=math.exp(spec.interaction_strength*(2*x-1)*(2*y-1))
            values.append(v)
        return values[next_[0]*2+next_[1]]/math.fsum(values)
    def emission(s,obs):
        v=1.
        for k in (0,1):
            y=obs['channels'][k]
            if y is not None:
                pr=sig(spec.nuisance_strength*s[2]) if alias else sig(spec.observable_strength*(2*s[k]-1)+(spec.nuisance_strength*s[2] if fam=='sensor_nuisance' else 0))
                v*=pr if y else 1-pr
            r=obs['physical_probes'][k]
            if r is not None:
                pr=.5 if alias else sig(probe_gain*(2*s[k]-1))
                v*=pr if r else 1-pr
        env=obs['environment_probe']
        if env is not None:
            pr=sig(environment_gain*s[2]) if latent else .5
            v*=pr if env else 1-pr
        return v
    output=0.
    for h in product(states,repeat=tmax):
        prob=0.5 if latent else 1.
        prob*=motion(None,h[0][:2],h[0][2],True)
        prob*=emission(h[0],observations[0])
        for i in range(1,tmax):
            if latent:prob*=spec.latent_persistence if h[i][2]==h[i-1][2] else 1-spec.latent_persistence
            prob*=motion(h[i-1][:2],h[i][:2],h[i][2],False)
            prob*=emission(h[i],observations[i])
        output+=prob
    return math.log(output)
