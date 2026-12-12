"""E7-S3 cross-algorithm tiny-history reference: explicit complete hidden histories
and explicitly summed global calibration grid. Does NOT import production S3 inference.
Shares finite model specifications and numerical evaluation conventions with S2.
"""
from __future__ import annotations
import math
from .e7_s2_history_oracle import histories
from .common import Refusal


def reference_model_log_evidence(model, observations, probe_gains, env_gains, probe_prior, env_prior):
    if not 1<=len(observations)<=3: raise Refusal('independent S3 history reference only 1..3 epochs')
    if len(probe_gains)*len(env_gains)>16: raise Refusal('independent S3 calibration budget exceeded')
    components=[]
    for gain,p in zip(probe_gains,probe_prior):
        for eg,q in zip(env_gains,env_prior):
            components.append(math.log(p*q)+histories(model,observations,gain,eg))
    a=max(components)
    return a+math.log(math.fsum(math.exp(v-a) for v in components))
