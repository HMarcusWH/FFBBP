"""Synthetic independent-known-stimulus calibration stream generator for S8A.

Does not import FFBBP inference code or the E7 physical-world simulator. It uses
oracle true epoch gains ONLY as a simulated instrument to generate observable
known-standard calibration counts. The inference side receives no true gain,
mechanism, latent state, simulator seed or OOD tag.

The synthetic trusted-standard stream is NOT a measured external reference.
"""
from __future__ import annotations
import math
import numpy as np


def make_calibration(observations,oracle_only_true_epochs,seed,*,trials=8000):
    if len(observations)!=len(oracle_only_true_epochs) or not 1000<=trials<=200000:
        raise ValueError('synthetic independent calibration input mismatch')
    rng=np.random.default_rng(seed)
    blocks=[]
    for i,epoch in enumerate(oracle_only_true_epochs):
        assert epoch['epoch']==i
        for sensor,key in (('physical_probe','true_probe_gain'),
                           ('environment_probe','true_environment_gain')):
            actual_gain=epoch[key]
            p=1/(1+math.exp(-actual_gain))
            # We simulate a predeclared balanced known-true-stimulus study.
            # For symmetric logistic sensor response each correctness indicator
            # is iid Bernoulli(sigmoid(g)) independent of nominal polarity.
            correct=int(rng.binomial(trials,p))
            blocks.append({'epoch':i,'sensor':sensor,'correct':correct,'trials':trials})
    return blocks
