#!/usr/bin/env python3
"""New independent-measurement-generator E3 parity and nuisance sanity.

This tests the declared *conditional* finite measurement law. The physical
world is sampled from the frozen finite model's transition distribution;
that is not an independently written full state simulator, and no empirical
field-detection or Bayesian coverage claim follows.
"""
from __future__ import annotations
from collections import Counter
from dataclasses import asdict
import argparse
import json
import math
import random
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ffbbp.multisensor_group import (
    demo_model,FiniteSharedSensorNuisance,SensorLaw,epoch_likelihood,
    PhysicalEpoch,ObservationOpportunity,likelihood_A,likelihood_B,
)
from ffbbp.common import digest,write_json


def profile():
    def component(p):
        return (SensorLaw('camera_a',(.8,.95),(p,p),.0,(.5,.5)),
                SensorLaw('camera_b',(.85,.9),(p,p),.0,(.5,.5)))
    return FiniteSharedSensorNuisance((.5,.5),(component(.9),component(.1)))


def sample_mark(law,world,rng):
    # Sampling independently coded from the direct Bernoulli/category law,
    # rather than calling likelihood_A, likelihood_B or sensor_outcomes.
    out=[]
    for state in world[1]:
        if state<0:continue
        if rng.random()<law.detection_by_state[state]:
            out.append(int(rng.random()<law.mark_one_by_state[state]))
    # This fixture has zero clutter; general Poisson simulation is another task.
    assert law.clutter_rate==0
    return tuple(sorted(out))


def run(seed=20261012,count=120):
    rng=random.Random(seed)
    m=demo_model(entity_count=2)
    mix=profile()
    worlds=list(m.transitions(None).items())
    top=[];cum=[];s=0.
    for world,p in worlds:
        if p<=0:continue
        s+=p;top.append(world);cum.append(s)
    max_error=0.;max_abs_error=0.;nulls=0
    rows=[]
    for i in range(count):
        u=rng.random()*s
        state=next(w for w,c in zip(top,cum) if u<=c)
        component=0 if rng.random()<mix.weights[0] else 1
        component_laws={law.source_id:law for law in mix.components[component]}
        ops=[]
        for sensor in ('camera_a','camera_b'):
            marks=sample_mark(component_laws[sensor],state,rng)
            ops.append(ObservationOpportunity(sensor,f'{sensor}-{i}','ACTIVE',marks,
                source_sha256=digest({'sensor':sensor,'world_index':i,'marks':marks})))
        epoch=PhysicalEpoch(0,0.,tuple(ops))
        a=epoch_likelihood(m,state,epoch,'A',mix)
        b=epoch_likelihood(m,state,epoch,'B',mix)
        if a<=0 or b<=0:raise RuntimeError('positive simulated event assigned zero mass')
        max_error=max(max_error,abs(math.log(a)-math.log(b)))
        max_abs_error=max(max_abs_error,abs(a-b))
        nulls+=sum(not x.marks for x in ops)
        rows.append({'case':i,'component_used_only_by_oracle':component,
                     'marks':[list(x.marks) for x in ops],
                     'log_likelihood_a':math.log(a),'log_likelihood_b':math.log(b),
                     'oracle_world_states':list(state[1])})
    # Closed exact-rational witness: one certain detected target, two sensors,
    # nuisance halves with categorical mark-1 probabilities 9/10 and 1/10.
    # P(1,1)=1/2*(9/10)^2+1/2*(1/10)^2=41/100; independent-marginal product=1/4.
    from fractions import Fraction
    exact=Fraction(1,2)*(Fraction(9,10)**2+Fraction(1,10)**2)
    assert exact==Fraction(41,100)
    assert max_error<2e-12
    return {'schema':'FFBBP_E1_E3_NUISANCE_SIMULATION_1','cases':count,'rng_seed':seed,
            'max_log_likelihood_A_B_difference':max_error,
            'max_absolute_likelihood_difference':max_abs_error,
            'null_sensor_records':nulls,
            'independent_generator_scope':'conditional categorical sensor observations only',
            'oracle_component_excluded_from_inference':True,
            'exact_fraction_joint_P11':'41/100',
            'exact_fraction_independent_marginal_P11':'1/4',
            'exact_fraction_joint_exceeds_naive':True,
            'field_mechanism_empirically_validated':False,
            'numerical_interval_certified':False,
            'status':'PASS',
            'case_records':rows}


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--out',required=True);p.add_argument('--cases',type=int,default=120);p.add_argument('--seed',type=int,default=20261012)
    a=p.parse_args()
    if not 1<=a.cases<=10000:raise ValueError('bounded case count')
    result=run(a.seed,a.cases)
    write_json(Path(a.out),result)
    print(json.dumps({k:v for k,v in result.items() if k!='case_records'}))


if __name__=='__main__':main()
