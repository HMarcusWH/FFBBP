"""E7-S3 world generator. Imports NO inference or S3 model modules.
The observed records omit generator mechanism, true gains, and hidden trajectory.
Calibration values are sampled ONCE per world and kept only in oracle records.
"""
import random
from e7_s2_independent_generator import sample_world


def _choose(values,weights,rng):
    q=rng.random()*sum(weights)
    for v,w in zip(values,weights):
        q-=w
        if q<=0:return v
    return values[-1]


def sample_calibrated_world(model,seed,*,epochs,dropout,probe_gains,env_gains,probe_prior,env_prior):
    rng=random.Random(seed)
    pg=_choose(probe_gains,probe_prior,rng)
    eg=_choose(env_gains,env_prior,rng)
    physical_seed=rng.getrandbits(64)
    obs,states=sample_world(model,physical_seed,epochs=epochs,
        channel_dropout=dropout['channels'],probe_dropout=dropout['physical_probes'],
        environment_dropout=dropout['environment_probe'],probe_gain=pg,environment_gain=eg)
    assert all(set(x)=={'epoch','channels','physical_probes','environment_probe'} for x in obs)
    return obs,{'true_probe_gain':pg,'true_environment_gain':eg,
                'oracle_hidden_history':states,'true_family':model['mechanism'],
                'calibration_sampled_once_per_world':True}
