"""FFBBP R83: *synthetic-only* exact finite observation-opportunity reference.

No images, identities, video, trackers, coordinates, live sensors, deployment, or real-world
probability calibration. Two separate exact-rational algorithms:
A  latent state-path enumeration + explicit per-origin/no/low/high enumeration;
B  polynomial convolution + two-state forward algorithm.

The latent opportunity indicator A_t is OBSERVED, but its law may depend on a hidden
binary Markov disturbance Z_t and the preceding opportunity A_{t-1}.
This differs deliberately from R82's exogenous fixed opportunity schedule.
"""
from __future__ import annotations
from dataclasses import dataclass, replace
from fractions import Fraction as Q
from itertools import product
from typing import Any
import json

class InvalidContract(ValueError):
    pass

def prob(v: Any) -> Q:
    if isinstance(v, bool) or isinstance(v, float):
        raise InvalidContract('Probabilities must be exact rational strings or integers, not floats/bools')
    try:
        x=Q(v)
    except (TypeError, ValueError, ZeroDivisionError) as e:
        raise InvalidContract('Bad rational probability') from e
    if not 0 <= x <= 1:
        raise InvalidContract('Probability outside unit interval')
    return x

def parse_pair(a):
    if not isinstance(a,(list,tuple)) or len(a)!=2:
        raise InvalidContract('Expected length-two vector')
    return tuple(prob(x) for x in a)

@dataclass(frozen=True)
class R83Law:
    epochs: int
    types: tuple[str,...]
    clutter_slots: int
    initial_z: tuple[Q,Q]
    k_z: tuple[tuple[Q,Q],tuple[Q,Q]]
    initial_available: tuple[Q,Q]
    available_given_prev: tuple[tuple[Q,Q],tuple[Q,Q]]
    detection: dict[str, tuple[Q,Q]]
    score_high: dict[str, tuple[Q,Q]]
    clutter_detection: tuple[Q,Q]
    clutter_high: tuple[Q,Q]
    synthetic_only: bool=True
    def __post_init__(self):
        if self.synthetic_only is not True:
            raise InvalidContract('Real input forbidden')
        if type(self.epochs) is not int or not 1<=self.epochs<=3:
            raise InvalidContract('Epoch count must be 1..3')
        if type(self.clutter_slots) is not int or not 0<=self.clutter_slots<=2:
            raise InvalidContract('Clutter slots must be 0..2')
        if len(self.types)>2 or len(self.types)+self.clutter_slots>3:
            raise InvalidContract('No more than three total abstract slots')
        if len(set(self.types))!=len(self.types) or any(not isinstance(x,str) or not x or not x.isidentifier() for x in self.types):
            raise InvalidContract('Unique abstract type names required')
        if set(self.detection)!=set(self.types) or set(self.score_high)!=set(self.types):
            raise InvalidContract('Type maps must match declared slots')
        if len(self.initial_z)!=2 or sum(self.initial_z)!=1:
            raise InvalidContract('Latent initial law not normalized')
        if len(self.k_z)!=2 or any(len(v)!=2 or sum(v)!=1 for v in self.k_z):
            raise InvalidContract('Latent transition law not normalized')
        for v in [self.initial_z,self.initial_available,*self.k_z,*self.available_given_prev,self.clutter_detection,self.clutter_high,*self.detection.values(),*self.score_high.values()]:
            if len(v)!=2 or any(not isinstance(x,Q) or not 0<=x<=1 for x in v):
                raise InvalidContract('Invalid conditional probability array')
    @property
    def slots(self):return len(self.types)+self.clutter_slots
    @classmethod
    def from_dict(cls,d):
        required={'schema','synthetic_only','epochs','types','clutter_slots','initial_z','k_z','initial_available','available_given_prev','detection','score_high','clutter_detection','clutter_high'}
        if not isinstance(d,dict) or set(d)!=required or d['schema']!='FFBBP_R83_JOINT_OPPORTUNITY_TOY_V1':
            raise InvalidContract('Unknown/incomplete R83 schema')
        if d['synthetic_only'] is not True:
            raise InvalidContract('R83 forbids non-synthetic input')
        try:
            return cls(epochs=d['epochs'],types=tuple(d['types']),clutter_slots=d['clutter_slots'],
                initial_z=parse_pair(d['initial_z']),k_z=tuple(parse_pair(r) for r in d['k_z']),
                initial_available=parse_pair(d['initial_available']),
                available_given_prev=tuple(parse_pair(r) for r in d['available_given_prev']),
                detection={name:parse_pair(a) for name,a in d['detection'].items()},
                score_high={name:parse_pair(a) for name,a in d['score_high'].items()},
                clutter_detection=parse_pair(d['clutter_detection']),clutter_high=parse_pair(d['clutter_high']),
                synthetic_only=True)
        except (KeyError,TypeError,ValueError) as e:
            raise InvalidContract('Malformed R83 fields') from e
    @classmethod
    def from_file(cls,path):
        with open(path,encoding='utf-8') as f: return cls.from_dict(json.load(f))

def availability_probability(law:R83Law,t:int,z:int,active:bool,prev_active:bool|None):
    p=law.initial_available[z] if t==0 else law.available_given_prev[int(prev_active)][z]
    return p if active else 1-p

def obs_check(law:R83Law,obs,mode:str):
    if mode not in ('all_scores','high_only'):
        raise InvalidContract('Mode must be all_scores or high_only')
    if not isinstance(obs,(list,tuple)) or len(obs)!=law.epochs:
        raise InvalidContract('Wrong chronology')
    for item in obs:
        if item is None:continue
        if mode=='all_scores':
            if not isinstance(item,(list,tuple)) or len(item)!=2 or any(type(v) is not int or v<0 for v in item):
                raise InvalidContract('Expected (high,low) nonnegative counts')
        elif type(item) is not int or item<0:
            raise InvalidContract('Expected nonnegative high count')

def event_available(item):return item is not None

def direct_emission(law:R83Law,z:int,item,mode):
    """Explicit assignment of each source to no/low/high: no polynomial or DP."""
    slots=[]
    for typ in law.types:
        p=law.detection[typ][z]; q=law.score_high[typ][z]
        slots.append((1-p,p*(1-q),p*q))
    for _ in range(law.clutter_slots):
        p=law.clutter_detection[z]; q=law.clutter_high[z]
        slots.append((1-p,p*(1-q),p*q))
    total=Q(0)
    for x in product((0,1,2),repeat=len(slots)):
        hi=sum(y==2 for y in x); lo=sum(y==1 for y in x)
        if ((hi,lo)==tuple(item)) if mode=='all_scores' else (hi==item):
            pr=Q(1)
            for i,v in enumerate(x):pr*=slots[i][v]
            total+=pr
    return total

def reference_a(law:R83Law,obs,mode='all_scores'):
    """Chronological hidden-path and source-origin enumeration."""
    obs_check(law,obs,mode)
    total=Q(0)
    for z_path in product((0,1),repeat=law.epochs):
        mass=law.initial_z[z_path[0]]
        prev=None
        for t,(z,item) in enumerate(zip(z_path,obs)):
            if t:mass*=law.k_z[z_path[t-1]][z]
            active=event_available(item)
            mass*=availability_probability(law,t,z,active,prev)
            if active: mass*=direct_emission(law,z,item,mode)
            prev=active
        total+=mass
    return total

def poly_emission(law:R83Law,z:int):
    """Convolve 3-term generating polynomials, no explicit origin assignments."""
    coeff={(0,0):Q(1)}
    slot_params=[(law.detection[name][z],law.score_high[name][z]) for name in law.types]
    slot_params += [(law.clutter_detection[z],law.clutter_high[z])]*law.clutter_slots
    for p,q in slot_params:
        fresh={}
        for (h,l),v in coeff.items():
            for delta,coef in [((0,0),1-p),((1,0),p*q),((0,1),p*(1-q))]:
                k=(h+delta[0],l+delta[1])
                fresh[k]=fresh.get(k,Q(0))+v*coef
        coeff=fresh
    return coeff

def reference_b(law:R83Law,obs,mode='all_scores'):
    """Mark-polynomial emission likelihood and latent two-state forward recursion."""
    obs_check(law,obs,mode)
    alpha=(Q(0),Q(0)); prev=None
    polys={z:poly_emission(law,z) for z in (0,1)}
    for t,item in enumerate(obs):
        active=event_available(item)
        next_alpha=[]
        for z in (0,1):
            prior=law.initial_z[z] if t==0 else sum(alpha[zz]*law.k_z[zz][z] for zz in (0,1))
            if active:
                poly=polys[z]
                emission=poly.get(tuple(item),Q(0)) if mode=='all_scores' else sum(v for (h,l),v in poly.items() if h==item)
            else:emission=Q(1)
            next_alpha.append(prior*availability_probability(law,t,z,active,prev)*emission)
        alpha=tuple(next_alpha);prev=active
    return sum(alpha)

def support(law:R83Law,mode):
    if mode=='high_only':return [None]+list(range(law.slots+1))
    if mode=='all_scores':return [None]+[(h,l) for h in range(law.slots+1) for l in range(law.slots-h+1)]
    raise InvalidContract('Unknown mode')

def full_law(law:R83Law,mode='all_scores',engine='b'):
    if engine not in ('a','b'):raise InvalidContract('Unknown engine')
    f=reference_a if engine=='a' else reference_b
    return {xs:f(law,xs,mode) for xs in product(support(law,mode),repeat=law.epochs)}

def opportunity_mass(law:R83Law,a):
    if not isinstance(a,(tuple,list)) or len(a)!=law.epochs or any(type(x) is not bool for x in a):
        raise InvalidContract('Availability pattern must be complete bool tuple')
    total=Q(0)
    for states in product((0,1),repeat=law.epochs):
        pr=law.initial_z[states[0]]
        for t,z in enumerate(states):
            if t:pr*=law.k_z[states[t-1]][z]
            pr*=availability_probability(law,t,z,a[t],a[t-1] if t else None)
        total+=pr
    return total

def conditional_on_pattern(law,obs,mode='all_scores'):
    obs_check(law,obs,mode)
    pat=tuple(x is not None for x in obs)
    den=opportunity_mass(law,pat)
    if not den:raise InvalidContract('Zero-probability opportunity pattern')
    return reference_b(law,obs,mode)/den

def first_availability_posterior(law:R83Law,active:bool):
    weights=[law.initial_z[z]*availability_probability(law,0,z,active,None) for z in (0,1)]
    den=sum(weights)
    if not den:raise InvalidContract('Impossible initial opportunity')
    return tuple(w/den for w in weights)

def tv(a,b):
    if set(a)!=set(b):raise InvalidContract('Distinct supports')
    return sum((abs(a[k]-b[k]) for k in a),Q(0))/2

def iid_disturbance(law:R83Law):
    return replace(law,k_z=(law.initial_z,law.initial_z))

def exogenous_opportunity(law:R83Law):
    """Replace state-dependent availability by prior-state averages, preserving previous A dependence."""
    def m(v):return sum(law.initial_z[z]*v[z] for z in (0,1))
    p0=m(law.initial_available)
    return replace(law,initial_available=(p0,p0),
        available_given_prev=tuple((m(row),m(row)) for row in law.available_given_prev))

def state_swap(law:R83Law):
    return replace(law,initial_z=law.initial_z[::-1],
        k_z=tuple(tuple(law.k_z[1-i][1-j] for j in (0,1)) for i in (0,1)),
        initial_available=law.initial_available[::-1],
        available_given_prev=tuple(row[::-1] for row in law.available_given_prev),
        detection={name:v[::-1] for name,v in law.detection.items()},
        score_high={name:v[::-1] for name,v in law.score_high.items()},
        clutter_detection=law.clutter_detection[::-1],clutter_high=law.clutter_high[::-1])

def origin_equivalence_witness(law:R83Law):
    """One abstract object versus one clutter source with identical laws."""
    p=(Q(1,3),Q(2,3));q=(Q(3,4),Q(1,2))
    common=dict(epochs=law.epochs,initial_z=law.initial_z,k_z=law.k_z,
        initial_available=law.initial_available,available_given_prev=law.available_given_prev)
    one_obj=R83Law(types=('anonymous_slot',),clutter_slots=0,
        detection={'anonymous_slot':p},score_high={'anonymous_slot':q},
        clutter_detection=(Q(0),Q(0)),clutter_high=(Q(0),Q(0)),**common)
    one_clutter=R83Law(types=(),clutter_slots=1,detection={},score_high={},
        clutter_detection=p,clutter_high=q,**common)
    return one_obj,one_clutter

def render_fraction(v):return str(v.numerator) if v.denominator==1 else f'{v.numerator}/{v.denominator}'

def example_law():
    return R83Law(epochs=3,types=('abstract_small','abstract_large'),clutter_slots=1,
        initial_z=(Q(1,2),Q(1,2)),k_z=((Q(7,8),Q(1,8)),(Q(1,8),Q(7,8))),
        initial_available=(Q(3,4),Q(1,4)),
        available_given_prev=((Q(2,3),Q(1,6)),(Q(7,8),Q(1,3))),
        detection={'abstract_small':(Q(1,8),Q(3,4)),'abstract_large':(Q(1,3),Q(7,8))},
        score_high={'abstract_small':(Q(1,2),Q(3,4)),'abstract_large':(Q(2,3),Q(4,5))},
        clutter_detection=(Q(1,8),Q(1,4)),clutter_high=(Q(1,4),Q(1,2)))
