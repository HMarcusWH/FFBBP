"""Bounded P2-R4 discrete-mark multi-target H model.

This stage-only reference is not a production PMBM implementation. Each finite
label is either ABSENT or at one position; conditional independence is assumed
only after conditioning on a shared field and, for measurements, shared nuisance.
"""
from __future__ import annotations
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product
from typing import Mapping

ABSENT = -1

class ModelError(ValueError):
    pass


def prob(x):
    if isinstance(x, F):
        return x
    if isinstance(x, str):
        return F(x)
    if isinstance(x, int):
        return F(x)
    raise ModelError(f"Probability must be exact rational, got {type(x).__name__}")


def _dist(d, allowed, kind):
    if set(d) != set(allowed):
        raise ModelError(f"{kind} support mismatch: {set(d)!r} != {set(allowed)!r}")
    if any(prob(v) < 0 for v in d.values()) or sum(map(prob,d.values()),F(0)) != 1:
        raise ModelError(f"{kind} not normalized")


@dataclass(frozen=True)
class Sensor:
    name: str
    clutter: Mapping[str,F]               # Poisson intensity per discrete mark
    detect: Mapping[tuple[str,str,int],F] # (field, shared nuisance, position)
    emission: Mapping[tuple[str,str,int,str],F]
    missing: Mapping[tuple[str,str],F]    # P(scheduled missing | field,nuisance)
    extended: Mapping[tuple[str,str,int,tuple[str,...]],F] | None = None # normalized finite mark-multiset law, max 2 returns


@dataclass(frozen=True)
class Opportunity:
    sensor: str
    status: str                           # observed | scheduled_missing | unavailable
    marks: tuple[str,...] = ()            # multiset; record order is not scientific order


@dataclass(frozen=True)
class World:
    labels: tuple[str,...]
    fields: tuple[str,...]
    nuisances: tuple[str,...]
    positions: tuple[int,...]
    field_prior: Mapping[str,F]
    field_transition: Mapping[tuple[str,str],F]
    initial: Mapping[tuple[str,str,int],F]
    transition: Mapping[tuple[str,str,str,int,int],F]
    nuisance_prior: Mapping[str,F]
    sensors: tuple[Sensor,...]

    def states(self):
        return tuple(product(self.fields, product((ABSENT,)+self.positions, repeat=len(self.labels))))

    def state_valid(self,s):
        return s[0] in self.fields and len(s[1]) == len(self.labels) and all(x==ABSENT or x in self.positions for x in s[1])

    def initial_probability(self,s):
        h, xs = s
        p=prob(self.field_prior[h])
        for lab, x in zip(self.labels,xs):
            p *= prob(self.initial[lab,h,x])
        return p

    def transition_probability(self,a,b):
        ha,xa=a; hb,xb=b
        p=prob(self.field_transition[ha,hb])
        for lab,x,y in zip(self.labels,xa,xb):
            p *= prob(self.transition[lab,ha,hb,x,y])
        return p

    def sensor(self,name):
        for s in self.sensors:
            if s.name==name: return s
        raise ModelError('unrecognized sensor: '+name)

    def validate(self):
        if not (1 <= len(self.labels)<=2 and 1<=len(self.fields)<=3 and 1<=len(self.nuisances)<=3
                and 1<=len(self.positions)<=2 and 1<=len(self.sensors)<=3):
            raise ModelError('outside explicitly bounded finite profile')
        if any(len(set(z))!=len(z) for z in (self.labels,self.fields,self.nuisances,self.positions)):
            raise ModelError('duplicate label, field, nuisance, or position')
        if len(set(s.name for s in self.sensors)) != len(self.sensors):
            raise ModelError('duplicate sensor name')
        xs=(ABSENT,)+self.positions
        _dist(self.field_prior,self.fields,'field prior')
        _dist(self.nuisance_prior,self.nuisances,'nuisance prior')
        for h in self.fields:
            _dist({h2:self.field_transition[h,h2] for h2 in self.fields}, self.fields,'field transition')
            for lab in self.labels:
                _dist({x:self.initial[lab,h,x] for x in xs},xs,'initial target')
                for h2,x in product(self.fields,xs):
                    _dist({y:self.transition[lab,h,h2,x,y] for y in xs},xs,'target transition')
        for sen in self.sensors:
            if not sen.clutter or len(sen.clutter)>3 or any(not isinstance(k,str) for k in sen.clutter):
                raise ModelError('empty or illegal clutter mark alphabet')
            if any(prob(v)<0 for v in sen.clutter.values()):
                raise ModelError('negative Poisson intensity')
            for h,z in product(self.fields,self.nuisances):
                miss=prob(sen.missing[h,z])
                if not 0<=miss<=1: raise ModelError('invalid scheduled-missing probability')
                for x in self.positions:
                    d=prob(sen.detect[h,z,x])
                    if not 0<=d<=1: raise ModelError('invalid detection probability')
                    _dist({k:sen.emission[h,z,x,k] for k in sen.clutter},tuple(sen.clutter),'emission')
                    if sen.extended is not None:
                        pairs=[(marks,p) for (hh,zz,xx,marks),p in sen.extended.items() if (hh,zz,xx)==(h,z,x)]
                        if any(tuple(sorted(marks))!=marks or len(marks)>2 or any(k not in sen.clutter for k in marks) for marks,p in pairs):
                            raise ModelError('extended-target mark multiset invalid')
                        if len(set(m for m,p in pairs))!=len(pairs):
                            raise ModelError('duplicate extended-target multiset')
                        if any(prob(p)<0 for marks,p in pairs) or sum((prob(p) for _,p in pairs),F(0))!=1:
                            raise ModelError('extended-target return distribution not normalized')
        return self


def validate_opportunities(world, epochs):
    if not (1<=len(epochs)<=3): raise ModelError('epochs outside bounded profile')
    for epoch in epochs:
        names=set()
        if len(epoch)>len(world.sensors): raise ModelError('too many opportunities')
        for o in epoch:
            sen=world.sensor(o.sensor)
            if o.sensor in names: raise ModelError('duplicate same-epoch opportunity')
            names.add(o.sensor)
            if o.status not in ('observed','scheduled_missing','unavailable'):
                raise ModelError('invalid opportunity status')
            if o.status!='observed' and o.marks:
                raise ModelError('missing/unavailable opportunity has marks')
            if len(o.marks)>3: raise ModelError('measurement cardinality exceeds cap')
            if any(k not in sen.clutter for k in o.marks):
                raise ModelError('mark outside admitted sensor alphabet')
    return True
