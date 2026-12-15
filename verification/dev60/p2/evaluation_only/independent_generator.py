"""Evaluation-only stochastic generation; not imported by either inference oracle.

This code uses direct categorical/Poisson draws from the generative law.
It returns a split `(observations, evaluator_truth)`; do not give the latter
object, the RNG state, or its seed to inference workers in qualification studies.
Local process separation is NOT an enforced truth vault or independent authority.
"""
from __future__ import annotations
from random import Random
from math import exp
from ffbbp_r4.model import ABSENT,Opportunity,prob


def categorical(rng,distribution):
    d=rng.random();running=0.0
    for k,p in distribution.items():
        running+=float(prob(p))
        if d<running:return k
    return next(reversed(distribution))


def poisson(rng,rate):
    # Tiny-world simulator only; no large-rate optimizations or accelerator dependencies.
    threshold=exp(-float(rate))
    p=1.0;n=0
    while p>threshold:
        n+=1;p*=rng.random()
    return n-1


def draw_episode(world,seed:int,opportunity_spec):
    """Generate observations + private truth from an independent RNG instance.

    opportunity_spec is a sequence of tuples (sensor, 'scheduled' or 'unavailable');
    statuses are actually generated from model reporting for scheduled sensors.
    """
    world.validate();rng=Random(seed)
    field=categorical(rng,world.field_prior)
    xs={lab:categorical(rng,{p:world.initial[lab,field,p] for p in (ABSENT,)+world.positions})
        for lab in world.labels}
    epochs=[];truth=[]
    for t,req in enumerate(opportunity_spec):
        if t:
            nf=categorical(rng,{h:world.field_transition[field,h] for h in world.fields})
            xs={lab:categorical(rng,{p:world.transition[lab,field,nf,xs[lab],p]
                                    for p in (ABSENT,)+world.positions}) for lab in world.labels}
            field=nf
        z=categorical(rng,world.nuisance_prior)
        observations=[];target_origins={}
        for name,mode in req:
            sen=world.sensor(name)
            if mode=='unavailable':
                observations.append(Opportunity(name,'unavailable'))
                continue
            if mode!='scheduled':raise ValueError('invalid generator request')
            if rng.random()<float(prob(sen.missing[field,z])):
                observations.append(Opportunity(name,'scheduled_missing'))
                continue
            marks=[];origins=[]
            for mark,lam in sen.clutter.items():
                for _ in range(poisson(rng,lam)):
                    marks.append(mark);origins.append('clutter')
            for lab,x in xs.items():
                if x==ABSENT:continue
                if sen.extended is None:
                    if rng.random()<float(prob(sen.detect[field,z,x])):
                        choices={mark:sen.emission[field,z,x,mark] for mark in sen.clutter}
                        marks.append(categorical(rng,choices));origins.append(lab)
                else:
                    pmf={key[3]:p for key,p in sen.extended.items() if key[:3]==(field,z,x)}
                    for mark in categorical(rng,pmf):
                        marks.append(mark);origins.append(lab)
            # Unrelated random ordering of records within the same multiset.
            perm=list(zip(marks,origins));rng.shuffle(perm)
            target_origins[name]=tuple(origin for mark,origin in perm)
            observations.append(Opportunity(name,'observed',tuple(mark for mark,origin in perm)))
        epochs.append(tuple(observations))
        truth.append({'field':field,'nuisance':z,'states':tuple(xs[lab] for lab in world.labels),
                      'origin_labels_evaluator_only':target_origins})
    return tuple(epochs),tuple(truth)
